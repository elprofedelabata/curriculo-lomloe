"""Extrae las materias de Bachillerato de Cataluña y sus cambios de 2027/2028."""

import argparse
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import runpy
import string
import unicodedata

import fitz


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'sources/es-ct/normativa'
DEST = ROOT / 'data/es-ct/bachillerato'
BASE = 'es-ct-bachillerato-decreto-171-2022'
MOD = 'es-ct-bachillerato-decreto-103-2026'
ESTADA = 'es-ct-bachillerato-orientaciones-estada-empresa'
ESO = runpy.run_path(str(ROOT / 'scripts/extract-es-ct-eso.py'))
join = ESO['join']
paragraphs = ESO['paragraphs']
provenance = ESO['provenance']
source_entry = ESO['source_entry']


@dataclass(frozen=True)
class Chapter:
    page: int
    title: str
    code: str
    courses: tuple
    kind: str = 'modalidad'


@dataclass(frozen=True)
class Line:
    page: int
    y: float
    x: float
    text: str
    bold: bool
    right: float


# Orden y cursos de los artículos 9–13 y 15/17. Las materias con dos
# columnas conservan la secuencia publicada en el anexo.
BASE_CHAPTERS = (
    Chapter(39, 'Anàlisi Musical', 'AM', (1, 2)),
    Chapter(48, 'Arts Escèniques', 'AE', (1, 2)),
    Chapter(59, 'Biologia', 'BIO', (1, 2)),
    Chapter(73, 'Ciències Generals', 'CG', (2,)),
    Chapter(81, 'Cor i Tècnica Vocal', 'CTV', (1, 2)),
    Chapter(88, 'Cultura Audiovisual', 'CA', (1,)),
    Chapter(99, 'Dibuix Artístic', 'DA', (1, 2)),
    Chapter(112, 'Dibuix Tècnic', 'DT', (1, 2)),
    Chapter(120, 'Dibuix Tècnic Aplicat a les Arts Plàstiques i el Disseny', 'DTA', (1, 2)),
    Chapter(128, 'Disseny', 'DIS', (2,)),
    Chapter(137, 'Economia', 'ECO', (1,)),
    Chapter(145, 'Economia, Emprenedoria i Activitat Empresarial', 'EEAE', (1,)),
    Chapter(153, 'Educació Física', 'EF', (1,), 'obligatoria'),
    Chapter(161, 'Filosofia', 'FIL', (1,), 'obligatoria'),
    Chapter(170, 'Física', 'FIS', (1, 2)),
    Chapter(181, 'Fonaments Artístics', 'FART', (2,)),
    Chapter(191, 'Funcionament de l’Empresa i Disseny de Models de Negoci', 'FEDMN', (2,)),
    Chapter(199, 'Geografia', 'GEO', (2,)),
    Chapter(210, 'Geologia i Ciències Ambientals', 'GCA', (1, 2)),
    Chapter(223, 'Història', 'HIS', (2,), 'obligatoria'),
    Chapter(238, 'Història de l’Art', 'HA', (2,)),
    Chapter(250, 'Història de la Filosofia', 'HF', (2,), 'obligatoria'),
    Chapter(260, 'Història de la Música i de la Dansa', 'HMD', (2,)),
    Chapter(267, 'Història del Món Contemporani', 'HMC', (1,)),
    Chapter(281, 'Literatura Castellana', 'LIC', (2,)),
    Chapter(289, 'Literatura Catalana', 'LITCAT', (2,)),
    Chapter(297, 'Literatura Dramàtica', 'LD', (2,)),
    Chapter(306, 'Literatura Universal', 'LU', (1,)),
    Chapter(314, 'Llengua Castellana i Literatura', 'LCL', (1, 2), 'obligatoria'),
    Chapter(336, 'Llengua Estrangera', 'LE', (1, 2), 'obligatoria'),
    Chapter(359, 'Llengua i Cultura Gregues', 'GREC', (1, 2)),
    Chapter(376, 'Llengua i Cultura Llatines', 'LLATI', (1, 2)),
    Chapter(393, 'Llenguatge i Pràctica Musical', 'LPM', (1,)),
    Chapter(400, 'Matemàtiques', 'MAT', (1, 2)),
    Chapter(420, 'Matemàtiques Aplicades a les Ciències Socials', 'MACS', (1, 2)),
    Chapter(438, 'Matemàtiques Generals', 'MG', (1,)),
    Chapter(451, 'Moviments Culturals i Artístics', 'MCA', (2,)),
    Chapter(461, 'Projectes Artístics', 'PA', (1,)),
    Chapter(470, 'Química', 'QUI', (1, 2)),
    Chapter(485, 'Tècniques d’Expressió Graficoplàstica', 'TEG', (2,)),
    Chapter(495, 'Tecnologia i Enginyeria', 'TI', (1, 2)),
    Chapter(508, 'Volum', 'VOL', (1,)),
    Chapter(516, 'Biomedicina', 'BMED', (1,), 'optativa'),
    Chapter(518, 'Creació Fotogràfica i Cinema', 'CFC', (1,), 'optativa'),
    Chapter(520, 'Formació i Orientació Personal i Professional', 'FOPP', (1,), 'optativa'),
    Chapter(523, 'Funcionament de l’Empresa', 'FE', (1,), 'optativa'),
    Chapter(525, 'Llenguatges Artístics Contemporanis', 'LAC', (1,), 'optativa'),
    Chapter(526, 'Món Clàssic', 'MC', (1,), 'optativa'),
    Chapter(528, 'Programació', 'PROG', (1,), 'optativa'),
    Chapter(530, 'Projecte de Comissariat d’Exposicions', 'PCE', (1,), 'optativa'),
    Chapter(531, 'Psicologia', 'PSI', (1,), 'optativa'),
    Chapter(533, 'Segona Llengua Estrangera', 'SLE', (1, 2), 'optativa'),
)
MOD_CHAPTERS = (
    Chapter(10, 'Biologia', 'BIO', (2,)),
    Chapter(20, 'Biologia, Geologia i Ciències Ambientals', 'BGCA', (1,)),
    Chapter(29, 'Empresa i Disseny de Models de Negoci', 'EDMN', (2,)),
    Chapter(36, 'Física', 'FIS', (2,)),
    Chapter(44, 'Física i Química', 'FQ', (1,)),
    Chapter(53, 'Geologia i Ciències Ambientals', 'GCA', (2,)),
    Chapter(62, 'Grec', 'GREC', (1, 2)),
    Chapter(79, 'Llatí', 'LLATI', (1, 2)),
    Chapter(95, 'Química', 'QUI', (2,)),
    Chapter(107, 'Ampliació de Biologia', 'ABIO', (1,), 'optativa'),
    Chapter(115, 'Ampliació de Física', 'AFIS', (1,), 'optativa'),
    Chapter(122, 'Ampliació de Geologia i Ciències Ambientals', 'AGCA', (1,), 'optativa'),
    Chapter(131, 'Ampliació de Química', 'AQUI', (1,), 'optativa'),
)
REVISED_SECOND = {'BIO', 'FEDMN', 'FIS', 'GCA', 'GREC', 'LLATI', 'QUI'}
SECOND = {
    'BIO': ('biologia', 'Biologia II'), 'FIS': ('fisica', 'Física II'),
    'GCA': ('geologia-i-ciencies-ambientals', 'Geologia i Ciències Ambientals II'),
    'QUI': ('quimica', 'Química II'), 'FEDMN': ('empresa-i-disseny-de-models-de-negoci', None),
    'GREC': ('grec-ii', 'Llengua i Cultura Gregues II'), 'LLATI': ('llati-ii', 'Llengua i Cultura Llatines II'),
}
CE = re.compile(r'^Competència (?:específica )?(\d+)[.:]?$')
CRITERION = re.compile(r'^(\d+)\.(\d+)\.?\s+(\S.*)$')
CRITERIA_HEADING = re.compile(r"^Criteris (?:d[’'])?avaluació[.:]?$")
MARKER = re.compile(r'^[-–—•●\uf0b7]\s*')
LEVEL = {'1r curs', '2n curs', 'Primer curs', 'Segon curs'}
MATH_HEADINGS = {'Anàlisi', 'Geometria', 'Probabilitat i estadística', 'Sabers socioemocionals'}
UNREADABLE = re.compile(r'[\x00-\x1f\ufffd]{2,}')


