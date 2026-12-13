"""Coteja con Poppler la estructura y el texto de CFGB de Cataluña."""

from collections import Counter
import json
from pathlib import Path
import re
import runpy
import subprocess

import fitz


ROOT = Path(__file__).resolve().parents[1]
EXTRACTOR = runpy.run_path(str(ROOT / 'scripts/extract-es-ct-cfgb.py'))
AUDIT = runpy.run_path(str(ROOT / 'scripts/audit-es-ct-eso.py'))
compact = AUDIT['compact']


def audit_part(part, title, first, last, pages):
    chapter = EXTRACTOR['ESO']['Chapter'](first, last, len(part['competencies']), ((1, 2),), ())
    raw = AUDIT['rows'](pages, range(first, last + 1))
    start = raw.index(title)
    original = []
    counts = Counter()
    before_knowledge = True
    for line in raw[start + 1:]:
        if line == 'Competències específiques' or EXTRACTOR['ESO']['CE'].fullmatch(line) or EXTRACTOR['ESO']['CRITERIA_HEADING'].fullmatch(line):
            continue
        if line == 'Sabers':
            before_knowledge = False
            continue
        if before_knowledge and AUDIT['NUMBER'].match(line):
            counts['criterios'] += 1
            line = AUDIT['NUMBER'].sub('', line, count=1)
        if not before_knowledge and line.startswith('-'):
            counts['saberes'] += 1
            line = re.sub(r'^-\s*', '', line, count=1)
        original.append(line)
    parsed = part['intro'] + part['knowledge_intro']
    extracted = Counter()
    for c in part['competencies']:
        for text in [c['enunciado']['ca'], *c['descripcion']['ca']]:
            AUDIT['assert_text'](text, c['procedencia'], pages, chapter)
            parsed.append(text)
    for parent, suffix, text, provenance in part['criteria']:
        AUDIT['assert_text'](text, provenance, pages, chapter, code=f'{parent}.{suffix}')
        parsed.append(text)
        extracted['criterios'] += 1
    for block in part['blocks']:
        AUDIT['knowledge'](block, parsed, extracted, pages, chapter)
    assert extracted['apartados'] == (4 if title == EXTRACTOR['PARTS'][1][0] else 0)
    extracted.pop('apartados', None)
    assert counts == extracted, (title, counts, extracted)
    literal = Counter(compact(' '.join(original)))
    output = Counter(compact(' '.join(parsed)))
    assert literal == output, (title, 'faltan', literal - output, 'sobran', output - literal)
    return extracted


def main():
    m = EXTRACTOR
    sources = json.loads((m['SOURCES'] / 'catalogo.json').read_text(encoding='UTF-8'))['documentos']
    documents = {d['id']: m['SOURCES'] / d['archivo'] for d in sources}
    path = documents[m['BASE']]
    pages = AUDIT['source_pages'](path, 458, 487, decode=True)
    with fitz.open(path) as pdf:
        m['ESO']['decode_base'](pdf)
        for title, first, last, expected in m['PARTS']:
            part = m['parse_part'](m['ESO']['read_lines'](pdf, first, last), title, first, last, expected)
            print(title, expected, dict(audit_part(part, title, first, last, pages)))
    generated = sorted(m['extract'](), key=lambda d: d['id'])
    stored = sorted([json.loads(f.read_text(encoding='UTF-8')) for f in m['DEST'].glob('*.json')], key=lambda d: d['id'])
    assert stored == generated and len(stored) == 2
    guidance = subprocess.check_output(['pdftotext', '-f', '5', '-l', '6', '-enc', 'UTF-8',
                                       str(documents[m['GUIDE']]), '-']).decode('UTF-8')
    assert '66hores' in compact(guidance) and 'EducacióFísica' in compact(guidance)
    print('Cotejo completo de las 30 páginas del anexo y las instrucciones de aplicación.')


if __name__ == '__main__':
    main()
