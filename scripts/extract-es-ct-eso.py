"""Extrae el anexo 3 del Decreto 175/2022 con los cambios del Decreto 480/2024."""

from __future__ import annotations

import argparse
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import runpy
import string

import fitz


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'sources/es-ct/normativa'
DEST = ROOT / 'data/es-ct/eso/materias'
BASE = 'es-ct-educacion-basica-decreto-175-2022'
MOD = 'es-ct-educacion-basica-decreto-480-2024'
MATH_GUIDE = 'es-ct-eso-orientaciones-cuarto-2026'
DOIGC = 'https://documents.espai.educacio.gencat.cat/IPCNormativa/DOIGC/DOIGC_Curriculum.pdf#page=202'
DECODE_PRIMARY = runpy.run_path(str(ROOT / 'scripts/extract-es-ct-primaria.py'))['decode_font']
FIRST = (1, 2, 3)
ALL = (1, 2, 3, 4)
FOURTH = (4,)
COMMON = ((1, 2), (3, 4))
DISTINCT = (FIRST, FOURTH)


@dataclass(frozen=True)
class Chapter:
    start: int
    end: int
    competencies: int
    groups: tuple
    subjects: tuple
    source: str = BASE


# Slug, abreviatura, título, cursos y cursos en los que es optativa.
CHAPTERS = (
    Chapter(197, 214, 10, COMMON, (
        ('aranes-i-literatura', 'AIL', 'Aranès i Literatura a l’Aran', ALL, ()),
        ('llengua-castellana-i-literatura', 'LCL', 'Llengua Castellana i Literatura', ALL, ()),
        ('llengua-catalana-i-literatura', 'LCAT', 'Llengua Catalana i Literatura', ALL, ()),
    )),
    Chapter(215, 231, 10, COMMON, (('llengua-estrangera', 'LE', 'Llengua Estrangera', ALL, ()),)),
    Chapter(232, 243, 10, (ALL,), (('segona-llengua-estrangera', 'SLE', 'Segona Llengua Estrangera', ALL, ALL),)),
    Chapter(244, 249, 4, (FOURTH,), (('arts-esceniques-i-dansa', 'AED', 'Arts Escèniques i Dansa', FOURTH, FOURTH),)),
    Chapter(250, 264, 6, DISTINCT, (('biologia-i-geologia', 'BG', 'Biologia i Geologia', ALL, FOURTH),)),
    Chapter(265, 286, 9, COMMON, (('ciencies-socials-geografia-i-historia', 'CSGH', 'Ciències Socials: Geografia i Història', ALL, ()),)),
    Chapter(287, 293, 4, (ALL,), (('cultura-classica', 'CCL', 'Cultura Clàssica', ALL, ALL),)),
    Chapter(294, 301, 5, (FOURTH,), (('digitalitzacio', 'DIG', 'Digitalització', FOURTH, FOURTH),)),
    Chapter(302, 309, 5, (FOURTH,), (('economia-basica', 'EB', 'Economia Bàsica', FOURTH, FOURTH),)),
    Chapter(319, 331, 5, COMMON, (('educacio-fisica', 'EF', 'Educació Física', ALL, ()),)),
    Chapter(332, 342, 6, DISTINCT, (
        ('educacio-plastica-visual-i-audiovisual', 'EPVA', 'Educació Plàstica, Visual i Audiovisual', FIRST, ()),
        ('expressio-artistica', 'EA', 'Expressió Artística', FOURTH, FOURTH),
    )),
    Chapter(343, 349, 5, (FIRST,), (('emprenedoria-1-a-3', 'EMP', 'Emprenedoria (1r a 3r)', FIRST, FIRST),)),
    Chapter(350, 360, 10, (FOURTH,), (('emprenedoria-4', 'EMPQ', 'Emprenedoria (4t)', FOURTH, FOURTH),)),
    Chapter(361, 368, 4, (FOURTH,), (('filosofia', 'FIL', 'Filosofia', FOURTH, FOURTH),)),
    Chapter(369, 383, 6, DISTINCT, (('fisica-i-quimica', 'FQ', 'Física i Química', ALL, FOURTH),)),
    Chapter(384, 391, 5, (FOURTH,), (('formacio-i-orientacio-personal-i-professional', 'FOPP', 'Formació i Orientació Personal i Professional', FOURTH, FOURTH),)),
    Chapter(392, 403, 5, (FOURTH,), (('llati-llengua-i-cultura', 'LLC', 'Llatí: Llengua i Cultura', FOURTH, FOURTH),)),
    Chapter(404, 421, 9, DISTINCT, (('matematiques', 'MAT', 'Matemàtiques', ALL, ()),)),
    Chapter(422, 429, 4, DISTINCT, (('musica', 'MUS', 'Música', ALL, FOURTH),)),
    Chapter(430, 434, 4, (FIRST,), (('robotica-i-programacio', 'RP', 'Robòtica i Programació', FIRST, FIRST),)),
    Chapter(435, 443, 6, (FOURTH,), (('tecnologia', 'TEC', 'Tecnologia', FOURTH, FOURTH),)),
    Chapter(444, 452, 7, (FIRST,), (('tecnologia-i-digitalitzacio', 'TD', 'Tecnologia i Digitalització', FIRST, ()),)),
    Chapter(5, 17, 4, (FOURTH,), (('cultura-cientifica', 'CC', 'Cultura Científica', FOURTH, FOURTH),), MOD),
    Chapter(18, 28, 4, (FOURTH,), (('educacio-en-valors-civics-i-etics', 'EVCE', 'Educació en Valors Cívics i Ètics', FOURTH, ()),), MOD),
)