def decode_base(pdf):
    """Repone el mapa de glifos del criterio 1.1 en la p. 454 del PDF oficial."""
    # Correspondencia cotejada con los glifos de la página y el PDF de XTEC.
    glyphs = {
        1: ' ', 2: 'E', 3: 'a', 4: 'b', 5: 'c', 6: 'd', 7: 'e', 8: 'f', 9: 'g',
        10: 'h', 11: 'i', 14: 'í', 15: 'j', 16: 'l', 17: 'm', 18: 'n', 19: 'o',
        21: 'ò', 22: 'p', 23: 'q', 24: 'r', 25: 's', 26: 't', 27: 'u', 28: 'x',
        29: ',', 30: '.', 31: '-', 33: '1',
    }
    xref = 2782
    cmap = pdf.xref_stream(xref).decode('ascii')
    for glyph, char in glyphs.items():
        invalid = f'<{glyph:04X}> <FFFD>'
        assert invalid in cmap, (xref, glyph)
        cmap = cmap.replace(invalid, f'<{glyph:04X}> <{ord(char):04X}>')
    pdf.update_stream(xref, cmap.encode('ascii'))


def clean(text):
    text = ' '.join(text.replace('\u0001', ' ').split()).replace('\u00ad', '')
    return re.sub(r'^(\d+\.\d+)(?=[A-ZÀ-Ú])', r'\1 ', text)


