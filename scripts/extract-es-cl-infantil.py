"""Extrae las tres áreas de Infantil de Castilla y León (Decreto 37/2022)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import re
import sys

import fitz

ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / 'sources/es-cl/normativa'
DEST = ROOT / 'data/es-cl/infantil/materias'
SOURCE_ID = 'es-cl-infantil-decreto-37-2022'
AREAS = (
    ('crecimiento-en-armonia', 'Crecimiento en Armonía', 'CA', 4),
    ('descubrimiento-y-exploracion-del-entorno', 'Descubrimiento y Exploración del Entorno', 'DEE', 3),
    ('comunicacion-y-representacion-de-la-realidad', 'Comunicación y Representación de la Realidad', 'CRR', 5),
)
KEY_PREFIX = 'Esta competencia específica se concreta a partir de las siguientes competencias clave:'
VALID_KEYS = {'CCL', 'CP', 'STEM', 'CD', 'CPSAA', 'CC', 'CE', 'CCEC'}
EDITORIAL_CHANGES = {
    'CA': (
        ('Los contenidos Crecimiento en Armonía se estructuran', 'Los contenidos de Crecimiento en Armonía se estructuran'),
        ('hábitos saludables que contribuya al cuidado', 'hábitos saludables que contribuyan al cuidado'),
        ('que favorezca comprender', 'que favorezcan comprender'),
        ('desde está área', 'desde esta área'),
        ('seguridad y prevención, contribuyen al cuidado', 'seguridad y prevención contribuye al cuidado'),
        ('afectivas con los demás, es el resultado', 'afectivas con los demás son el resultado'),
    ),
    'DEE': (
        ('el desarrollo de la dimensión personal y social en inseparable y complementaria', 'el desarrollo de la dimensión personal y social es inseparable y complementario'),
        ('responsabilidad hacía el medio ambiente', 'responsabilidad hacia el medio ambiente'),
        ('interés, respeto curiosidad', 'interés, respeto, curiosidad'),
    ),
    'CRR': (
        ('Aprenderán, así a utilizar', 'Aprenderán, así, a utilizar'),
        ('el alumnado estructura su pensamiento, amplían sus conocimientos sobre la realidad y establecen relaciones',
         'el alumnado estructura su pensamiento, amplía sus conocimientos sobre la realidad y establece relaciones'),
        ('desarrolla su imaginación y creatividad, construyen su identidad personal, muestran sus emociones',
         'desarrolla su imaginación y creatividad, construye su identidad personal, muestra sus emociones'),
        ('el uso saludable y responsable las tecnologías', 'el uso saludable y responsable de las tecnologías'),
        ('Éstos, potencian momentos', 'Éstos potencian momentos'),
        ('Primeras hipótesis para la compresión con mediación del adulto.', 'Primeras hipótesis para la comprensión con mediación del adulto.'),
        ('Primeras hipótesis para la interpretación y compresión.', 'Primeras hipótesis para la interpretación y comprensión.'),
    ),
}
ENDING_IDS = {'CA.2.A.1.02', 'CA.2.A.1.03', 'CA.2.A.1.12', 'CA.2.B.2.03', 'CA.2.B.2.06',
              'cri-2-c2-4-7', 'DEE.2.B.1.05'}


@dataclass(frozen=True)
class Line:
    page: int
    text: str
    x: float
    y: float
    bold: bool
    new_paragraph: bool = False


def source_lines(path: Path) -> list[Line]:
    """Agrupa fragmentos de una misma línea y excluye solo cabecera y pie."""
    result = []
    with fitz.open(path) as pdf:
        for number in range(39, 125):
            fragments = []
            for block in pdf[number - 1].get_text('dict')['blocks']:
                for row in block.get('lines', []):
                    x, y = row['bbox'][:2]
                    spans = [s for s in row['spans'] if s['text'].strip()]
                    value = ' '.join(''.join(s['text'] for s in spans).split())
                    if 90 <= y < 805 and value:
                        fragments.append((y, x, value, all('Bold' in s['font'] for s in spans)))
            rows = []
            for y, x, text, bold in sorted(fragments):
                if rows and abs(rows[-1][0] - y) < 1:
                    rows[-1][1].append((x, text, bold))
                else:
                    rows.append([y, [(x, text, bold)]])
            for y, parts in rows:
                # El glifo de viñeta puede tener otra fuente y subir o bajar 0,2 pt.
                # Una vez agrupados por altura, el orden de lectura es horizontal.
                parts.sort()
                x = parts[0][0]
                value = ' '.join(text for _, text, _ in parts)
                bold = all(bold for _, _, bold in parts)
                previous = result[-1] if result else None
                new = not previous or (previous.page == number and (y - previous.y > 23 or bold != previous.bold))
                if previous and previous.page != number:
                    new = bold or previous.text.endswith(('.', ':')) or x > 115
                    if value[0].islower():
                        new = False
                result.append(Line(number, value, x, y, bold, new))
    return result


def joined(lines: list[Line]) -> str:
    assert lines
    # Conserva el guion léxico de los compuestos partidos al final de línea.
    return re.sub(r'(?<=\w)\s*-\s+(?=\w)', '-', ' '.join(line.text for line in lines))


def provenance(lines: list[Line]) -> dict:
    return {'fuenteRef': SOURCE_ID, 'paginas': sorted({line.page for line in lines})}


def paragraphs(lines: list[Line]) -> list[str]:
    groups = []
    for line in lines:
        if not groups or line.new_paragraph:
            groups.append([])
        groups[-1].append(line)
    return [joined(group) for group in groups]


def heading(lines: list[Line], label: str) -> int:
    positions = [i for i, line in enumerate(lines) if line.text.rstrip('.') == label]
    assert len(positions) == 1, (label, positions)
    return positions[0]


def competencies(lines: list[Line], expected: int) -> list[dict]:
    starts = [(i, int(m[1])) for i, line in enumerate(lines) if (m := re.match(r'^(\d+)\.\s+', line.text))]
    assert [n for _, n in starts] == list(range(1, expected + 1)), starts
    result = []
    for index, (start, number) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        section = lines[start:end]
        ref = heading(section, KEY_PREFIX)
        statement, *description = paragraphs(section[:ref])
        assert description and statement.endswith('.'), (number, statement)
        keys = joined(section[ref + 1:]).rstrip('.').split(',')
        keys = [key.strip().replace('CCEE', 'CCEC') for key in keys]
        assert len(keys) == len(set(keys)) and set(keys) <= VALID_KEYS, keys
        result.append(dict(id=f'ce-{number}', codigoOficial=str(number),
                           enunciado={'es': re.sub(r'^\d+\.\s+', '', statement)},
                           descripcion={'es': description}, descriptoresOperativosRefs=[],
                           competenciasClaveRefs=keys, procedencia=provenance(section)))
    return result


def criteria(lines: list[Line], cycle: int, course: int | None, expected: int) -> list[dict]:
    groups, headers = [], []
    for line in lines:
        if m := re.fullmatch(r'Competencia específica (\d+)\.?', line.text):
            headers.append(int(m[1]))
        elif m := re.fullmatch(r'(\d+\.\d+)\.?\s+(.+)', line.text):
            code, value = m.groups()
            assert headers and int(code.split('.')[0]) == headers[-1], (line.page, line.text, headers)
            groups.append((code, [replace(line, text=value)]))
        else:
            assert groups, (line.page, line.text)
            groups[-1][1].append(line)
    assert headers == list(range(1, expected + 1)), headers
    assert len({code for code, _ in groups}) == len(groups)
    dimension = str(cycle) + (f'-c{course}' if course else '')
    return [dict(id=f'cri-{dimension}-{code.replace(".", "-")}', codigoOficial=code,
                 competenciaEspecificaRef=f'ce-{code.split(".")[0]}',
                 texto={'es': joined(words)}, saberesBasicosRefs=[], procedencia=provenance(words))
            for code, words in groups]


def knowledge(lines: list[Line], code: str, cycle: int, course: int | None) -> list[dict]:
    blocks = []
    for line in lines:
        if m := re.fullmatch(r'([A-I])\.?\s+(.+)', line.text):
            letter, name = m.groups()
            assert letter == chr(ord('A') + len(blocks)), (line.page, line.text)
            blocks.append((letter, [replace(line, text=name)], []))
        elif line.x < 118 and (m := re.fullmatch(r'[-−–]\s+(.+)', line.text)):
            assert blocks, (line.page, line.text)
            blocks[-1][2].append([replace(line, text=m[1])])
        else:
            assert blocks, (line.page, line.text)
            _, name, items = blocks[-1]
            (items[-1] if items else name).append(line)
    assert all(items for _, _, items in blocks)
    return [dict(codigo=letter, nombre={'es': joined(name).rstrip('.')},
                 saberes=[dict(id=f'{code}.{cycle}.{letter}.' + (f'{course}.' if course else '') + f'{index:02d}',
                               codigoOficial=None, texto={'es': joined(words)}, procedencia=provenance(words))
                          for index, words in enumerate(items, 1)]) for letter, name, items in blocks]


def apply_editorial_changes(document: dict) -> None:
    """Aplica las normalizaciones confirmadas en incidencias/es-cl.md."""
    def replace_text(node, old, new):
        count = 0
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, str):
                    count += value.count(old)
                    node[key] = value.replace(old, new)
                else:
                    count += replace_text(value, old, new)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                if isinstance(value, str):
                    count += value.count(old)
                    node[index] = value.replace(old, new)
                else:
                    count += replace_text(value, old, new)
        return count

    for old, new in EDITORIAL_CHANGES[document['materia']['codigo']]:
        assert replace_text(document, old, new) == 1, (document['id'], old)
    for dev in document['desarrollos']:
        elements = dev['criteriosEvaluacion'] + [s for b in dev['bloquesSaberes'] for s in b['saberes']]
        for item in elements:
            if item['id'] in ENDING_IDS:
                # El ID de criterio se repite en distintas áreas; solo CA omite ese punto.
                if item['id'] == 'cri-2-c2-4-7' and document['materia']['codigo'] != 'CA':
                    continue
                assert not item['texto']['es'].endswith('.')
                item['texto']['es'] += '.'


def extract() -> list[dict]:
    catalog = json.loads((NORMATIVE / 'catalogo.json').read_text(encoding='utf-8'))
    source = next(d for d in catalog['documentos'] if d['id'] == SOURCE_ID)
    pdf = NORMATIVE / source['archivo']
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == source['sha256']
    lines = source_lines(pdf)
    starts = [heading(lines, name.upper()) for _, name, _, _ in AREAS]
    documents = []
    for index, (slug, name, code, expected) in enumerate(AREAS):
        start = starts[index]
        end = starts[index + 1] if index + 1 < len(starts) else len(lines)
        area = lines[start + 1:end]
        curriculum = heading(area, 'Currículo del área')
        specific_start = heading(area, 'Competencias Específicas')
        first = heading(area, 'PRIMER CICLO')
        second = heading(area, 'SEGUNDO CICLO')
        specific = competencies(area[specific_start + 1:first], expected)
        first_course = heading(area, 'PRIMER CURSO')
        second_course = heading(area, 'SEGUNDO CURSO')
        third_course = heading(area, 'TERCER CURSO')
        assert first < second < first_course < second_course < third_course
        parts = [(1, None, area[first + 1:second]), (2, 1, area[first_course + 1:second_course]),
                 (2, 2, area[second_course + 1:third_course]), (2, 3, area[third_course + 1:])]
        developments = []
        for cycle, course, section in parts:
            assert section[0].text == 'Criterios de evaluación', section[0]
            contents = heading(section, 'Contenidos')
            development = dict(ciclo=cycle, criteriosEvaluacion=criteria(section[1:contents], cycle, course, expected),
                               bloquesSaberes=knowledge(section[contents + 1:], code, cycle, course))
            if course:
                development['cursoEnCiclo'] = course
            developments.append(development)
        documents.append({
            '$schema': '../../../../schemas/materia.schema.json', 'schemaVersion': '0.10.0',
            'id': f'es-cl.infantil.{slug}', 'territorio': 'es-cl', 'etapa': 'infantil',
            'materia': {'codigo': code, 'nombre': {'es': name},
                        'ciclos': [{'ciclo': n, 'caracter': 'obligatoria'} for n in (1, 2)]},
            'vigencia': {'entradaEnVigor': '2022-10-01', 'aplicableDesdeCurso': '2022/2023', 'hasta': None, 'estado': 'vigente'},
            'fuentes': [{'id': SOURCE_ID, 'tipo': 'decreto', 'titulo': source['titulo'],
                         'publicacion': 'Boletín Oficial de Castilla y León', 'numero': source['bocyl'],
                         'fechaPublicacion': source['fechaPublicacion'], 'cve': source['codigoBocyl'],
                         'urlOficial': source['urlOficial'], 'urlVerificacion': source['urlOficial'],
                         'anexo': 'III', 'paginasMateria': {'desde': lines[start].page, 'hasta': area[-1].page}}],
            'introduccion': {'es': paragraphs(area[:curriculum])}, 'competenciasEspecificas': specific,
            'desarrollos': developments,
            'revision': {'estado': 'revisado', 'fuenteComprobada': True, 'fechaUltimaRevision': '2026-12-02',
                         'metodo': 'Extracción por coordenadas con PyMuPDF, cotejo íntegro independiente con Poppler, inspección visual y revisión humana final.',
                         'notas': [
                             'Las competencias específicas son comunes a toda la etapa. Se conserva el primer ciclo conjunto y los tres cursos del segundo ciclo, indicados mediante ciclo y cursoEnCiclo, conforme al artículo 8.4.',
                             'competenciasClaveRefs recoge vínculos con competencias clave; descriptoresOperativosRefs permanece vacío porque la fuente no publica descriptores numerados.',
                             'Las listas explícitas de competencias clave se toman del desarrollo narrativo del anexo III; el anexo IV ofrece el mapa de relaciones para su contraste.',
                             'La introducción incluye la presentación del área, sus contribuciones, la explicación de los elementos curriculares y las orientaciones metodológicas anteriores al currículo.',
                             'Las abreviaturas de área y los identificadores individuales de saberes son internos del proyecto. En el segundo ciclo, el penúltimo número del identificador de saber indica el curso dentro del ciclo.',
                             'Los criterios conservan su numeración oficial. La fuente no publica correspondencias entre criterios y contenidos; saberesBasicosRefs permanece vacío.',
                         ]},
        })
    for document in documents:
        apply_editorial_changes(document)
    return documents


def main() -> None:
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for document in extract():
        print(json.dumps({'area': document['materia']['codigo'], 'competencias': len(document['competenciasEspecificas']),
                          'vinculosClave': sum(len(c['competenciasClaveRefs']) for c in document['competenciasEspecificas']),
                          'desarrollos': [{'ciclo': d['ciclo'], 'cursoEnCiclo': d.get('cursoEnCiclo'),
                                           'criterios': len(d['criteriosEvaluacion']),
                                           'saberes': sum(len(b['saberes']) for b in d['bloquesSaberes'])} for d in document['desarrollos']]}, ensure_ascii=False))
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            (DEST / (document['id'].rsplit('.', 1)[-1] + '.json')).write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