CE = re.compile(r'^Competència(?: específica)?\s+(\d+)[.:]?$')
CRITERIA = re.compile(r'^(\d+)\.(\d+)\.?\s+(\S.*)$')
BLOCK = re.compile(r'^([A-Z])\.\s+(.+)$')
CRITERIA_HEADING = re.compile(r"^Criteris (?:d[’'])?avaluació[.:]?$")
TRAMOS = {
    'Primer i segon curs', 'Primer i segon', 'Tercer i quart curs', 'Tercer i quart',
    'Primer, segon i tercer curs', 'De primer a tercer curs', 'Cursos de 1r a 3r',
    'Cursos de primer a tercer', 'Quart curs', 'Matèria optativa de quart curs',
    'Matèria optativa de 4t',
}
UNSTYLED_BLOCKS = {'Dispositius digitals, sistemes operatius i de comunicació.'}
FINAL_PERIODS = {
    ('BG', False): {'3.1', '4.2'},
    ('BG', True): {'5.4', '6.1'},
    ('DIG', True): {'1.4'},
    ('FQ', True): {'5.1'},
    ('MAT', False): {'8.2'},
    ('MAT', True): {'8.2'},
}
TABLE_LABELS = {
    '1r i 2n', '3r i 4t', '1r, 2n i 3r', '4t', 'Cursos de 1r a 3r', 'Optativa de 4t',
    'Educació Plàstica, Visual i Audiovisual', 'Expressió Artística (4t)', '(1r a 3r)',
}


@dataclass(frozen=True)
class Line:
    page: int
    y: float
    x: float
    text: str
    bold: bool


def decode_base(doc):
    """Completa mapas parciales del original, sin alterar sus glifos visibles."""
    DECODE_PRIMARY(doc)
    extra = {
        2477: {18: '/', 29: ':', 34: '?', 37: 'B', 42: 'G', 43: 'H', 52: 'Q', 101: 'É', 178: '—', 181: '‘'},
        2492: {17: '.', 36: 'A', 37: 'B', 38: 'C', 39: 'D', 55: 'T', 58: 'W', 90: 'w', 122: 'ò', 181: '‘', 257: '·'},
    }
    for xref, glyphs in extra.items():
        cmap = doc.xref_stream(xref).decode('ascii')
        assert all(not re.search(rf'^<{gid:04X}> ', cmap, re.M) for gid in glyphs)
        entries = '\n'.join(f'<{gid:04X}> <{ord(char):04X}>' for gid, char in glyphs.items())
        doc.update_stream(xref, cmap.replace('endcmap', f'{len(glyphs)} beginbfchar\n{entries}\nendbfchar\nendcmap').encode())