def read_lines(pdf, first, last, guidance=False):
    lines = []
    for number in range(first, last + 1):
        page = pdf[number - 1]
        found = []
        flags = fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES
        for block in page.get_text('dict', flags=flags)['blocks']:
            for line in block.get('lines', []):
                x, y = line['bbox'][:2]
                if x < (75 if guidance else 97) or not (70 if guidance else 112) < y < (770 if guidance else 738):
                    continue
                # El anexo usa Calibri también para blancos y marcas fuera del texto curricular.
                for span in line['spans']:
                    if span['bbox'][2] - span['bbox'][0] > 15 and UNREADABLE.search(span['text']):
                        raise ValueError(f'Texto sin descodificar en la página {number}, y={y:.2f}')
                spans = [s for s in line['spans'] if 'Arial' in s['font'] or 'Symbol' in s['font']
                         or (number == 454 and 150 < y < 180 and s['font'] == 'Calibri')]
                if not spans:
                    continue
                text = clean(''.join(s['text'].replace('•', '●') if 'Symbol' in s['font'] and not guidance
                                     else s['text'] for s in spans)).replace('\uf0b7', '●')
                if text and not text.isdecimal():
                    found.append(Line(number, y, x, text, 'Bold' in spans[0]['font'], line['bbox'][2]))
        rows = []
        for line in sorted(found, key=lambda l: l.y):
            if not rows or line.y - rows[-1][0].y > 1:
                rows.append([])
            rows[-1].append(line)
        for row in rows:
            ordered = []
            for line in sorted(row, key=lambda l: l.x):
                if ordered and MARKER.fullmatch(ordered[-1].text):
                    mark = ordered.pop()
                    line = Line(number, line.y, mark.x, mark.text + ' ' + line.text, line.bold, line.right)
                ordered.append(line)
            lines.extend(ordered)
    return lines


def chapters(lines, specs):
    begins = [next(i for i, l in enumerate(lines) if l.page == spec.page and l.bold and l.text == spec.title)
              for spec in specs]
    assert begins == sorted(set(begins))
    for spec, a, b in zip(specs, begins, begins[1:] + [len(lines)]):
        body = lines[a + 1:b]
        headers = {'Llengua Catalana i Literatura', 'B. Matèries optatives anuals de primer de batxillerat'}
        yield spec, [line for line in body if line.text not in headers]


