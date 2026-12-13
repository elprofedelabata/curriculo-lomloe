"""Extrae los cuatro ejes del anexo 2 del Decreto catalán 21/2023.

Los criterios de final de etapa se publican una sola vez. Los desarrollos por
ciclo contienen únicamente los saberes que la fuente atribuye a ese ciclo.
Sin --write comprueba la extracción; con --write genera los JSON canónicos.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sys

import fitz


ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / 'sources/es-ct/normativa'
DEST = ROOT / 'data/es-ct/infantil/materias'
SOURCE_ID = 'es-ct-infantil-decreto-21-2023'
AXES = (
    ('eix-1-autonomia-i-confianca', 'EAC', 4),
    ('eix-2-comunicacio-i-llenguatges', 'ECL', 2),
    ('eix-3-descoberta-de-lentorn', 'EEC', 3),
    ('eix-4-diversitat-del-mon', 'EDM', 2),
)
CRITERIA = "Criteris d'avaluació de final d'etapa"
TITLE_FOUR = "Eix 4. Un infant que forma part de la diversitat del món que l'envolta"
EDITORIAL = {
    'ECL': (
        ('la literatura, oral i escrita ofereix', 'la literatura, oral i escrita, ofereix'),
        ('i li permeten anar prenent consciència', 'i li permet anar prenent consciència'),
    ),
    'EEC': (
        ('el foment de la valoració a la diversitat', 'el foment de la valoració de la diversitat'),
        ('La curiositat i la capacitat investigadora és inherent',
         'La curiositat i la capacitat investigadora són inherents'),
    ),
}


@dataclass(frozen=True)
class Line:
    page: int
    text: str
    y: float
    bold: bool
    italic: bool


def source_lines(path: Path) -> list[Line]:
    result = []
    with fitz.open(path) as pdf:
        for number in range(18, 39):
            fragments = []
            for block in pdf[number - 1].get_text('dict')['blocks']:
                for row in block.get('lines', []):
                    x, y = row['bbox'][:2]
                    spans = [s for s in row['spans'] if s['text'].strip()]
                    # Los espacios aislados entre tramos en cursiva y puntuación
                    # también forman parte del texto, aunque no definan su estilo.
                    value = ' '.join(''.join(s['text'] for s in row['spans']).split())
                    if 90 <= y < 790 and value:
                        fragments.append((y, x, value,
                                          all('Bold' in s['font'] for s in spans),
                                          all('Italic' in s['font'] for s in spans)))
            rows = []
            for y, x, value, bold, italic in sorted(fragments):
                if rows and abs(rows[-1][0] - y) < 1:
                    rows[-1][1].append((x, value, bold, italic))
                else:
                    rows.append([y, [(x, value, bold, italic)]])
            for y, parts in rows:
                parts.sort()
                result.append(Line(number, ' '.join(p[1] for p in parts), y,
                                   all(p[2] for p in parts), all(p[3] for p in parts)))
    end = next(i for i, line in enumerate(result) if line.text == 'Annex 3')
    return result[:end]


def joined(lines: list[Line]) -> str:
    assert lines
    return re.sub(r'(?<=\w)-\s+(?=\w)', '-', ' '.join(line.text for line in lines))


def provenance(lines: list[Line]) -> dict:
    return {'fuenteRef': SOURCE_ID, 'paginas': sorted({line.page for line in lines})}


def paragraphs(lines: list[Line]) -> list[str]:
    groups = []
    for line in lines:
        if not groups:
            groups.append([])
        elif groups[-1]:
            previous = groups[-1][-1]
            new = line.page == previous.page and line.y - previous.y > 14
            if line.page != previous.page:
                new = previous.text.endswith(('.', '…')) and not line.text[0].islower()
            if new:
                groups.append([])
        groups[-1].append(line)
    return [joined(group) for group in groups]


def bullets(lines: list[Line]) -> list[list[Line]]:
    groups = []
    for line in lines:
        if line.text.startswith('- '):
            groups.append([])
        assert groups, line
        groups[-1].append(line)
    return groups


def knowledge(lines: list[Line], code: str, competence: int, offset: int) -> list[tuple[int, dict]]:
    """Los títulos en cursiva delimitan bloques; cada viñeta es un saber."""
    result = []
    i = 0
    current_name = None
    current_letter = None
    while i < len(lines):
        line = lines[i]
        if line.italic:
            title = [line]
            i += 1
            while i < len(lines) and lines[i].italic:
                title.append(lines[i])
                i += 1
            current_name = joined(title)
            current_letter = chr(ord('A') + offset)
            offset += 1
            continue
        assert line.text in ('Primer cicle', 'Segon cicle'), line
        assert current_name and current_letter
        cycle = 1 if line.text == 'Primer cicle' else 2
        i += 1
        start = i
        while i < len(lines) and not lines[i].italic and lines[i].text not in ('Primer cicle', 'Segon cicle'):
            i += 1
        items = bullets(lines[start:i])
        assert items
        block = {'codigo': current_letter, 'nombre': {'ca': current_name},
                 'competenciaEspecificaRef': f'ce-{competence}', 'saberes': []}
        for ordinal, group in enumerate(items, 1):
            block['saberes'].append({'id': f'{code}.{cycle}.{current_letter}.{ordinal}',
                                    'codigoOficial': None, 'texto': {'ca': joined(group)[2:]},
                                    'procedencia': provenance(group)})
        result.append((cycle, block))
    return result


def apply_editorial_changes(document: dict) -> None:
    for old, new in EDITORIAL.get(document['materia']['codigo'], ()):
        hits = 0

        def walk(value):
            nonlocal hits
            if isinstance(value, dict):
                for key, child in value.items():
                    if isinstance(child, str):
                        hits += child.count(old)
                        value[key] = child.replace(old, new)
                    else:
                        walk(child)
            elif isinstance(value, list):
                for i, child in enumerate(value):
                    if isinstance(child, str):
                        hits += child.count(old)
                        value[i] = child.replace(old, new)
                    else:
                        walk(child)

        walk(document)
        assert hits == 1, (old, hits)


def extract() -> list[dict]:
    catalog = json.loads((NORMATIVE / 'catalogo.json').read_text(encoding='utf-8'))
    source = next(d for d in catalog['documentos'] if d['id'] == SOURCE_ID)
    path = NORMATIVE / source['archivo']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == source['sha256']
    lines = source_lines(path)
    starts = [i for i, line in enumerate(lines) if re.match(r'^Eix [1-4]\. ', line.text)]
    assert len(starts) == 4
    documents = []
    for number, (slug, code, expected) in enumerate(AXES, 1):
        start = starts[number - 1]
        end = starts[number] if number < 4 else len(lines)
        axis = lines[start + 1:end]
        name = lines[start].text if number != 4 else TITLE_FOUR
        competency_starts = [i for i, line in enumerate(axis) if line.text.startswith('Competència específica ')]
        assert len(competency_starts) == expected, (code, len(competency_starts))
        intro = [line for line in axis[:competency_starts[0]] if line.text != 'Competències específiques de l\'etapa']
        competencies = []
        criteria = []
        cycles = {c: {'ciclo': c, 'orientativo': c == 1,
                      'criteriosEvaluacion': [], 'bloquesSaberes': []} for c in (1, 2)}
        offset = 0
        for ordinal, ce_start in enumerate(competency_starts, 1):
            ce_end = competency_starts[ordinal] if ordinal < expected else len(axis)
            section = axis[ce_start:ce_end]
            statement_end = 1
            while statement_end < len(section) and section[statement_end].bold:
                statement_end += 1
            statement = section[:statement_end]
            assert joined(statement).startswith(f'Competència específica {ordinal}. ')
            criterion_start = next(i for i, line in enumerate(section) if line.text == CRITERIA)
            knowledge_start = next(i for i, line in enumerate(section) if line.text == 'Sabers')
            competencies.append({'id': f'ce-{ordinal}', 'codigoOficial': str(ordinal),
                                 'enunciado': {'ca': joined(statement).split('. ', 1)[1]},
                                 'descripcion': {'ca': paragraphs(section[statement_end:criterion_start])},
                                 'descriptoresOperativosRefs': [],
                                 'procedencia': provenance(section[:criterion_start])})
            for index, group in enumerate(bullets(section[criterion_start + 1:knowledge_start]), 1):
                criteria.append({'id': f'cri-etapa-{ordinal}-{index}', 'codigoOficial': None,
                                 'competenciaEspecificaRef': f'ce-{ordinal}',
                                 'texto': {'ca': joined(group)[2:]}, 'saberesBasicosRefs': [],
                                 'procedencia': provenance(group)})
            blocks = knowledge(section[knowledge_start + 1:], code, ordinal, offset)
            for cycle, block in blocks:
                cycles[cycle]['bloquesSaberes'].append(block)
            offset = 1 + max(ord(block['codigo']) - ord('A') for _, block in blocks)
        document = {
            '$schema': '../../../../schemas/materia.schema.json', 'schemaVersion': '0.11.0',
            'id': f'es-ct.infantil.{slug}', 'territorio': 'es-ct', 'etapa': 'infantil',
            'materia': {'codigo': code, 'nombre': {'ca': name},
                        'ciclos': [{'ciclo': c, 'caracter': 'obligatoria'} for c in (1, 2)]},
            'vigencia': {'entradaEnVigor': '2023-02-10', 'aplicableDesdeCurso': '2022/2023',
                         'hasta': None, 'estado': 'vigente'},
            'fuentes': [{'id': SOURCE_ID, 'tipo': 'decreto', 'titulo': source['titulo'],
                         'publicacion': 'Diari Oficial de la Generalitat de Catalunya',
                         'numero': source['dogc'], 'fechaPublicacion': source['fechaPublicacion'],
                         'cve': source['codigoDogc'], 'urlOficial': source['urlOficial'],
                         'urlVerificacion': source['urlFicha'], 'anexo': '2',
                         'paginasMateria': {'desde': lines[start].page, 'hasta': lines[end - 1].page}}],
            'introduccion': {'ca': paragraphs(intro)}, 'competenciasEspecificas': competencies,
            'desarrollos': [cycles[1], cycles[2], {'ambito': 'final-etapa', 'criteriosEvaluacion': criteria,
                                                 'bloquesSaberes': []}],
            'revision': {'estado': 'revisado', 'fuenteComprobada': True, 'fechaUltimaRevision': '2026-12-13',
                         'metodo': 'Extracción por coordenadas con PyMuPDF, cotejo íntegro con Poppler, inspección visual y revisión humana final.',
                         'notas': [
                             'La unidad curricular es un eje de desarrollo y aprendizaje, no un área. Se conserva el texto en catalán.',
                             'El artículo 6.3 establece competencias específicas comunes a los dos ciclos; el artículo 6.4 publica criterios solo de final de etapa y el artículo 6.5 secuencia los saberes por ciclos.',
                             'Los criterios se almacenan una sola vez en el desarrollo con ambito final-etapa. Los desarrollos de los ciclos contienen únicamente saberes; sus criteriosEvaluacion quedan vacíos.',
                             'El artículo 6.7 atribuye carácter orientativo a los elementos curriculares del primer ciclo; se indica mediante orientativo en su desarrollo. La etapa es voluntaria conforme al artículo 1.2.',
                             'Las abreviaturas de eje, los ID cri-etapa y las letras e identificadores de saberes son internos del proyecto. codigoOficial es null en criterios y saberes porque se publican como viñetas sin número.',
                             'competenciaEspecificaRef en cada bloque conserva su publicación bajo una competencia. No se infieren correspondencias individuales entre criterios y saberes; saberesBasicosRefs permanece vacío.',
                             'La fuente no publica vínculos individuales con descriptores operativos ni competencias clave; no se atribuyen a las competencias específicas.',
                         ]},
        }
        apply_editorial_changes(document)
        documents.append(document)
    assert sum(len(d['competenciasEspecificas']) for d in documents) == 11
    assert sum(len(s['criteriosEvaluacion']) for d in documents for s in d['desarrollos']) == 46
    return documents


def main() -> None:
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for document in extract():
        print(json.dumps({'eje': document['materia']['codigo'],
                          'paginas': document['fuentes'][0]['paginasMateria'],
                          'competencias': len(document['competenciasEspecificas']),
                          'criteriosFinalEtapa': len(document['desarrollos'][2]['criteriosEvaluacion']),
                          'saberes': {d['ciclo']: sum(len(b['saberes']) for b in d['bloquesSaberes'])
                                      for d in document['desarrollos'] if 'ciclo' in d}}, ensure_ascii=False))
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            (DEST / (document['id'].rsplit('.', 1)[-1] + '.json')).write_text(
                json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