def read_lines(doc, start, end, modified=False):
    result = []
    for number in range(start, end + 1):
        fragments = []
        for b in doc[number - 1].get_text('dict')['blocks']:
            for line in b.get('lines', []):
                x, y = line['bbox'][:2]
                spans = line['spans']
                text = ' '.join(''.join(s['text'] for s in spans).split())
                if 90 < y < (790 if modified else 755) and x >= 100 and text:
                    if x > 440 and re.fullmatch(r'\d+(?:/\d+)?', text):
                        continue
                    bold = all('Bold' in s['font'] for s in spans if s['text'].strip())
                    text = text.translate(str.maketrans({'Ɣ': '●', '': '●', '•': '●'}))
                    fragments.append(Line(number, y, x, text, bold))
        groups = []
        for line in sorted(fragments, key=lambda l: l.y):
            tolerance = 1.7 if modified else 1
            if not groups or line.y - groups[-1][0].y >= tolerance:
                groups.append([])
            groups[-1].append(line)
        for group in groups:
            row = []
            for line in sorted(group, key=lambda l: l.x):
                if row and row[-1].text in ('-', '●'):
                    marker = row.pop()
                    line = Line(number, line.y, marker.x, marker.text + ' ' + line.text, line.bold)
                row.append(line)
            result.extend(row)
    return result


def join(lines):
    out = []
    for line in lines:
        if out and out[-1].endswith('-') and line.text[:1].islower():
            out[-1] += line.text
        else:
            out.append(line.text)
    return ' '.join(out).replace('\u00ad', '')


def paragraphs(lines):
    groups = []
    for line in lines:
        if not groups or (groups[-1] and line.page == groups[-1][-1].page and line.y - groups[-1][-1].y > 14):
            groups.append([])
        elif line.page != groups[-1][-1].page and groups[-1][-1].text.endswith('.') and line.text[0].isupper():
            groups.append([])
        groups[-1].append(line)
    return [join(group) for group in groups]


def provenance(lines, source):
    return {'fuenteRef': source, 'paginas': sorted({line.page for line in lines})}


def read_criteria(lines, chapter, ce):
    tables = len(chapter.groups) == 2 or chapter.start == 18 and chapter.source == MOD
    cols = [[] for _ in chapter.groups]
    description = []
    begun = False
    finished = False
    previous = None
    for line in lines:
        if not begun and line.text in TABLE_LABELS:
            continue
        match = CRITERIA.match(line.text)
        if tables:
            inside = not finished and line.x >= (119 if chapter.source == MOD else 111)
        else:
            inside = not finished and (match or previous is not None and (
                line.page == previous.page and 0 <= line.y - previous.y < 14.5
                or line.page != previous.page and not previous.text.endswith(('.', '…'))
            ))
        if inside:
            cols[int(len(cols) > 1 and line.x >= 265)].append(line)
            begun = True
            previous = line
        else:
            finished = begun
            description.append(line)
    result = []
    for col in cols:
        found = []
        for line in col:
            if CRITERIA.match(line.text):
                found.append([])
            assert found, (chapter.start, ce, line)
            found[-1].append(line)
        assert found, (chapter.start, ce, lines[:3])
        values = []
        for group in found:
            number, index, text = CRITERIA.fullmatch(join(group)).groups()
            values.append((number, index, text, provenance(group, chapter.source)))
        result.append(values)
    return result, description


def read_blocks(lines, chapter):
    blocks = []
    current = None
    section = None
    heading = []
    item = []
    overview = []

    def finish_item():
        if item:
            assert current is not None, (chapter.start, item[0])
            body = re.sub(r'^-\s*', '', join(item), count=1)
            container = section if section is not None else current
            container.setdefault('saberes', []).append((body, provenance(item, chapter.source)))
            item.clear()

    def finish_heading():
        nonlocal current, section
        if not heading:
            return
        name = join(heading)
        if name.startswith('● '):
            assert current is not None, (chapter.start, name)
            siblings = current.setdefault('apartados', [])
            section = {'codigo': str(len(siblings) + 1), 'nombre': {'ca': name[2:]}}
            siblings.append(section)
        else:
            match = BLOCK.match(name)
            current = {'codigo': match[1] if match else string.ascii_uppercase[len(blocks)],
                       'nombre': {'ca': match[2] if match else name}}
            blocks.append(current)
            section = None
        heading.clear()

    def finish_overview():
        if overview:
            current['descripcion'] = {'ca': paragraphs(overview)}
            overview.clear()

    for line in lines:
        if line.text.startswith('-'):
            finish_item()
            finish_heading()
            finish_overview()
            item.append(line)
        elif line.text.startswith('● '):
            finish_item()
            finish_heading()
            finish_overview()
            heading.append(line)
        elif (line.bold or line.text in UNSTYLED_BLOCKS) and not (item and line.x > item[0].x + 4):
            finish_item()
            finish_overview()
            if heading and (heading[-1].page != line.page or line.y - heading[-1].y > 14):
                finish_heading()
            heading.append(line)
        elif heading and heading[0].text.startswith('● '):
            heading.append(line)
        elif not item and (heading or overview):
            finish_heading()
            overview.append(line)
        else:
            assert item, (chapter.start, line, heading)
            item.append(line)
    finish_item()
    finish_heading()
    finish_overview()
    assert blocks and all(bool(b.get('saberes')) != bool(b.get('apartados')) for b in blocks), (chapter.start, blocks)
    return blocks


