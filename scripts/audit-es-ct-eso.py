"""Coteja el texto y la cobertura curricular de ESO con Poppler."""

from collections import Counter
import json
from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import fitz


ROOT = Path(__file__).resolve().parents[1]
EXTRACTOR = runpy.run_path(str(ROOT / 'scripts/extract-es-ct-eso.py'))
NS = {'h': 'http://www.w3.org/1999/xhtml'}
NUMBER = re.compile(r'^\d+\.\d+\.?\s+')


def compact(text):
    return re.sub(r'\s+', '', text).replace('Ɣ', '●').replace('\u00ad', '')


def source_pages(path, first, last, decode=False):
    with fitz.open(path) as original, fitz.open() as selected, tempfile.TemporaryDirectory() as work:
        if decode:
            EXTRACTOR['decode_base'](original)
        selected.insert_pdf(original, from_page=first - 1, to_page=last - 1)
        temp = str(Path(work) / 'selection.pdf')
        selected.save(temp)
        raw = subprocess.check_output(['pdftotext', '-bbox-layout', '-enc', 'UTF-8', temp, '-'])
    pages = {}
    for number, page in enumerate(ET.fromstring(raw).findall('.//h:page', NS), first):
        lines = []
        for line in page.findall('.//h:line', NS):
            x, y = float(line.attrib['xMin']), float(line.attrib['yMin'])
            if not (90 < y < (755 if decode else 790) and x >= 100):
                continue
            groups = [[]]
            for word in line:
                if not word.text:
                    continue
                wx = float(word.attrib['xMin'])
                if groups[-1]:
                    previous = float(groups[-1][-1].attrib['xMax'])
                    if 111 <= x < 128 and 293 <= wx < 322 and wx - previous > 7:
                        groups.append([])
                groups[-1].append(word)
            for group in groups:
                if group:
                    text = ' '.join(w.text for w in group).replace('\uf0b7', '●')
                    if not re.fullmatch(r'\d+(?:/\d+)?', text):
                        lines.append((y, float(group[0].attrib['xMin']), text))
        groups = []
        for line in sorted(lines):
            if not groups or line[0] - groups[-1][0][0] > 1:
                groups.append([])
            groups[-1].append(line)
        ordered = []
        for group in groups:
            row = []
            for y, x, text in sorted(group, key=lambda line: line[1]):
                if row and row[-1][2] in ('-', '●', 'Ɣ'):
                    _, x, marker = row.pop()
                    text = marker + ' ' + text
                row.append((y, x, text))
            ordered.extend(row)
        pages[number] = ordered
    return pages


def rows(pages, numbers, xmin=100, xmax=1000):
    return [text for p in numbers for _, x, text in pages[p] if xmin <= x < xmax]


def assert_text(body, provenance, pages, chapter, column=None, code=None):
    x_min, x_max = 100, 1000
    if column is not None and len(chapter.groups) == 2:
        x_min, x_max = (111, 265) if column == 0 else (265, 1000)
    location = provenance['paginas']
    raw = compact(' '.join(rows(pages, location, x_min, x_max)))
    target = re.escape(compact(body))
    if code:
        target = re.escape(code) + r'\.?' + target
    assert re.search(target, raw), (chapter.start, location, code, body)


def knowledge(block, parsed, counts, pages, chapter):
    parsed.extend([block['nombre']['ca'], *block.get('descripcion', {}).get('ca', [])])
    for text, provenance in block.get('saberes', []):
        assert_text(text, provenance, pages, chapter)
        parsed.append(text)
        counts['saberes'] += 1
    for part in block.get('apartados', []):
        counts['apartados'] += 1
        knowledge(part, parsed, counts, pages, chapter)


