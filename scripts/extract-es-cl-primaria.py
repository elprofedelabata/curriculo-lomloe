"""Extrae las diez áreas de Primaria del Decreto 38/2022 de Castilla y León."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import re
import sys

from es_cl_final_changes import apply_final_changes
import fitz

ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / 'sources/es-cl/normativa'
DEST = ROOT / 'data/es-cl/primaria/materias'
SOURCE_ID = 'es-cl-primaria-decreto-38-2022'
AREAS = (
    ('ciencias-de-la-naturaleza', 'Ciencias de la Naturaleza', 'CN'),
    ('ciencias-sociales', 'Ciencias Sociales', 'CS'),
    ('educacion-plastica-y-visual', 'Educación Plástica y Visual', 'EPV'),
    ('musica-y-danza', 'Música y Danza', 'MD'),
    ('educacion-fisica', 'Educación Física', 'EF'),
    ('lengua-castellana-y-literatura', 'Lengua Castellana y Literatura', 'LCL'),
    ('lengua-extranjera', 'Lengua Extranjera', 'LE'),
    ('matematicas', 'Matemáticas', 'MAT'),
    ('educacion-en-valores-civicos-y-eticos', 'Educación en Valores Cívicos y Éticos', 'EVCE'),
    ('segunda-lengua-extranjera', 'Segunda Lengua Extranjera', 'SLE'),
)
COURSES = {'PRIMER CURSO': 1, 'SEGUNDO CURSO': 2, 'TERCER CURSO': 3,
           'CUARTO CURSO': 4, 'QUINTO CURSO': 5, 'SEXTO CURSO': 6}
LANGUAGES = (('de', 'Alemán'), ('fr', 'Francés'), ('en', 'Inglés'), ('it', 'Italiano'), ('pt', 'Portugués'))
VALID_DESCRIPTORS = {f'{prefix}{i}' for prefix, total in [('CCL', 5), ('CP', 3), ('STEM', 5), ('CD', 5), ('CPSAA', 5), ('CC', 4), ('CE', 3), ('CCEC', 4)] for i in range(1, total + 1)}
PREFIX = 'Esta competencia específica se conecta con los siguientes descriptores operativos:'
DESCRIPTOR_ALIASES = {'CCL4STEM1': 'CCL4,STEM1', 'CCL2CCL3': 'CCL2,CCL3', 'CAPSAA3': 'CPSAA3'}
EDITORIAL_CHANGES = {
    'CN': [('que el alumnado a adquiera', 'que el alumnado adquiera', 1)],
    'CS': [('el conocimiento, compresión, respeto', 'el conocimiento, comprensión, respeto', 1)],
    'LE': [('para la compresión podrían ser', 'para la comprensión podrían ser', 1), ('un peut', 'un peu', 6), ('Hilfel!', 'Hilfe!', 4)],
    'SLE': [('para la compresión podrían ser', 'para la comprensión podrían ser', 1), ('un peut', 'un peu', 1), ('Hilfel!', 'Hilfe!', 1), ('capacidad capacidad', 'capacidad', 1)],
}
SABER_EDITS = {
    'MAT.2.A.2.03': [('hasta 999).', 'hasta 999.')],
    'MAT.3.A.2.04': [('hasta 9999).', 'hasta 9999.')],
    'MAT.4.C.1.06': [('cuerda, y arco).', 'cuerda y arco.')],
    'LE.6.D.1.01': [('disyunción (or)', 'disyunción (oder)')],
    'LE.6.D.4.01': [('disyunciones (o, ma), oposición (aber) causa', 'disyunción (o), oposición (ma), causa')],
    'LE.2.D.2.03': [('(p. exp: J’aime la salade!', '(p. exp: J’aime la salade!)')],
    'LE.2.D.3.11': [('(like, love, hate).)', '(like, love, hate).')],
    'LE.5.D.2.08': [('un morceau de; grado', 'un morceau de); grado')],
    'LE.6.D.2.08': [('un morceau de; grado', 'un morceau de); grado')],
    'LE.6.D.1.03': [('Entschuldigung!; Wie', 'Entschuldigung!); Wie')],
    'LE.6.D.1.06': [('obligación (müssen; capacidad', 'obligación (müssen); capacidad')],
    'LE.3.D.5.07': [('demostrativos y pronombres; cualidad', 'demostrativos y pronombres); cualidad')],
    'LE.4.D.5.07': [('demostrativos y pronombres; cualidad muito', 'demostrativos y pronombres); cualidad: muito')],
    'LE.5.D.5.07': [('demostrativos y pronombres; cualidad muito', 'demostrativos y pronombres); cualidad: muito')],
    'LE.4.D.5.08': [('metade); grado', 'metade; grado')],
    'LE.5.D.5.08': [('metade); grado', 'metade; grado')],
    'LE.6.D.5.08': [('metade); grado', 'metade; grado')],
    'LE.4.D.5.10': [('primeiro); às vezes', 'primeiro; às vezes')],
    'LE.5.D.5.06': [('valor de cortesia), intención', 'valor de cortesia, intención')],
    'SLE.6.D.2.02': [('Oui + phrases affirmatives)', 'Oui + phrases affirmatives')],
    'SLE.6.D.4.03': [('frases exclamativas, p.e. Adoro l’insalata!);', 'frases exclamativas (p.e. Adoro l’insalata!);')],
}


@dataclass(frozen=True)
class Line:
    page: int
    text: str
    x: float
    y: float
    bold: bool
    new_paragraph: bool = False
    table: bool = False


def orient(page):
    directions = Counter(tuple(line['dir']) for block in page.get_text('dict')['blocks']
                         for line in block.get('lines', []) if any(s['text'].strip() for s in line['spans']))
    if directions.most_common(1)[0][0] == (0., -1.) and page.rotation != 90:
        # Dos páginas del original no declaran el giro de su contenido.
        # El cambio se limita a este objeto en memoria; el PDF original se conserva.
        page.set_rotation(90)
    return page.rotation_matrix


def page_rows(page, number: int, clip=None) -> list[Line]:
    matrix = orient(page)
    fragments = []
    for block in page.get_text('dict')['blocks']:
        for row in block.get('lines', []):
            spans = [s for s in row['spans'] if s['text'].strip()]
            # Los fragmentos que solo contienen espacios también separan palabras.
            text = ' '.join(''.join(s['text'] for s in row['spans']).split())
            text = re.sub(r'\(\s+\)', '()', text)
            box = fitz.Rect(row['bbox']) * matrix
            if not text or box.y0 < 94 or text.startswith(('CV: BOCYL', 'http://bocyl', 'D.L.:')):
                continue
            if clip and not fitz.Rect(clip).contains(box.tl + (box.br - box.tl) * .5):
                continue
            fragments.append((box.y0, box.x0, text, all('Bold' in s['font'] for s in spans)))
    rows = []
    for y, x, text, bold in sorted(fragments):
        if rows and abs(rows[-1][0] - y) < 1.6:
            rows[-1][1].append((x, text, bold))
        else:
            rows.append([y, [(x, text, bold)]])
    result = []
    for y, parts in rows:
        parts.sort()
        x = parts[0][0]
        text = ' '.join(t for _, t, _ in parts)
        bold = all(b for _, _, b in parts)
        result.append(Line(number, text, x, y, bold))
    return result


def source_lines(pdf) -> list[Line]:
    result = []
    for number in range(71, 524):
        page = pdf[number - 1]
        orient(page)
        if page.rotation == 90:
            result.append(Line(number, '[[TABLA]]', 0, 0, False, table=True))
            continue
        for line in page_rows(page, number):
            previous = result[-1] if result else None
            new = not previous or (previous.page == number and (line.y - previous.y > 23 or line.bold != previous.bold))
            if previous and previous.page != number:
                new = line.bold or previous.text.endswith(('.', ':')) or line.x > 115
                if line.text[0].islower():
                    new = False
            result.append(replace(line, new_paragraph=new))
    return result


def joined(lines: list[Line]) -> str:
    assert lines
    return re.sub(r'(?<=\w)\s*-\s+(?=\w)', '-', ' '.join(l.text for l in lines))


def provenance(lines: list[Line]) -> dict:
    assert lines
    return {'fuenteRef': SOURCE_ID, 'paginas': sorted({l.page for l in lines})}


def paragraphs(lines: list[Line]) -> list[str]:
    groups = []
    for line in lines:
        if not groups or line.new_paragraph:
            groups.append([])
        groups[-1].append(line)
    return [joined(group) for group in groups]


def heading(lines: list[Line], label: str) -> int:
    matches = [i for i, l in enumerate(lines) if l.text.rstrip('.').casefold() == label.casefold()]
    assert len(matches) == 1, (label, matches)
    return matches[0]


def descriptors(text: str, where) -> list[str]:
    text = re.sub(r'\s+', '', text).rstrip('.')
    for old, new in DESCRIPTOR_ALIASES.items():
        text = text.replace(old, new)
    values = text.split(',')
    assert set(values) <= VALID_DESCRIPTORS, (where, values, set(values) - VALID_DESCRIPTORS)
    assert len(values) == len(set(values)), (where, values)
    return values


def competencies(lines: list[Line], code: str) -> list[dict]:
    starts = [(i, int(m[1])) for i, l in enumerate(lines) if (m := re.match(r'^(\d+)\.\s+', l.text))]
    assert [n for _, n in starts] == list(range(1, len(starts) + 1)), (code, starts)
    result = []
    for index, (start, number) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        section = lines[start:end]
        refs_at = [i for i, line in enumerate(section) if line.text.startswith('Esta competencia específica se conecta')]
        assert len(refs_at) == 1, (code, number, refs_at)
        ref = refs_at[0]
        statement, *description = paragraphs(section[:ref])
        assert description and statement.endswith('.'), (code, number, statement)
        reference = re.fullmatch(r'Esta competencia específica se conecta con los siguientes descriptores(?: operativos)?:\s*(.+)', joined(section[ref:]))
        assert reference, (code, number, joined(section[ref:]))
        refs = descriptors(reference[1], (code, number, section[ref].page))
        result.append(dict(id=f'ce-{number}', codigoOficial=str(number),
                           enunciado={'es': re.sub(r'^\d+\.\s+', '', statement)}, descripcion={'es': description},
                           descriptoresOperativosRefs=refs, procedencia=provenance(section)))
    return result


def criteria(lines: list[Line], area: str, course: int, expected: int) -> list[dict]:
    headers, groups = [], []
    for line in lines:
        if m := re.fullmatch(r'Competencia específica (\d+)\.?', line.text):
            headers.append(int(m[1]))
        elif m := re.fullmatch(r'(\d+\.\d+)\.?\s*([^\W\d_].*)', line.text):
            code, value = m.groups()
            assert headers and int(code.split('.')[0]) == headers[-1], (area, course, line.page, line.text, headers)
            groups.append((code, [replace(line, text=value)]))
        else:
            assert groups, (area, course, line.page, line.text)
            groups[-1][1].append(line)
    assert headers == list(range(1, expected + 1)), (area, course, headers, expected)
    assert len(set(c for c, _ in groups)) == len(groups), (area, course, [c for c, _ in groups])
    result = []
    for code, words in groups:
        full = joined(words)
        m = re.fullmatch(r'(.+?)\s*\(([^()]*)\)\.?', full)
        assert m, (area, course, code, full)
        text, refs = m.groups()
        refs = descriptors(refs, (area, course, code, words[0].page))
        result.append(dict(id=f'cri-{course}-{code.replace(".", "-")}', codigoOficial=code,
                           competenciaEspecificaRef=f'ce-{code.split(".")[0]}', texto={'es': text.strip()},
                           descriptoresOperativosRefs=refs, saberesBasicosRefs=[], procedencia=provenance(words)))
    return result


def saber(words: list[Line], identifier: str) -> dict:
    return dict(id=identifier, codigoOficial=None, texto={'es': joined(words)}, procedencia=provenance(words))


def knowledge(lines: list[Line], code: str, course: int) -> list[dict]:
    blocks = []
    for line in lines:
        if line.table:
            continue
        if m := re.fullmatch(r'([A-ZÑ])\.?\s+(.+)', line.text):
            letter, name = m.groups()
            assert letter not in {b['letter'] for b in blocks}, (line.page, line.text)
            blocks.append(dict(letter=letter, name=[replace(line, text=name)], parts=[], items=[]))
            continue
        assert blocks, (code, course, line.page, line.text)
        block = blocks[-1]
        part_text = re.sub(r'^[-−–]\s+(?=\d+\.)', '', line.text)
        if line.x < 118 and (m := re.fullmatch(r'(\d+(?:\.\d+)*)\.\s+([^\W\d_].*)', part_text)):
            number, title = m.groups()
            assert not block['items'], (code, course, line.page, line.text)
            block['parts'].append(dict(number=number, name=[replace(line, text=title)], items=[]))
            continue
        container = block['parts'][-1] if block['parts'] else block
        if line.x < 118 and (m := re.fullmatch(r'[-−–]\s+(.+)', line.text)):
            container['items'].append([replace(line, text=m[1])])
        elif line.x < 118 and line.text in {'-', '−', '–'}:
            # Viñeta vacía sin contenido: se conserva como particularidad de formato en el cotejo.
            continue
        else:
            (container['items'][-1] if container['items'] else container['name']).append(line)
    result = []
    for b in blocks:
        block = dict(codigo=b['letter'], nombre={'es': joined(b['name']).rstrip('.')})
        if b['parts']:
            block['apartados'] = []
            for position, part in enumerate(b['parts'], 1):
                assert part['items'], (code, course, part)
                block['apartados'].append(dict(codigo=part['number'], nombre={'es': joined(part['name']).rstrip('.')},
                    saberes=[saber(words, f'{code}.{course}.{b["letter"]}.{position}.{n:02d}') for n, words in enumerate(part['items'], 1)]))
        else:
            assert b['items'], (code, course, b['letter'])
            block['saberes'] = [saber(words, f'{code}.{course}.{b["letter"]}.{n:02d}') for n, words in enumerate(b['items'], 1)]
        result.append(block)
    return result


def language_tables(pdf, pages: list[int], code: str, course: int) -> dict:
    groups = [[] for _ in LANGUAGES]
    for number in pages:
        page = pdf[number - 1]
        orient(page)
        tables = page.find_tables().tables
        assert len(tables) == 1, (number, len(tables))
        table = tables[0]
        assert table.col_count == 5
        row = table.rows[-1]
        for index, cell in enumerate(row.cells):
            lines = page_rows(page, number, clip=cell)
            groups[index].extend(lines)
    parts = []
    for index, ((tag, name), lines) in enumerate(zip(LANGUAGES, groups), 1):
        items = []
        for line in lines:
            if m := re.fullmatch(r'[-−–]\s+(.+)', line.text):
                items.append([replace(line, text=m[1])])
            else:
                assert items, (number, name, line.text)
                items[-1].append(line)
        parts.append(dict(codigo=tag, nombre={'es': name}, saberes=[saber(words, f'{code}.{course}.D.{index}.{n:02d}') for n, words in enumerate(items, 1)]))
    return dict(codigo='D', nombre={'es': 'Estructuras sintáctico-discursivas'}, apartados=parts)


def apply_editorial_changes(document):
    """Aplica las decisiones de Primaria confirmadas por el usuario el 2 de diciembre de 2026."""
    def substitute(node, old, new):
        count = 0
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, str):
                    count += value.count(old); node[key] = value.replace(old, new)
                else:
                    count += substitute(value, old, new)
        elif isinstance(node, list):
            for i, value in enumerate(node):
                if isinstance(value, str):
                    count += value.count(old); node[i] = value.replace(old, new)
                else:
                    count += substitute(value, old, new)
        return count
    for old, new, expected in EDITORIAL_CHANGES.get(document['materia']['codigo'], []):
        assert substitute(document, old, new) == expected, (document['id'], old)
    for dev in document['desarrollos']:
        for block in dev['bloquesSaberes']:
            for part in block.get('apartados', [block]):
                for item in part['saberes']:
                    for old, new in SABER_EDITS.get(item['id'], []):
                        assert item['texto']['es'].count(old) == 1, (item['id'], old)
                        item['texto']['es'] = item['texto']['es'].replace(old, new)


def extract() -> list[dict]:
    cat = json.loads((NORMATIVE / 'catalogo.json').read_text(encoding='utf-8'))
    src = next(d for d in cat['documentos'] if d['id'] == SOURCE_ID)
    path = NORMATIVE / src['archivo']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == src['sha256']
    pdf = fitz.open(path)
    lines = source_lines(pdf)
    starts = []
    for _, name, _ in AREAS:
        candidates = [i for i, line in enumerate(lines) if line.bold and line.text == name.upper()]
        assert len(candidates) == 1, (name, candidates)
        starts.append(candidates[0])
    result = []
    for index, (slug, name, code) in enumerate(AREAS):
        start = starts[index]
        end = starts[index + 1] if index + 1 < len(starts) else len(lines)
        area = lines[start + 1:end]
        curriculum = heading(area, 'Currículo del área')
        ce_start = heading(area, 'Competencias específicas')
        course_starts = [(i, COURSES[l.text]) for i, l in enumerate(area) if l.text in COURSES]
        assert [c for _, c in course_starts] == ([6] if code == 'EVCE' else [5, 6] if code == 'SLE' else list(range(1, 7)))
        specific = competencies(area[ce_start + 1:course_starts[0][0]], code)
        developments = []
        for i, (first, course) in enumerate(course_starts):
            last = course_starts[i + 1][0] if i + 1 < len(course_starts) else len(area)
            section = area[first + 1:last]
            assert section[0].text == 'Criterios de evaluación', (code, course, section[0])
            contents = heading(section, 'Contenidos')
            blocks = knowledge(section[contents + 1:], code, course)
            table_pages = [l.page for l in section if l.table]
            if table_pages:
                assert code in {'LE', 'SLE'} and [b['codigo'] for b in blocks] == ['A', 'B', 'C']
                blocks.append(language_tables(pdf, table_pages, code, course))
            developments.append(dict(curso=course, criteriosEvaluacion=criteria(section[1:contents], code, course, len(specific)), bloquesSaberes=blocks))
        notes = [
            'Las competencias específicas son comunes a toda la etapa. Los criterios y contenidos se conservan por curso, conforme al artículo 9.4.',
            'Se conservan los descriptores publicados tanto para cada competencia específica como para cada criterio de evaluación.',
            'Las listas explícitas de descriptores se toman del desarrollo narrativo del anexo III; el anexo IV ofrece los mapas de relaciones para su contraste.',
            'Las abreviaturas de área y los identificadores individuales de contenidos son internos del proyecto; codigoOficial es null en los contenidos publicados con viñetas.',
            'La fuente no presenta correspondencias directas entre criterios y contenidos; saberesBasicosRefs permanece vacío.',
            'La disposición final primera implanta el currículo en 2022/2023 para primero, tercero y quinto y en 2023/2024 para segundo, cuarto y sexto.',
            'La introducción conserva la presentación, las contribuciones, las explicaciones de los elementos curriculares y las orientaciones anteriores al currículo del área.',
        ]
        if code in {'LE', 'SLE'}:
            notes.append('D es un identificador interno para agrupar la tabla publicada sin letra bajo el título Estructuras sintáctico-discursivas; no designa un cuarto bloque oficial. Sus apartados de, fr, en, it y pt identifican respectivamente alemán, francés, inglés, italiano y portugués. Los ordinales de idioma en los id de contenidos son internos.')
        if code == 'EVCE':
            notes.append('Educación en Valores Cívicos y Éticos se imparte únicamente en sexto según el artículo 15.2; su implantación corresponde a 2023/2024.')
        if code == 'SLE':
            notes.append('El artículo 15.3.a permite a los centros impartir Segunda Lengua Extranjera en quinto y sexto; se representa como área optativa de la oferta del centro.')
        doc = {
            '$schema': '../../../../schemas/materia.schema.json', 'schemaVersion': '0.10.0', 'id': f'es-cl.primaria.{slug}',
            'territorio': 'es-cl', 'etapa': 'primaria',
            'materia': {'codigo': code, 'nombre': {'es': name}, 'cursos': [{'curso': c, 'caracter': 'optativa' if code == 'SLE' else 'obligatoria'} for _, c in course_starts]},
            'vigencia': {'entradaEnVigor': '2022-10-01', 'aplicableDesdeCurso': '2023/2024' if code == 'EVCE' else '2022/2023', 'hasta': None, 'estado': 'vigente'},
            'fuentes': [{'id': SOURCE_ID, 'tipo': 'decreto', 'titulo': src['titulo'], 'publicacion': 'Boletín Oficial de Castilla y León',
                         'numero': src['bocyl'], 'fechaPublicacion': src['fechaPublicacion'], 'cve': src['codigoBocyl'],
                         'urlOficial': src['urlOficial'], 'urlVerificacion': src['urlOficial'], 'anexo': 'III',
                         'paginasMateria': {'desde': lines[start].page, 'hasta': area[-1].page}}],
            'introduccion': {'es': paragraphs(area[:curriculum])}, 'competenciasEspecificas': specific, 'desarrollos': developments,
            'revision': {'estado': 'revisado', 'fuenteComprobada': True, 'fechaUltimaRevision': '2026-12-02',
                         'metodo': 'Extracción por coordenadas con PyMuPDF, cotejo íntegro independiente con Poppler, inspección visual y revisión humana final.', 'notas': notes},
        }
        apply_editorial_changes(doc)
        apply_final_changes(doc)
        result.append(doc)
    return result


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write', action='store_true')
    args = ap.parse_args()
    for doc in extract():
        stats = [{'curso': d['curso'], 'criterios': len(d['criteriosEvaluacion']),
                  'contenidos': sum(len(b.get('saberes', [])) + sum(len(p['saberes']) for p in b.get('apartados', [])) for b in d['bloquesSaberes'])} for d in doc['desarrollos']]
        print(json.dumps({'area': doc['materia']['codigo'], 'competencias': len(doc['competenciasEspecificas']), 'cursos': stats}, ensure_ascii=False))
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            (DEST / (doc['id'].rsplit('.', 1)[-1] + '.json')).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