def parse_chapter(lines, chapter, shared):
    start_knowledge = next(i for i, l in enumerate(lines) if l.text == 'Sabers')
    starts = [i for i, line in enumerate(lines[:start_knowledge]) if CE.fullmatch(line.text) and line.bold]
    assert len(starts) == chapter.competencies, (chapter.start, [lines[i] for i in starts])
    title_lines = 3 if chapter.start == 197 else 2 if chapter.start in (332, 5, 18) else 1
    intro = (shared if 197 <= chapter.start <= 232 else []) + paragraphs(lines[title_lines:starts[0]])
    competencies = []
    criteria = [[] for _ in chapter.groups]
    for ordinal, (start, end) in enumerate(zip(starts, starts[1:] + [start_knowledge]), 1):
        assert int(CE.fullmatch(lines[start].text)[1]) == ordinal
        criterion_start = next(i for i in range(start, end) if CRITERIA_HEADING.fullmatch(lines[i].text))
        statement = lines[start + 1:criterion_start]
        found, description = read_criteria(lines[criterion_start + 1:end], chapter, ordinal)
        for group, values in zip(criteria, found):
            group.extend((ordinal, *value) for value in values)
        competency = {
            'id': f'ce-{ordinal}', 'codigoOficial': str(ordinal), 'enunciado': {'ca': join(statement)},
            'descriptoresOperativosRefs': [], 'procedencia': provenance(statement + description, chapter.source),
        }
        if description:
            competency['descripcion'] = {'ca': paragraphs(description)}
        competencies.append(competency)
    knowledge = lines[start_knowledge + 1:]
    knowledge_notes = []
    if len(chapter.groups) == 2:
        boundaries = [i for i, line in enumerate(knowledge) if line.bold and line.text in TRAMOS]
        assert len(boundaries) == 2, (chapter.start, [knowledge[i] for i in boundaries])
        preface_end = boundaries[0] - (1 if chapter.start == 332 else 0)
        ranges = [(boundaries[0] + 1, boundaries[1] - (1 if chapter.start == 332 else 0)),
                  (boundaries[1] + 1, len(knowledge))]
        if chapter.start == 404:
            quart, end = ranges[1]
            first_block = next(i for i in range(quart, end) if knowledge[i].bold)
            knowledge_notes = ['Quart curs'] + paragraphs(knowledge[quart:first_block])
            ranges[1] = (first_block, end)
    else:
        preface_end = next(i for i, line in enumerate(knowledge) if line.bold or line.text in UNSTYLED_BLOCKS)
        ranges = [(preface_end, len(knowledge))]
    intro += ['Sabers'] + paragraphs(knowledge[:preface_end]) + knowledge_notes
    return intro, competencies, criteria, [read_blocks(knowledge[a:b], chapter) for a, b in ranges]


def source_entry(doc, annex, start, end):
    result = {
        'id': doc['id'], 'tipo': 'decreto' if doc['tipo'] == 'decreto' else 'otro',
        'titulo': doc['titulo'], 'publicacion': 'Diari Oficial de la Generalitat de Catalunya' if 'dogc' in doc else doc['organismo'],
        'urlOficial': doc['urlOficial'], 'urlVerificacion': doc.get('urlFicha', doc['urlOficial']),
        'anexo': annex, 'paginasMateria': {'desde': start, 'hasta': end},
    }
    if 'dogc' in doc:
        result.update(numero=doc['dogc'], cve=doc['codigoDogc'], fechaPublicacion=doc['fechaPublicacion'])
    return result


