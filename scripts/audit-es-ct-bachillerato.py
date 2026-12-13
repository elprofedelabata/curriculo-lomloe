"""Coteja la extracción de Bachillerato con el texto independiente de Poppler."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import unicodedata
import xml.etree.ElementTree as ET

import fitz


ROOT = Path(__file__).resolve().parents[1]
EXTRACTOR = runpy.run_path(str(ROOT / 'scripts/extract-es-ct-bachillerato.py'))
NS = {'h': 'http://www.w3.org/1999/xhtml'}
WORD = re.compile(r'^[-–—•●\uf0b7]\s*')


def compact(text):
    text = text.replace('\u0001', '').replace('\ufffd', '').replace('\u00ad', '').replace('\uf0b7', '●')
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', text))


def source_pages(path, first, last, guidance=False):
    raw = subprocess.check_output(['pdftotext', '-f', str(first), '-l', str(last),
                                   '-bbox-layout', '-enc', 'UTF-8', str(path), '-'])
    pages = {}
    for number, page in enumerate(ET.fromstring(raw).findall('.//h:page', NS), first):
        found = []
        for line in page.findall('.//h:line', NS):
            x, y = float(line.attrib['xMin']), float(line.attrib['yMin'])
            if x < (75 if guidance else 97) or not (75 if guidance else 116) < y < (770 if guidance else 742):
                continue
            groups = [[]]
            for word in line:
                if not word.text:
                    continue
                wx = float(word.attrib['xMin'])
                if groups[-1]:
                    previous = float(groups[-1][-1].attrib['xMax'])
                    if 103 <= x < 128 and 278 <= wx <= 324 and wx - previous > 7:
                        groups.append([])
                groups[-1].append(word)
            for words in groups:
                if not words:
                    continue
                text = ' '.join(word.text for word in words)
                width = float(words[-1].attrib['xMax']) - float(words[0].attrib['xMin'])
                assert width <= 15 or not EXTRACTOR['UNREADABLE'].search(text), (path, number, y, text)
                if compact(text) and not re.fullmatch(r'\d+(?:/\d+)?', text):
                    found.append((y, float(words[0].attrib['xMin']), text))
        groups = []
        for line in sorted(found):
            if not groups or line[0] - groups[-1][0][0] > 1:
                groups.append([])
            groups[-1].append(line)
        pages[number] = [line for group in groups for line in sorted(group, key=lambda l: l[1])]
    assert len(pages) == last - first + 1
    return pages


def assert_text(body, rows, pages, title, column=None, code=None):
    start, stop = 0, 1000
    if column is not None:
        start, stop = (0, 265) if column == 0 else (265, 1000)
    window = {row.page for row in rows}
    text = compact(' '.join(t for n in sorted(window) for _, x, t in pages[n]
                            if start <= x < stop and (column is None or t not in EXTRACTOR['LEVEL'])))
    prefix = re.escape(code) + r'\.?' if code else ''
    assert re.search(prefix + re.escape(compact(body)), text), (title, sorted(window), code, body)


def audit_pages(lines, pages, source):
    extracted = defaultdict(Counter)
    for line in lines:
        extracted[line.page].update(c for c in compact(line.text) if c.isalnum())
    for number, rows in pages.items():
        published = Counter(c for _, _, text in rows for c in compact(text) if c.isalnum())
        assert published == extracted[number], (source, number, published - extracted[number])


def audit_block(block, taken, pages, title):
    taken.extend([block['title'], *block['overview']])
    total = 0
    for text, rows in block['items']:
        assert_text(text, rows, pages, title)
        taken.append(text)
        total += 1
    for sub in block['children']:
        total += audit_block(sub, taken, pages, title)
    return total


def audit(chapter, body, source, pages):
    intro, competencies, criteria, blocks, preface = EXTRACTOR['parse'](chapter, body, source)
    taken = list(intro) + [l.text for l in preface]
    for c in competencies:
        texts = [c['enunciado']['ca'], *c.get('descripcion', {}).get('ca', [])]
        # La procedencia se conserva agregada para el enunciado y su desarrollo.
        rows = [l for l in body if l.page in c['procedencia']['paginas']]
        for segment in texts:
            assert_text(segment, rows, pages, chapter.title)
        taken.extend(texts)
    for column, group in enumerate(criteria):
        for parent, code, text, rows in group:
            assert code.split('.')[0] == parent, (chapter.title, parent, code)
            assert_text(text, rows, pages, chapter.title, column if len(criteria) > 1 else None, code)
            taken.append(text)
    saberes = sum(audit_block(b, taken, pages, chapter.title) for group in blocks for b in group)
    before_sabers = True
    expected = []
    for l in body:
        text = l.text
        if text == 'Sabers':
            before_sabers = False
            continue
        if text in EXTRACTOR['LEVEL'] or text == 'Competències específiques' or EXTRACTOR['CE'].fullmatch(text) or EXTRACTOR['CRITERIA_HEADING'].fullmatch(text):
            continue
        if before_sabers and (match := EXTRACTOR['CRITERION'].fullmatch(text)):
            text = match[3]
        elif not before_sabers:
            text = WORD.sub('', text, count=1)
        expected.append(text)
    a = Counter(compact(' '.join(expected)))
    b = Counter(compact(' '.join(taken)))
    assert a == b, (chapter.title, 'faltan', a - b, 'sobran', b - a)
    return len(competencies), sum(map(len, criteria)), saberes


def main():
    m = EXTRACTOR
    catalog = json.loads((m['SOURCES'] / 'catalogo.json').read_text(encoding='UTF-8'))
    sources = {d['id']: m['SOURCES'] / d['archivo'] for d in catalog['documentos']}
    path = m['DEST']
    stored = [json.loads(p.read_text(encoding='UTF-8'))
              for directory in (path / 'materias', path / 'versiones/2027-2028')
              for p in directory.glob('*.json')]
    generated = m['extract']()
    assert sorted(stored, key=lambda d: d['id']) == sorted(generated, key=lambda d: d['id'])
    for source, first, last, specs in ((m['BASE'], 39, 547, m['BASE_CHAPTERS']),
                                       (m['MOD'], 10, 138, m['MOD_CHAPTERS'])):
        with fitz.open(sources[source]) as pdf, tempfile.TemporaryDirectory() as work:
            path = sources[source]
            if source == m['BASE']:
                m['decode_base'](pdf)
                path = Path(work) / 'decreto-con-mapa-corregido.pdf'
                pdf.save(path)
            pages = source_pages(path, first, last)
            lines = m['read_lines'](pdf, first, last)
        audit_pages(lines, pages, source)
        for ch, body in m['chapters'](lines, specs):
            print(ch.code, audit(ch, body, source, pages))
    source = m['ESTADA']
    with fitz.open(sources[source]) as pdf:
        lines = m['read_lines'](pdf, 1, 5, guidance=True)[1:]
    chapter = m['Chapter'](1, 'Estada a l’Empresa', 'EE', (1,), 'optativa')
    print(chapter.code, audit(chapter, lines, source, source_pages(sources[source], 1, 5, guidance=True)))
    print(f'Cotejo completado para {len(stored)} documentos.')


if __name__ == '__main__':
    main()