def criteria_section(lines, groups):
    headers = {'1r curs', '2n curs', 'Criteris d’avaluació'}
    lines = [line for line in lines if line.text not in headers]
    first = next(i for i, line in enumerate(lines) if CRITERION.match(line.text))
    table = groups == 2 or lines[first].x >= 106.5
    groups_lines = [[] for _ in range(groups)]
    previous = None
    end = first
    right_column = min((l.x for l in lines if l.x >= 265), default=293)
    for i, line in enumerate(lines[first:], first):
        if groups == 2 and line.x < 265 and line.right >= right_column:
            break
        if groups == 1 and table and line.x < 106.5:
            break
        if not table and previous and not CRITERION.match(line.text):
            if (previous.page == line.page and line.y - previous.y > 14.5
                    or previous.page != line.page and line.text[0].isupper() and previous.text[-1] in '.!?'):
                break
        column = int(groups == 2 and line.x >= 265)
        groups_lines[column].append(line)
        previous = line
        end = i + 1
    assert not lines[:first], lines[:first]
    result = []
    for column in groups_lines:
        rows = []
        for line in column:
            if CRITERION.match(line.text):
                rows.append([])
            assert rows, (lines[first], line)
            rows[-1].append(line)
        assert rows, lines[first]
        collected = []
        for row in rows:
            match = CRITERION.fullmatch(join(row))
            assert match, row[0]
            collected.append((f'{match[1]}.{match[2]}', match[3], row))
        result.append(collected)
    return result, lines[end:]


def blocks_section(lines, chapter):
    blocks = []
    heading, item, overview = [], [], []
    current = None
    branch = None
    section = None

    def finish_item():
        if item:
            assert current is not None, item[0]
            current['items'].append((MARKER.sub('', join(item), count=1), item[:]))
            item.clear()

    def finish_heading():
        nonlocal current, branch, section
        if heading:
            name = join(heading)
            node = {'title': name.removeprefix('● '), 'items': [], 'overview': [], 'children': []}
            if name.startswith('● '):
                parent = section or branch
                assert parent, (chapter, name)
                parent['children'].append(node)
            elif chapter.code in ('MAT', 'MACS', 'MG') and name.startswith('Sentit ') and branch:
                branch['children'].append(node)
                section = node
            else:
                branch = node
                section = None
                blocks.append(branch)
            current = node
            heading.clear()

    def finish_overview():
        if overview:
            current['overview'].extend(paragraphs(overview))
            overview.clear()

    for line in lines:
        if chapter.code == 'CA' and line.text == 'Apreciació estètica i anàlisi formal':
            finish_heading()
            heading.append(Line(line.page, line.y, line.x, '● ' + line.text, line.bold, line.right))
        elif line.text.startswith('● '):
            finish_item()
            finish_heading()
            finish_overview()
            heading.append(line)
        elif MARKER.match(line.text) or (
                chapter.code == 'CA' and line.text == 'Creació de la banda sonora d’una producció.'):
            finish_item()
            finish_heading()
            finish_overview()
            item.append(line)
        elif line.bold:
            if item or overview or heading and (
                    heading[-1].page != line.page or line.y - heading[-1].y > 14
                    or heading[0].text in MATH_HEADINGS):
                finish_item()
                finish_overview()
                finish_heading()
            heading.append(line)
        elif heading and heading[0].text.startswith('● '):
            heading.append(line)
        elif item:
            item.append(line)
        else:
            finish_heading()
            assert blocks, line
            overview.append(line)
    finish_item()
    finish_heading()
    finish_overview()
    return blocks


