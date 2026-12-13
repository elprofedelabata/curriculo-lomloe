"""Extrae las áreas de Primaria del anexo 2 del Decreto 175/2022."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import string

import fitz


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'sources/es-ct/normativa'
DEST = ROOT / 'data/es-ct/primaria/materias'
SOURCE_ID = 'es-ct-educacion-basica-decreto-175-2022'
CHAPTERS = (
    (48, 67, 10, (
        ('aranes-i-literatura', 'AIL', 'Aranès i Literatura a l’Aran'),
        ('llengua-castellana-i-literatura', 'LCL', 'Llengua Castellana i Literatura'),
        ('llengua-catalana-i-literatura', 'LCAT', 'Llengua Catalana i Literatura'),
    )),
    (68, 89, 10, (('llengua-estrangera', 'LE', 'Llengua Estrangera'),)),
    (90, 101, 10, (('segona-llengua-estrangera', 'SLE', 'Segona Llengua Estrangera'),)),
    (102, 124, 10, (('coneixement-del-medi-natural-social-i-cultural', 'CMNSC', 'Coneixement del Medi Natural, Social i Cultural'),)),
    (125, 141, 4, (('educacio-artistica', 'EA', 'Educació Artística'),)),
    (142, 150, 4, (('educacio-en-valors-civics-i-etics', 'EVCE', 'Educació en Valors Cívics i Ètics'),)),
    (151, 172, 5, (('educacio-fisica', 'EF', 'Educació Física'),)),
    (173, 193, 8, (('matematiques', 'MAT', 'Matemàtiques'),)),
)
CE = re.compile(r'^Competència(?: específica)? (\d+)$')
CRITERION = re.compile(r'^(\d+\.\d+)(?:\.)?\s*(?=\D)(.+)$')
CYCLE = {
    'Primer cicle': 1, 'Primer i segon': 1, 'Primer i segon curs': 1,
    'Segon cicle': 2, 'Tercer i quart': 2, 'Tercer i quart curs': 2,
    'Tercer cicle': 3, 'Cinquè i sisè': 3, 'Cinquè i sisè curs': 3, 'Cinquè o sisè': 3,
}
COLUMN_LABEL = re.compile(r'^(?:1r\s*(?:i|-)\s*2n|3r\s*(?:i|-)\s*4t|5è\s*(?:i|o|-)\s*6è)$')
SHARED_LANGUAGES = ('AIL', 'LCL', 'LCAT')
EDITORIAL = (
    (SHARED_LANGUAGES, 'perjudicis lingüístics', 'prejudicis lingüístics'),
    (SHARED_LANGUAGES, 'amb ajuda inferències directes', 'amb ajuda d’inferències directes'),
    ((*SHARED_LANGUAGES, 'LE', 'SLE'), 'reptes de segle XXI', 'reptes del segle XXI'),
    (SHARED_LANGUAGES, 'destreses valors i actituds', 'destreses, valors i actituds'),
    ((*SHARED_LANGUAGES, 'LE'), 'Exploració interpretació', 'Exploració i interpretació'),
    (('LE',), 'de totes les persones les pròpies', 'de totes les persones, les pròpies'),
    (('CMNSC',), 'realització projectes', 'realització de projectes'),
    (('EVCE',), 'les organitzacions no governamentals i les organitzacions no governamentals',
     'les organitzacions no governamentals'),
)


@dataclass(frozen=True)
class Line:
    page: int
    y: float
    x: float
    text: str
    bold: bool


def decode_font(doc):
    """Completa ToUnicode a partir de los ID de glifo de las fuentes del anexo."""
    bold = {
        16: '-', 17: '.', 19: '0', **dict(enumerate('23456789', 21)),
        30: ';', 41: 'F', 49: 'N', 50: 'O', 53: 'R', 56: 'U', 57: 'V',
        77: 'j', 89: 'v', 93: 'z', 111: 'ç', 112: 'é', 119: 'ï',
        122: 'ò', 126: 'ú', 172: 'À', 202: 'È', 257: '·',
    }
    for xref, glyphs in ((2477, bold), (2470, {404: '●'})):
        cmap = doc.xref_stream(xref).decode('ascii')
        assert all(not re.search(rf'^<{gid:04X}> ', cmap, re.M) for gid in glyphs)
        entries = '\n'.join(f'<{gid:04X}> <{ord(char):04X}>' for gid, char in glyphs.items())
        cmap = cmap.replace('endcmap', f'{len(glyphs)} beginbfchar\n{entries}\nendbfchar\nendcmap')
        doc.update_stream(xref, cmap.encode('ascii'))


def read_lines(doc, start, end):
    result = []
    for page in range(start, end + 1):
        rows = []
        for block in doc[page - 1].get_text('dict')['blocks']:
            for line in block.get('lines', []):
                x, y = line['bbox'][:2]
                spans = line['spans']
                text = ' '.join(''.join(s['text'] for s in spans).split())
                if 102 < y < 736 and x >= 100 and text:
                    rows.append(Line(page, y, x, text.replace('Ɣ', '●'),
                                     all('Bold' in s['font'] for s in spans if s['text'].strip())))
        aligned = []
        for line in sorted(rows, key=lambda l: l.y):
            if not aligned or line.y - aligned[-1][0].y >= 1:
                aligned.append([])
            aligned[-1].append(line)
        ordered = [line for group in aligned for line in sorted(group, key=lambda l: l.x)]
        for row in ordered:
            if result and result[-1].page == page and abs(result[-1].y - row.y) < 1 and result[-1].text in ('-', '●'):
                bullet = result.pop()
                row = Line(page, row.y, bullet.x, bullet.text + ' ' + row.text, row.bold)
            result.append(row)
    return result


def join(lines):
    parts = []
    for line in lines:
        if parts and parts[-1].endswith('-') and line.text[:1].islower():
            parts[-1] += line.text
        else:
            parts.append(line.text)
    return ' '.join(parts).replace('\u00ad', '')


def paragraphs(lines):
    out = []
    for line in lines:
        if not out:
            out.append([])
        elif out[-1]:
            last = out[-1][-1]
            gap = line.y - last.y > 14
            new = gap if line.page == last.page else last.text.endswith(('.', '…')) and line.text[:1].isupper()
            if new:
                out.append([])
        out[-1].append(line)
    return [join(group) for group in out]


def provenance(lines):
    return {'fuenteRef': SOURCE_ID, 'paginas': sorted({line.page for line in lines})}


def criteria_and_description(lines, cycles, ce, flat):
    column_lines = {cycle: [] for cycle in cycles}
    description = []
    current_table = True
    previous = None
    for line in lines:
        if COLUMN_LABEL.fullmatch(line.text):
            continue
        match = CRITERION.match(line.text)
        if flat:
            in_table = current_table and (match or previous is not None and (
                line.page == previous.page and line.y - previous.y < 14
                or line.page != previous.page and not previous.text.endswith(('.', '…'))
            ))
        else:
            in_table = current_table and line.x >= 106
        if in_table:
            column = 0 if len(cycles) == 1 else (0 if line.x < 170 else 1 if line.x < 300 else 2)
            column_lines[cycles[column]].append(line)
            previous = line
        else:
            current_table = False
            description.append(line)
    found = {}
    for cycle, rows in column_lines.items():
        groups = []
        for line in rows:
            if CRITERION.match(line.text):
                groups.append([])
            assert groups, (ce, cycle, line)
            groups[-1].append(line)
        assert groups, (ce, cycle, lines[:3])
        values = []
        for group in groups:
            match = CRITERION.match(join(group))
            code, content = match.groups()
            parent, ordinal = code.split('.')
            assert int(parent) == ce, (ce, cycle, code, group[0].page, content)
            ident = f'cri-{cycle}-{parent}-{ordinal}'
            assert all(value['id'] != ident for value in values), (cycle, code, group[0].page, content)
            values.append({'id': ident, 'codigoOficial': code, 'competenciaEspecificaRef': f'ce-{ce}',
                           'texto': {'ca': content}, 'saberesBasicosRefs': [], 'procedencia': provenance(group)})
        found[cycle] = values
    assert description, (ce, cycles)
    return found, description


def parse_blocks(lines, code, cycle):
    blocks = []
    block = None
    section = None
    item = []

    def finish_item():
        if not item:
            return
        assert block and item[0].text.startswith('- '), (code, cycle, item[:1])
        container = section if section is not None else block
        items = container.setdefault('saberes', [])
        suffix = f"{section['codigo']}." if section is not None else ''
        ident = f"{code}.{cycle}.{block['codigo']}.{suffix}{len(items) + 1}"
        items.append({'id': ident, 'codigoOficial': None, 'texto': {'ca': join(item)[2:]},
                      'procedencia': provenance(item)})
        item.clear()

    for line in lines:
        if line.text.startswith('- '):
            finish_item()
            item.append(line)
        elif line.text.startswith('● '):
            finish_item()
            assert block, (code, cycle, line)
            sections = block.setdefault('apartados', [])
            section = {'codigo': str(len(sections) + 1), 'nombre': {'ca': line.text[2:]}}
            sections.append(section)
        elif line.bold and line.x <= 107:
            finish_item()
            block = {'codigo': string.ascii_uppercase[len(blocks)], 'nombre': {'ca': line.text}}
            blocks.append(block)
            section = None
        else:
            assert item, (code, cycle, line)
            item.append(line)
    finish_item()
    return blocks


def parse_chapter(lines, code, expected, general_intro):
    specific = next(i for i, line in enumerate(lines) if line.text == 'Competències específiques')
    first_intro = paragraphs(lines[1:specific]) if lines[0].page >= 102 else general_intro
    knowledge = next(i for i, line in enumerate(lines) if line.text == 'Sabers')
    starts = [i for i, line in enumerate(lines[:knowledge]) if CE.fullmatch(line.text)]
    assert len(starts) == expected, (code, len(starts), [lines[i] for i in starts])
    introduction = first_intro + paragraphs(lines[specific:starts[0]])
    cycles = (3,) if code in ('SLE', 'EVCE') else (1, 2, 3)
    developed = {cycle: {'ciclo': cycle, 'criteriosEvaluacion': [], 'bloquesSaberes': []} for cycle in cycles}
    competencies = []
    for ce, (start, end) in enumerate(zip(starts, starts[1:] + [knowledge]), 1):
        assert int(CE.fullmatch(lines[start].text)[1]) == ce
        criteria_start = next(i for i in range(start, end) if lines[i].text == 'Criteris d’avaluació')
        statement = lines[start + 1:criteria_start]
        assert statement and all(line.bold for line in statement), (code, ce, statement)
        found, description = criteria_and_description(lines[criteria_start + 1:end], cycles, ce, code == 'SLE')
        for cycle, criteria in found.items():
            developed[cycle]['criteriosEvaluacion'].extend(criteria)
        competencies.append({'id': f'ce-{ce}', 'codigoOficial': str(ce), 'enunciado': {'ca': join(statement)},
                             'descripcion': {'ca': paragraphs(description)}, 'descriptoresOperativosRefs': [],
                             'procedencia': provenance(statement + description)})
    labels = [(i, CYCLE[l.text]) for i, l in enumerate(lines[knowledge + 1:], knowledge + 1)
              if l.bold and l.text in CYCLE]
    if code == 'SLE':
        assert not labels
        start = next(i for i in range(knowledge + 1, len(lines)) if lines[i].bold)
        labels = [(start - 1, 3)]
        knowledge_intro = lines[knowledge + 1:start]
    else:
        knowledge_intro = lines[knowledge + 1:labels[0][0]]
    assert tuple(c for _, c in labels) == cycles, (code, labels)
    introduction += ['Sabers'] + paragraphs(knowledge_intro)
    for (start, cycle), end in zip(labels, [i for i, _ in labels[1:]] + [len(lines)]):
        developed[cycle]['bloquesSaberes'] = parse_blocks(lines[start + 1:end], code, cycle)
    return introduction, competencies, list(developed.values())


def apply_editorial_changes(document):
    code = document['materia']['codigo']
    for areas, original, edited in EDITORIAL:
        if code not in areas:
            continue
        applied = 0

        def edit(value):
            nonlocal applied
            if isinstance(value, str):
                applied += value.count(original)
                return value.replace(original, edited)
            if isinstance(value, list):
                return [edit(element) for element in value]
            if isinstance(value, dict):
                return {key: edit(child) for key, child in value.items()}
            return value

        for field in ('introduccion', 'competenciasEspecificas', 'desarrollos'):
            document[field] = edit(document[field])
        assert applied, (code, original)


def extract(*, literal=False):
    catalog = json.loads((SOURCES / 'catalogo.json').read_text(encoding='utf-8'))
    source = next(d for d in catalog['documentos'] if d['id'] == SOURCE_ID)
    path = SOURCES / source['archivo']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == source['sha256']
    documents = []
    with fitz.open(path) as pdf:
        decode_font(pdf)
        general_intro = paragraphs(read_lines(pdf, 45, 47)[7:])
        assert general_intro[0].startswith('L’objectiu de les àrees lingüístiques'), general_intro[0]
        for start, end, expected, areas in CHAPTERS:
            lines = read_lines(pdf, start, end)
            assert lines[0].text == areas[0][2], lines[0]
            for slug, code, name in areas:
                introduction, competencies, developments = parse_chapter(lines, code, expected, general_intro)
                notes = [
                    'El anexo 2 publica los criterios por ciclos, salvo la Segunda Lengua Extranjera, con un único desarrollo. Los saberes conservan la agrupación de la fuente.',
                    'Las abreviaturas de área, las letras de bloque y los identificadores individuales de saberes son internos. Los criterios conservan su numeración impresa.',
                    'El anexo 2 no publica correspondencias individuales criterio-saber ni una tabla de descriptores por competencia. Las listas de referencias quedan vacías.',
                    'El perfil competencial figura en el anexo 1. El artículo 3 del Decreto 480/2024 actualiza el indicador de Primaria CPSAA3 sin modificar los currículos de las áreas del anexo 2.',
                    'La implantación comenzó en primero, tercero y quinto en 2022/2023 y continuó en segundo, cuarto y sexto en 2023/2024.',
                ]
                if start <= 90:
                    notes.append('Los cinco currículos lingüísticos comparten la introducción de las páginas 45–47.')
                if start == 48:
                    notes.append('Aranès i Literatura a l’Aran, Llengua Castellana i Literatura y Llengua Catalana i Literatura comparten las competencias, criterios y saberes de las páginas 48–67.')
                if code == 'AIL':
                    notes.append('Su ámbito territorial es Aran, tal como indica la denominación oficial y el artículo 8.1.a.')
                if code == 'SLE':
                    notes.append('Oferta facultativa en el proyecto lingüístico del centro (artículo 8.9). El anexo contiene un único desarrollo, sin separación por curso. Se ubica en el ciclo superior de acuerdo con la orientación de XTEC.')
                if code == 'EVCE':
                    notes.append('El desarrollo se aplica en quinto o sexto, según la organización del centro. Puede añadirse en otros cursos con criterios formulados por el centro, según el artículo 8.2.')
                documents.append({
                    '$schema': '../../../../schemas/materia.schema.json', 'schemaVersion': '0.11.0',
                    'id': f'es-ct.primaria.{slug}', 'territorio': 'es-ct', 'etapa': 'primaria',
                    'materia': {'codigo': code, 'nombre': {'ca': name},
                                'ciclos': [{'ciclo': d['ciclo'], 'caracter': 'optativa' if code == 'SLE' else 'obligatoria'} for d in developments]},
                    'vigencia': {'entradaEnVigor': '2022-09-30', 'aplicableDesdeCurso': '2022/2023',
                                 'hasta': None, 'estado': 'vigente'},
                    'fuentes': [{'id': SOURCE_ID, 'tipo': 'decreto', 'titulo': source['titulo'],
                                 'publicacion': 'Diari Oficial de la Generalitat de Catalunya',
                                 'numero': source['dogc'], 'fechaPublicacion': source['fechaPublicacion'],
                                 'cve': source['codigoDogc'], 'urlOficial': source['urlOficial'],
                                 'urlVerificacion': source['urlFicha'], 'anexo': '2',
                                 'paginasMateria': {'desde': start, 'hasta': end}}],
                    'introduccion': {'ca': introduction}, 'competenciasEspecificas': competencies, 'desarrollos': developments,
                    'revision': {'estado': 'revisado', 'fuenteComprobada': True, 'fechaUltimaRevision': '2026-12-13',
                                 'metodo': 'Extracción por coordenadas, cotejo con Poppler, inspección visual y revisión humana final.',
                                 'notas': notes},
                })
    if not literal:
        for document in documents:
            apply_editorial_changes(document)
    return documents


def count_knowledge(blocks):
    return sum(len(b.get('saberes', [])) + count_knowledge(b.get('apartados', [])) for b in blocks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for doc in extract():
        code = doc['materia']['codigo']
        print(code, len(doc['competenciasEspecificas']),
              [(d['ciclo'], len(d['criteriosEvaluacion']), count_knowledge(d['bloquesSaberes'])) for d in doc['desarrollos']])
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            (DEST / (doc['id'].rsplit('.', 1)[-1] + '.json')).write_text(
                json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