def identify_knowledge(blocks, code, course, option):
    def identify(container, prefix):
        if 'apartados' in container:
            for part in container['apartados']:
                identify(part, f"{prefix}.{part['codigo']}")
        else:
            contents = []
            for number, (text, pages) in enumerate(container['saberes'], 1):
                if code == 'MAT':
                    text = text.replace('adequades pera resoldre', 'adequades per a resoldre')
                if option and '(*)' in text:
                    common, extra = text.split('(*)', 1)
                    if option == 'a':
                        if not extra.lstrip().startswith('o mitjançant'):
                            continue
                        text = common.rstrip() + '.'
                    else:
                        text = ' '.join((common.rstrip() + ' ' + extra.lstrip()).split())
                ident = f'{prefix}.{number}'
                contents.append({'id': ident, 'codigoOficial': None, 'texto': {'ca': text}, 'procedencia': pages})
            container['saberes'] = contents
    for block in blocks:
        identify(block, f"{code}.{course}.{block['codigo']}")
    return blocks


def extract():
    docs = {d['id']: d for d in json.loads((SOURCES / 'catalogo.json').read_text(encoding='utf-8'))['documentos']}
    pdfs = {}
    for key in (BASE, MOD):
        path = SOURCES / docs[key]['archivo']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == docs[key]['sha256']
        pdfs[key] = fitz.open(path)
    decode_base(pdfs[BASE])
    shared = paragraphs(read_lines(pdfs[BASE], 194, 196)[7:])
    eq = next(line for line in pdfs[MOD][2].get_text().split('“') if line.startswith('5.3 '))
    eq = ' '.join(eq.split('”', 1)[0].split()).removeprefix('5.3 ')
    documents = []
    for chapter in CHAPTERS:
        intro, ces, criteria, blocks = parse_chapter(
            read_lines(pdfs[chapter.source], chapter.start, chapter.end, chapter.source == MOD),
            chapter, shared,
        )
        for slug, code, name, courses, optional in chapter.subjects:
            sources = [source_entry(docs[chapter.source],
                                    '3' if chapter.source == BASE else '1' if code == 'CC' else '2',
                                    chapter.start, chapter.end)]
            notes = [
                'Se conservan los tramos del anexo en el texto. Cuando la fuente publica un desarrollo común a varios cursos, se reproduce por curso sin atribuirles una secuenciación diferente.',
                'Los números de los criterios proceden del anexo y las abreviaturas e identificadores de saber son referencias internas del proyecto.',
                'Las listas de referencias a descriptores y saberes quedan vacías cuando la norma no publica vínculos individuales.',
            ]
            if 197 <= chapter.start <= 232:
                notes.append('Las materias lingüísticas comparten la introducción de las páginas 194–196 del anexo 3.')
            if chapter.start == 197:
                notes.append('Aranés, castellano y catalán comparten el capítulo de las páginas 197–214. Aranés se imparte en Aran.')
            if chapter.start == 332:
                notes.append('Las dos materias de este capítulo comparten las competencias específicas. Cada una conserva sus criterios y saberes propios.')
            if code == 'SLE':
                notes.append('Currículo único de oferta obligatoria para los centros en todos los cursos y optativa para el alumnado.')
            if code in ('BG', 'FQ', 'MUS', 'EPVA', 'TD'):
                notes.append('La norma organiza la distribución de las materias de primero a tercero en el artículo 9. La cobertura de esos cursos identifica el tramo de la fuente.')
            if code in ('CCL', 'EMP', 'RP'):
                notes.append('El centro organiza su oferta anual en alguno de los tres primeros cursos, según el artículo 9.5.')
            if code == 'FQ':
                sources.append(source_entry(docs[MOD], 'Artículo 4.c', 3, 3))
                notes.append('El Decreto 480/2024 sustituye el criterio 5.3 de cuarto. La procedencia del criterio señala el artículo 4.c.')
            if code == 'MAT':
                sources.append(source_entry(docs[MATH_GUIDE], 'Matemàtiques A i Matemàtiques B', 10, 11))
                notes.append(f'Desde 2026/2027 cuarto ofrece Matemáticas A y B. Comparten competencias y criterios. De los tres saberes señalados con asterisco, dos son exclusivos de B y el tercero se amplía con geometría analítica. Instrucciones: {DOIGC}')
                notes.append('MAT.4.C.3.1 conserva su identificador en ambas opciones. Su texto depende del código de variante del desarrollo.')
            if code in ('AIL', 'LCL', 'LCAT', 'LE', 'SLE'):
                intro = [text.replace('reptes de segle XXI', 'reptes del segle XXI') for text in intro]
                ces = deepcopy(ces)
                for competency in ces:
                    if 'descripcion' in competency:
                        competency['descripcion']['ca'] = [
                            text.replace('reptes de segle XXI', 'reptes del segle XXI')
                            for text in competency['descripcion']['ca']
                        ]
            if code in ('AIL', 'LCL', 'LCAT'):
                ces[0]['descripcion']['ca'] = [
                    text.replace('perjudicis lingüístics', 'prejudicis lingüístics')
                    for text in ces[0]['descripcion']['ca']
                ]
            if code == 'EB':
                ces[0]['descripcion']['ca'] = [
                    text.replace('Fruit de de les actuacions', 'Fruit de les actuacions')
                    for text in ces[0]['descripcion']['ca']
                ]
            if code == 'FOPP':
                intro = [text.replace('destreses valors', 'destreses, valors') for text in intro]
            developments = []
            for course in courses:
                index = next(i for i, group in enumerate(chapter.groups) if course in group)
                if code == 'MAT' and course == 4:
                    options = ('a', 'b')
                else:
                    options = (None,)
                for option in options:
                    development = {'curso': course, 'criteriosEvaluacion': [],
                                   'bloquesSaberes': identify_knowledge(deepcopy(blocks[index]), code, course, option)}
                    if option:
                        development['variante'] = {'codigo': option, 'nombre': {'ca': f'Matemàtiques {option.upper()}'},
                                                  'condicionesAplicacion': {'ca': ['Oferta de quart d’ESO a partir del curs 2026/2027. L’alumnat tria una de les dues opcions.']},
                                                  'procedencia': {'fuenteRef': MATH_GUIDE, 'paginas': [10, 11]}}
                    for parent, first, second, body, pages in criteria[index]:
                        number = f'{first}.{second}'
                        if code == 'CCL' and number == '1.2':
                            body = body.replace('la importància la influència', 'la importància i la influència')
                        if number in FINAL_PERIODS.get((code, course == 4), ()):
                            body = body.removesuffix('.') + '.'
                        if code == 'FQ' and course == 4 and (first, second) == ('5', '3'):
                            body, pages = eq, {'fuenteRef': MOD, 'paginas': [3]}
                        suffix = f'-{option}' if option else ''
                        development['criteriosEvaluacion'].append({
                            'id': f'cri-{course}{suffix}-{first}-{second}', 'codigoOficial': number,
                            'competenciaEspecificaRef': f'ce-{parent}', 'texto': {'ca': body},
                            'saberesBasicosRefs': [], 'procedencia': pages,
                        })
                    developments.append(development)
            documents.append({
                '$schema': '../../../../schemas/materia.schema.json', 'schemaVersion': '0.11.0',
                'id': f'es-ct.eso.{slug}', 'territorio': 'es-ct', 'etapa': 'eso',
                'materia': {'codigo': code, 'nombre': {'ca': name}, 'cursos': [
                    {'curso': c, 'caracter': 'optativa' if c in optional else 'obligatoria'} for c in courses]},
                'vigencia': {'entradaEnVigor': '2022-09-30' if chapter.source == BASE else '2025-01-08',
                             'aplicableDesdeCurso': '2022/2023' if chapter.source == BASE and courses != FOURTH else
                             '2023/2024' if chapter.source == BASE else '2024/2025',
                             'hasta': None, 'estado': 'vigente'},
                'fuentes': sources, 'introduccion': {'ca': intro}, 'competenciasEspecificas': ces,
                'desarrollos': developments, 'revision': {
                    'estado': 'revisado', 'fuenteComprobada': True, 'fechaUltimaRevision': '2026-12-13',
                    'metodo': 'Extracción por coordenadas, cotejo con Poppler e inspección visual. Normalizaciones confirmadas por el usuario.',
                    'notas': notes,
                },
            })
    for pdf in pdfs.values():
        pdf.close()
    return documents


def count_knowledge(blocks):
    return sum(len(b.get('saberes', [])) + count_knowledge(b.get('apartados', [])) for b in blocks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for doc in extract():
        print(doc['materia']['codigo'], len(doc['competenciasEspecificas']),
              [(d['curso'], len(d['criteriosEvaluacion']), count_knowledge(d['bloquesSaberes'])) for d in doc['desarrollos']])
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            (DEST / (doc['id'].rsplit('.', 1)[-1] + '.json')).write_text(
                json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
