"""Coteja la cobertura y el texto de Primaria con las coordenadas de Poppler."""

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
EXTRACTOR = runpy.run_path(str(ROOT / 'scripts/extract-es-ct-primaria.py'))
NS = {'h': 'http://www.w3.org/1999/xhtml'}
LABEL = re.compile(r'^(?:1r\s*(?:i|-)\s*2n|3r\s*(?:i|-)\s*4t|5è\s*(?:i|o|-)\s*6è)$')
NUMBER = re.compile(r'^\d+\.\d+\.?\s*')


def compact(text):
    return re.sub(r'\s+', '', text).replace('Ɣ', '●').replace('\u00ad', '')


def read_source_pages():
    path = next((ROOT / 'sources/es-ct/normativa/educacion-basica').glob('*175-2022*.pdf'))
    with fitz.open(path) as original, fitz.open() as decoded, tempfile.TemporaryDirectory() as work:
        EXTRACTOR['decode_font'](original)
        decoded.insert_pdf(original, from_page=44, to_page=192)
        temp = Path(work) / 'annex-2.pdf'
        decoded.save(temp)
        raw = subprocess.check_output(['pdftotext', '-bbox-layout', '-enc', 'UTF-8', str(temp), '-'])
    pages = {}
    for number, page in enumerate(ET.fromstring(raw).findall('.//h:page', NS), 45):
        lines = []
        for line in page.findall('.//h:line', NS):
            x, y = float(line.attrib['xMin']), float(line.attrib['yMin'])
            if 102 < y < 736 and x >= 100:
                # Poppler a veces une dos celdas que coinciden en la misma altura.
                groups = [[]]
                for word in line:
                    if not word.text:
                        continue
                    wx = float(word.attrib['xMin'])
                    prev = groups[-1][-1] if groups[-1] else None
                    if prev is not None and (106 <= x < 114 or 230 <= x < 245) and (232 <= wx < 245 or 360 <= wx < 375):
                        if wx - float(prev.attrib['xMax']) > 4:
                            groups.append([])
                    groups[-1].append(word)
                for group in groups:
                    if group:
                        lines.append((y, float(group[0].attrib['xMin']), ' '.join(w.text for w in group)))
        rows = []
        for line in sorted(lines):
            if not rows or abs(line[0] - rows[-1][0][0]) > 1:
                rows.append([])
            rows[-1].append(line)
        pages[number] = [line for row in rows for line in sorted(row, key=lambda item: item[1])]
    assert len(pages) == 149
    return pages


def knowledge_entities(block):
    yield block['nombre']['ca']
    for item in block.get('saberes', []):
        yield item
    for child in block.get('apartados', []):
        yield from knowledge_entities(child)


def assert_in_source(entity, pages, cycle=None, code=None):
    location = entity['procedencia']['paginas']
    assert location == sorted(set(location)), location
    if 'enunciado' in entity:
        texts = [entity['enunciado']['ca'], *entity['descripcion']['ca']]
    else:
        texts = [entity['texto']['ca']]
    rows = [line for p in location for line in pages[p]]
    if cycle and code not in ('SLE', 'EVCE'):
        left, right = [(106, 170), (170, 300), (300, 500)][cycle - 1]
        rows = [line for line in rows if left <= line[1] < right]
    else:
        rows = [line for line in rows if line[1] < 170]
    source = compact(' '.join(t for _, _, t in rows))
    for text in texts:
        if cycle:
            number = entity['codigoOficial']
            assert re.search(re.escape(number) + r'\.?' + re.escape(compact(text)), source), (code, cycle, location, entity['id'], text)
        else:
            assert compact(text) in source, (code, location, entity['id'], text)


def audit_chapter(doc, pages):
    source = doc['fuentes'][0]['paginasMateria']
    start, end = source['desde'], source['hasta']
    code = doc['materia']['codigo']
    language = start <= 90
    area_intro = doc['introduccion']['ca']
    if language:
        first = area_intro.index('Competències específiques')
        source_intro = [t for p in range(45, 48) for _, _, t in pages[p]][7:]
        assert compact(' '.join(area_intro[:first])) == compact(' '.join(source_intro)), code
        area_intro = area_intro[first:]
    original_rows = [t for p in range(start, end + 1) for _, _, t in pages[p]]
    raw = []
    counts = Counter()
    before_knowledge = True
    for text in original_rows[3 if start == 48 else 1:]:
        if text == 'Sabers':
            before_knowledge = False
        marker = compact(text)
        if EXTRACTOR['CE'].fullmatch(text) or text == 'Criteris d’avaluació' or LABEL.fullmatch(text) or text in EXTRACTOR['CYCLE']:
            continue
        if marker.startswith('-') or marker.startswith('●'):
            counts['saberes' if marker.startswith('-') else 'apartados'] += 1
            text = text[1:]
        if before_knowledge and NUMBER.match(text):
            counts['criterios'] += 1
            text = NUMBER.sub('', text, count=1)
        raw.append(text)
    parsed = list(area_intro)
    checked = Counter()
    for entity in doc['competenciasEspecificas']:
        assert_in_source(entity, pages, code=code)
        parsed.extend([entity['enunciado']['ca'], *entity['descripcion']['ca']])
    for development in doc['desarrollos']:
        for entity in development['criteriosEvaluacion']:
            assert_in_source(entity, pages, development['ciclo'], code)
            parsed.append(entity['texto']['ca'])
            checked['criterios'] += 1
        for block in development['bloquesSaberes']:
            checked['apartados'] += len(block.get('apartados', []))
            for item in knowledge_entities(block):
                if isinstance(item, str):
                    parsed.append(item)
                else:
                    assert_in_source(item, pages, code=code)
                    parsed.append(item['texto']['ca'])
                    checked['saberes'] += 1
    assert counts == checked, (code, counts, checked)
    a = Counter(compact(' '.join(raw)))
    b = Counter(compact(' '.join(parsed)))
    assert a == b, (code, 'caracteres que faltan', a - b, 'caracteres sobrantes', b - a)
    return {'competencias': len(doc['competenciasEspecificas']), 'criterios': counts['criterios'],
            'saberes': counts['saberes'], 'desarrollos': len(doc['desarrollos'])}


def main():
    pages = read_source_pages()
    source_dir = ROOT / 'data/es-ct/primaria/materias'
    stored = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(source_dir.glob('*.json'))]
    generated = sorted(EXTRACTOR['extract'](), key=lambda d: d['id'])
    assert stored == generated and len(stored) == 10
    docs = sorted(EXTRACTOR['extract'](literal=True), key=lambda d: d['id'])
    totals = Counter()
    for doc in docs:
        counts = audit_chapter(doc, pages)
        totals.update(counts)
        print(doc['materia']['codigo'], counts)
    print('Cotejo completo:', dict(totals))


if __name__ == '__main__':
    main()