def parse(chapter, body, source):
    positions = [i for i, line in enumerate(body) if line.bold and CE.fullmatch(line.text)]
    assert positions, chapter
    preface = body[:positions[0]]
    intro = paragraphs([line for line in preface if line.text != 'Competències específiques'])
    saber = next((i for i, line in enumerate(body) if line.bold and line.text == 'Sabers'), len(body))
    count = 2 if len(chapter.courses) == 2 and chapter.code != 'SLE' else 1
    competencies = []
    grouped = [[] for _ in range(count)]
    for index, end in zip(positions, positions[1:] + [saber]):
        assert index < end, (chapter, body[index])
        number = CE.fullmatch(body[index].text)[1]
        assert int(number) == len(competencies) + 1, (chapter, number)
        header = next((i for i in range(index + 1, end) if CRITERIA_HEADING.match(body[i].text)), end)
        statement = body[index + 1:header]
        description = []
        if header < end:
            rows, description = criteria_section(body[header + 1:end], count)
            for group, items in zip(grouped, rows):
                group.extend((number, code, text, refs) for code, text, refs in items)
        competency = {'id': f'ce-{number}', 'codigoOficial': number, 'enunciado': {'ca': join(statement)},
                      'descriptoresOperativosRefs': [], 'procedencia': provenance(statement + description, source)}
        if description:
            competency['descripcion'] = {'ca': paragraphs(description)}
        competencies.append(competency)
    if saber == len(body):
        assert chapter.kind == 'optativa' and all(not values for values in grouped), chapter
        return intro, competencies, grouped, [[]], []
    lines = body[saber + 1:]
    first = next(i for i, line in enumerate(lines) if line.bold or MARKER.match(line.text))
    preface = lines[:first]
    if count == 2:
        parts = [i for i, line in enumerate(lines) if line.bold and line.text in LEVEL]
        assert len(parts) == 2 and parts[0] == first, (chapter, [(lines[i].page, lines[i].text) for i in parts])
        return intro, competencies, grouped, [blocks_section(lines[a + 1:b], chapter)
                                               for a, b in zip(parts, parts[1:] + [len(lines)])], preface
    return intro, competencies, grouped, [blocks_section(lines[first:], chapter)], preface