def audit_chapter(chapter, source, shared, poppler):
    base = chapter.source == EXTRACTOR['BASE']
    intro, competencies, criteria, blocks = EXTRACTOR['parse_chapter'](
        EXTRACTOR['read_lines'](source, chapter.start, chapter.end, not base), chapter, shared)
    source_rows = rows(poppler, range(chapter.start, chapter.end + 1))
    titles = 3 if chapter.start == 197 else 2 if chapter.start in (332, 5, 18) else 1
    published = []
    expected = Counter()
    before_knowledge = True
    skip = EXTRACTOR['TRAMOS'] | EXTRACTOR['TABLE_LABELS']
    if chapter.start == 332:
        skip |= {'Expressió Artística'}
    for line in source_rows[titles:]:
        marker = line.replace('Ɣ', '●')
        if line == 'Sabers':
            before_knowledge = False
        if EXTRACTOR['CE'].fullmatch(line) or EXTRACTOR['CRITERIA_HEADING'].fullmatch(line) or line in skip:
            continue
        if before_knowledge and NUMBER.match(line):
            expected['criterios'] += 1
            line = NUMBER.sub('', line, count=1)
        elif not before_knowledge and marker.startswith(('-', '●')):
            expected['saberes' if marker.startswith('-') else 'apartados'] += 1
            line = line[1:]
        elif not before_knowledge and EXTRACTOR['BLOCK'].match(line):
            line = EXTRACTOR['BLOCK'].fullmatch(line)[2]
        published.append(line)
    parsed = [line for line in (intro[len(shared):] if 197 <= chapter.start <= 232 else intro) if line not in skip]
    extracted = Counter()
    for ce in competencies:
        for text in [ce['enunciado']['ca'], *ce.get('descripcion', {}).get('ca', [])]:
            assert_text(text, ce['procedencia'], poppler, chapter)
            parsed.append(text)
    for column, group in enumerate(criteria):
        for parent, first, second, body, provenance in group:
            assert parent == int(first), (chapter.start, parent, first, second)
            assert_text(body, provenance, poppler, chapter, column, f'{first}.{second}')
            parsed.append(body)
            extracted['criterios'] += 1
    for group in blocks:
        for block in group:
            knowledge(block, parsed, extracted, poppler, chapter)
    assert expected == extracted, (chapter.start, expected, extracted)
    a = Counter(compact(' '.join(published)))
    b = Counter(compact(' '.join(parsed)))
    assert a == b, (chapter.start, 'faltan', a - b, 'sobran', b - a)
    return extracted


def main():
    base = next((ROOT / 'sources/es-ct/normativa/educacion-basica').glob('*175-2022*.pdf'))
    mod = next(base.parent.glob('*480-2024*.pdf'))
    poppler_source = {
        EXTRACTOR['BASE']: source_pages(base, 194, 452, decode=True),
        EXTRACTOR['MOD']: source_pages(mod, 5, 28),
    }
    doc_dir = ROOT / 'data/es-ct/eso/materias'
    stored = sorted((json.loads(p.read_text(encoding='utf-8')) for p in doc_dir.glob('*.json')), key=lambda d: d['id'])
    generated = sorted(EXTRACTOR['extract'](), key=lambda d: d['id'])
    assert stored == generated and len(stored) == 27
    totals = Counter()
    with fitz.open(base) as original, fitz.open(mod) as amendment:
        EXTRACTOR['decode_base'](original)
        pdfs = {EXTRACTOR['BASE']: original, EXTRACTOR['MOD']: amendment}
        shared = EXTRACTOR['paragraphs'](EXTRACTOR['read_lines'](original, 194, 196)[7:])
        shared_source = rows(poppler_source[EXTRACTOR['BASE']], range(194, 197))[7:]
        assert compact(' '.join(shared)) == compact(' '.join(shared_source))
        for chapter in EXTRACTOR['CHAPTERS']:
            counts = audit_chapter(chapter, pdfs[chapter.source], shared, poppler_source[chapter.source])
            totals.update(counts)
            print(chapter.subjects[0][1], dict(counts))
    physics = next(d for d in stored if d['materia']['codigo'] == 'FQ')
    revised = next(c for c in physics['desarrollos'][-1]['criteriosEvaluacion'] if c['codigoOficial'] == '5.3')
    assert revised['procedencia'] == {'fuenteRef': EXTRACTOR['MOD'], 'paginas': [3]}
    article = subprocess.check_output(['pdftotext', '-f', '3', '-l', '3', '-enc', 'UTF-8', str(mod), '-']).decode('utf-8')
    assert compact('“5.3 ' + revised['texto']['ca'] + '”') in compact(article)
    print('Cotejo de los capítulos y del artículo 4.c:', dict(totals))


if __name__ == '__main__':
    main()