def slug(name):
    name = ''.join(c for c in unicodedata.normalize('NFKD', name.lower()) if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', '-', name.replace('’', '').replace("'", '')).strip('-')


def normalized(text):
    replacements = (
        ('gènerescom ara', 'gèneres com ara'),
        ('objectius el desenvolupament sostenible', 'objectius del desenvolupament sostenible'),
        ('les seves característiques estratègies comercials, fonts de finançament, productivitat, etc.',
         'les seves característiques (estratègies comercials, fonts de finançament, productivitat, etc.).'),
    )
    for before, after in replacements:
        text = text.replace(before, after)
    if text.endswith('etc.)..'):
        text = text[:-1]
    return unicodedata.normalize('NFC', text.replace('ó\u0301', 'ó').replace('ç\u0327', 'ç'))


def identify_block(block, code, course, source, index, parent=None):
    prefix = f'{parent}.{index}' if parent else f'{code}.{course}.{string.ascii_uppercase[index - 1]}'
    obj = {'codigo': prefix.split('.', 3)[-1] if parent else prefix[-1],
           'nombre': {'ca': normalized(block['title'])}}
    if block['overview']:
        obj['descripcion'] = {'ca': [normalized(p) for p in block['overview']]}
    if block['children']:
        assert not block['items'], block['title']
        obj['apartados'] = [identify_block(child, code, course, source, i, prefix)
                             for i, child in enumerate(block['children'], 1)]
    else:
        assert block['items'], block['title']
        obj['saberes'] = [
            {'id': f'{prefix}.{i}', 'codigoOficial': None, 'texto': {'ca': normalized(text)},
             'procedencia': provenance(lines, source)}
            for i, (text, lines) in enumerate(block['items'], 1)
        ]
    return obj


def amended_preface(pdf):
    page = pdf[7]
    body = page.get_text().split('“Sabers', 1)[1].split('Article 11', 1)[0].strip().rstrip('”')
    return [' '.join(p.split()).replace('”', '') for p in body.split('\n”') if p.strip()]


def make_documents(chapter, body, parsed, sources, key, update):
    title = chapter.title
    parent_code = chapter.code
    code = parent_code
    courses = chapter.courses
    filename = slug(title)
    if key == BASE and parent_code in REVISED_SECOND:
        courses = (2,)
        filename, old_name = SECOND[code]
        title = old_name or title
        code = f'{code}II' if parent_code in ('BIO', 'FIS', 'GCA', 'QUI', 'GREC', 'LLATI') else code
    elif key == MOD and parent_code in {'GREC', 'LLATI'}:
        return [
            make_document(chapter, body, parsed, sources, key, update, (course,),
                          f'{title} {"I" if course == 1 else "II"}', f'{code}{"I" if course == 1 else "II"}',
                          f'{filename}-{"i" if course == 1 else "ii"}')
            for course in courses
        ]
    return [make_document(chapter, body, parsed, sources, key, update, courses, title, code, filename)]


def make_document(chapter, body, parsed, sources, key, update, courses, title, code, filename):
    intro, competencies, criteria, blocks, preface = parsed
    future = key == MOD and courses == (2,)
    historic_second = key == BASE and chapter.code in REVISED_SECOND
    annex = '2' if key == BASE else '1' if key == MOD else 'Orientaciones curriculares'
    sources_list = [source_entry(sources[key], annex, chapter.page, body[-1].page)]
    if key == BASE and any(blocks):
        sources_list.append(source_entry(sources[MOD], 'Artículo 10.2 y disposición final primera', 8, 8))
    if key == ESTADA:
        sources_list.append(source_entry(sources[MOD], 'Artículos 4 y 7', 4, 7))
    developments = []
    for course in courses:
        group = chapter.courses.index(course) if len(criteria) > 1 else 0
        criterion_list = []
        for parent, number, text, rows in criteria[group]:
            if code == 'DT' and course == 1 and number == '2.2' and text.startswith('Solucionar gràficament'):
                number = '2.1'
            criterion_list.append({'id': f'cri-{course}-{number.replace(".", "-")}', 'codigoOficial': number,
                                   'competenciaEspecificaRef': f'ce-{parent}', 'texto': {'ca': normalized(text)},
                                   'saberesBasicosRefs': [], 'procedencia': provenance(rows, key)})
        assert len({c['id'] for c in criterion_list}) == len(criterion_list), (title, course)
        entry = {'curso': course, 'criteriosEvaluacion': criterion_list,
                 'bloquesSaberes': [identify_block(b, code, course, key, i)
                                   for i, b in enumerate(blocks[group], 1)]}
        if key == BASE and course == 1 and entry['bloquesSaberes']:
            entry['introduccionSaberes'] = {'parrafos': {'ca': update}, 'procedencia': {'fuenteRef': MOD, 'paginas': [8]}}
        elif preface:
            entry['introduccionSaberes'] = {'parrafos': {'ca': [normalized(p) for p in paragraphs(preface)]},
                                           'procedencia': provenance(preface, key)}
        elif not entry['bloquesSaberes']:
            assert not criterion_list and not entry['bloquesSaberes'], chapter
            entry['concrecionDocente'] = {'ca': 'El professorat concreta els criteris d’avaluació i selecciona els sabers a partir de les orientacions de la matèria.'}
        developments.append(entry)
    notes = [
        'Los números de criterios proceden de la fuente salvo las normalizaciones documentadas. Las abreviaturas de materias y los identificadores de saber son referencias internas.',
        'Las listas de referencias a descriptores y saberes quedan vacías cuando la fuente carece de vínculos individuales.',
    ]
    if key == BASE and preface and 2 in courses and not historic_second:
        notes.append('En segundo se conserva la introducción de los saberes aplicable en 2026/2027. Desde 2027/2028 se aplica la del artículo 10.2 del Decreto 103/2026.')
    if chapter.code in ('LCL', 'LCAT'):
        notes.append('Castellano y catalán comparten el capítulo del anexo 2.')
    if chapter.code == 'SLE':
        notes.append('Se reproduce el currículo publicado como único para la oferta de I y II. El artículo 17 modificado configura II como optativa anual.')
    if chapter.code == 'BMED':
        notes.append('Desde 2026/2027, el artículo 15.2 enumera Biomedicina entre las optativas de ciencias y tecnología, general, y humanidades y ciencias sociales. La oferta efectiva se rige por el artículo 15.')
        sources_list.append(source_entry(sources[MOD], 'Artículo 5', 4, 5))
    if key == ESTADA:
        notes.append('Desarrollo del documento orientativo de XTEC para ambos cursos. Los asteriscos indican saberes prioritarios cuando hay menos horas de teoría.')
    if historic_second:
        notes.append('Versión de segundo aplicable hasta el curso 2026/2027. El Decreto 103/2026 publica la versión de sustitución para 2027/2028.')
    if future:
        notes.append('Versión aprobada para segundo con aplicación a partir de 2027/2028 según la disposición final primera del Decreto 103/2026.')
    vigencia = {'entradaEnVigor': '2022-09-23' if key == BASE else '2026-07-29', 'hasta': None,
                'estado': 'programada' if future else 'vigente',
                'aplicableDesdeCurso': '2027/2028' if future else '2026/2027' if key != BASE else
                '2022/2023' if 1 in courses else '2023/2024'}
    if historic_second:
        vigencia['aplicableHastaCurso'] = '2026/2027'
    normalized_competencies = deepcopy(competencies)
    for c in normalized_competencies:
        c['enunciado']['ca'] = normalized(c['enunciado']['ca'])
        if 'descripcion' in c:
            c['descripcion']['ca'] = [normalized(p) for p in c['descripcion']['ca']]
    doc = {'$schema': '../../../../schemas/materia.schema.json', 'schemaVersion': '0.12.0',
           'id': f'es-ct.bachillerato.{filename}', 'territorio': 'es-ct', 'etapa': 'bachillerato',
           'materia': {'codigo': code, 'nombre': {'ca': title},
                       'cursos': [{'curso': c, 'caracter': chapter.kind} for c in courses]},
           'vigencia': vigencia, 'fuentes': sources_list, 'introduccion': {'ca': [normalized(p) for p in intro]},
           'competenciasEspecificas': normalized_competencies, 'desarrollos': developments,
           'revision': {'estado': 'revisado', 'fuenteComprobada': True, 'fechaUltimaRevision': '2026-12-13',
                        'metodo': 'Extracción por coordenadas, cotejo con Poppler e inspección visual.',
                        'notas': notes}}
    if future:
        doc['$schema'] = '../../../../../schemas/materia.schema.json'
        doc['id'] += '.2027-2028'
    return doc


def extract():
    catalog = json.loads((SOURCES / 'catalogo.json').read_text(encoding='UTF-8'))
    sources = {d['id']: d for d in catalog['documentos']}
    files = {key: SOURCES / sources[key]['archivo'] for key in (BASE, MOD, ESTADA)}
    for key, file in files.items():
        assert hashlib.sha256(file.read_bytes()).hexdigest() == sources[key]['sha256']
    with fitz.open(files[MOD]) as pdf:
        update = amended_preface(pdf)
    assert len(update) == 2, update
    docs = []
    for key, specs, first, last in ((BASE, BASE_CHAPTERS, 39, 547), (MOD, MOD_CHAPTERS, 10, 138)):
        with fitz.open(files[key]) as pdf:
            if key == BASE:
                decode_base(pdf)
            lines = read_lines(pdf, first, last)
            for chapter, body in chapters(lines, specs):
                parsed = parse(chapter, body, key)
                docs.extend(make_documents(chapter, body, parsed, sources, key, update))
                if chapter.code == 'LCL':
                    catalan = Chapter(chapter.page, 'Llengua Catalana i Literatura', 'LCAT', (1, 2), 'obligatoria')
                    docs.extend(make_documents(catalan, body, parsed, sources, key, update))
    estada = Chapter(1, 'Estada a l’Empresa', 'EE', (1, 2), 'optativa')
    with fitz.open(files[ESTADA]) as pdf:
        lines = read_lines(pdf, 1, 5, guidance=True)[1:]
    parsed = parse(Chapter(1, estada.title, estada.code, (1,), estada.kind), lines, ESTADA)
    docs.extend(make_documents(estada, lines, parsed, sources, ESTADA, update))
    return docs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    docs = extract()
    assert len({d['id'] for d in docs}) == len(docs)
    for doc in docs:
        future = doc['vigencia']['estado'] == 'programada'
        directory = DEST / ('versiones/2027-2028' if future else 'materias')
        filename = doc['id'].removesuffix('.2027-2028').rsplit('.', 1)[-1] + '.json'
        if args.write:
            directory.mkdir(parents=True, exist_ok=True)
            (directory / filename).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='UTF-8')
    print(len(docs), 'JSON,', sum(d['vigencia']['estado'] == 'programada' for d in docs), 'con aplicación en 2027/2028.')


if __name__ == '__main__':
    main()
