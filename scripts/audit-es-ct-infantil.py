"""Cotejo independiente de Infantil de Cataluña con Poppler, sin usar el extractor.

Contrasta íntegramente el texto y su orden, los criterios de cada competencia,
las procedencias y la representación de ciclos y final de etapa.
"""

from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    'EAC': (4, 13, 16, 37),
    'ECL': (2, 11, 24, 48),
    'EEC': (3, 13, 10, 28),
    'EDM': (2, 9, 12, 21),
}
ORIGINALS = (
    ('la literatura, oral i escrita, ofereix', 'la literatura, oral i escrita ofereix'),
    ('i li permet anar prenent consciència', 'i li permeten anar prenent consciència'),
    ('el foment de la valoració de la diversitat', 'el foment de la valoració a la diversitat'),
    ('La curiositat i la capacitat investigadora són inherents',
     'La curiositat i la capacitat investigadora és inherent'),
)


def canonical(text: str) -> str:
    text = unicodedata.normalize('NFC', ' '.join(text.split()))
    return re.sub(r'(?<=\w)-\s+(?=\w)', '-', text)


def original(text: str) -> str:
    for edited, printed in ORIGINALS:
        text = text.replace(edited, printed)
    return text


def clean_page(page: str) -> str:
    lines = []
    for line in page.splitlines():
        line = line.strip()
        if not line or re.match(r'^\d+/39\s', line) or line.startswith(('CVE-DOGC-', 'ISSN 1988-298X')):
            continue
        lines.append(line)
    return '\n'.join(lines)


def source_content(axis: str) -> str:
    lines = []
    for line in axis.splitlines()[1:]:
        if line in ("Competències específiques de l'etapa", "Criteris d'avaluació de final d'etapa",
                    'Sabers', 'Primer cicle', 'Segon cicle'):
            continue
        line = re.sub(r'^Competència específica \d+\.\s*', '', line)
        lines.append(re.sub(r'^-\s+', '', line))
    return canonical(' '.join(lines))


def document_content(document: dict) -> str:
    parts = list(document['introduccion']['ca'])
    cycles = [d for d in document['desarrollos'] if 'ciclo' in d]
    final = next(d for d in document['desarrollos'] if d.get('ambito') == 'final-etapa')
    for ce in document['competenciasEspecificas']:
        parts += [ce['enunciado']['ca'], *ce['descripcion']['ca']]
        parts += [c['texto']['ca'] for c in final['criteriosEvaluacion'] if c['competenciaEspecificaRef'] == ce['id']]
        blocks = sorted({b['codigo'] for d in cycles for b in d['bloquesSaberes']
                         if b['competenciaEspecificaRef'] == ce['id']})
        for letter in blocks:
            printed_title = False
            for development in cycles:
                for block in development['bloquesSaberes']:
                    if block['codigo'] != letter:
                        continue
                    if not printed_title:
                        parts.append(block['nombre']['ca'])
                        printed_title = True
                    parts += [s['texto']['ca'] for s in block['saberes']]
    return canonical(original(' '.join(parts)))


def assert_equal(expected: str, actual: str, label: str) -> None:
    if expected != actual:
        differences = []
        for tag, a, b, x, y in difflib.SequenceMatcher(None, expected, actual, autojunk=False).get_opcodes():
            if tag != 'equal':
                differences.append({'tipo': tag, 'pdf': expected[max(0, a - 55):b + 55],
                                    'json': actual[max(0, x - 55):y + 55]})
        raise AssertionError((label, differences[:8]))


def main() -> None:
    sys.stdout.reconfigure(encoding='utf-8')
    catalog = json.loads((ROOT / 'sources/es-ct/normativa/catalogo.json').read_text(encoding='utf-8'))
    source = next(d for d in catalog['documentos'] if d['id'] == 'es-ct-infantil-decreto-21-2023')
    pdf = ROOT / 'sources/es-ct/normativa' / source['archivo']
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == source['sha256']
    text = subprocess.check_output(['pdftotext', '-layout', '-enc', 'UTF-8', str(pdf), '-']).decode('utf-8')
    pages = [clean_page(p) for p in text.split('\f')[:39]]
    assert len(pages) == 39
    all_text = '\n'.join(pages[17:38]).split('Annex 3', 1)[0].strip()
    axes = re.split(r'(?m)(?=^Eix [1-4]\. )', all_text)
    axes = [a.strip() for a in axes if a.strip()]
    assert len(axes) == 4
    documents = sorted((ROOT / 'data/es-ct/infantil/materias').glob('*.json'))
    assert len(documents) == 4
    totals = [0, 0, 0]
    for position, path in enumerate(documents):
        doc = json.loads(path.read_text(encoding='utf-8'))
        code = doc['materia']['codigo']
        expected = EXPECTED[code]
        assert doc['schemaVersion'] == '0.11.0'
        assert doc['fuentes'][0]['id'] == source['id']
        assert doc['vigencia']['entradaEnVigor'] == '2023-02-10'
        assert doc['vigencia']['aplicableDesdeCurso'] == '2022/2023'
        cycles = [d for d in doc['desarrollos'] if 'ciclo' in d]
        assert [d['ciclo'] for d in cycles] == [1, 2]
        assert [d['orientativo'] for d in cycles] == [True, False]
        assert all(not d['criteriosEvaluacion'] for d in cycles)
        final = next(d for d in doc['desarrollos'] if d.get('ambito') == 'final-etapa')
        assert not final['bloquesSaberes'] and 'ciclo' not in final and 'curso' not in final
        criteria = final['criteriosEvaluacion']
        counts = (len(doc['competenciasEspecificas']), len(criteria),
                  *[sum(len(b['saberes']) for b in d['bloquesSaberes']) for d in cycles])
        assert counts == expected, (code, counts)
        assert_equal(source_content(axes[position]), document_content(doc), f'{code}: texto íntegro')
        source_ces = re.split(r'(?m)^Competència específica \d+\. ', axes[position])[1:]
        ce_ids = {c['id'] for c in doc['competenciasEspecificas']}
        for number, ce_text in enumerate(source_ces, 1):
            raw_criteria = ce_text.split("Criteris d'avaluació de final d'etapa", 1)[1].split('Sabers', 1)[0]
            printed = [canonical(t) for t in re.split(r'(?m)^- ', raw_criteria)[1:]]
            stored = [c['texto']['ca'] for c in criteria if c['competenciaEspecificaRef'] == f'ce-{number}']
            assert printed == stored, (code, number, 'criterios por competencia')
        entities = list(doc['competenciasEspecificas']) + list(criteria)
        for d in cycles:
            for b in d['bloquesSaberes']:
                assert b['competenciaEspecificaRef'] in ce_ids
                for saber in b['saberes']:
                    assert saber['codigoOficial'] is None
                    assert saber['id'].startswith(f"{code}.{d['ciclo']}.{b['codigo']}.")
                    entities.append(saber)
        assert len({e['id'] for e in entities}) == len(entities)
        for criterion in criteria:
            assert criterion['codigoOficial'] is None and not criterion['saberesBasicosRefs']
            assert criterion['competenciaEspecificaRef'] in ce_ids
            assert criterion['id'].startswith('cri-etapa-')
        for ce in doc['competenciasEspecificas']:
            assert not ce['descriptoresOperativosRefs'] and not ce.get('competenciasClaveRefs')
        for entity in entities:
            prov = entity['procedencia']
            assert prov['fuenteRef'] == source['id'] and prov['paginas'] == sorted(set(prov['paginas']))
            assert all(18 <= p <= 38 for p in prov['paginas'])
            page_text = canonical(' '.join(pages[n - 1] for n in prov['paginas']))
            texts = ([entity['enunciado']['ca'], *entity['descripcion']['ca']]
                     if 'enunciado' in entity else [entity['texto']['ca']])
            for value in texts:
                assert canonical(original(value)) in page_text, (code, entity['id'], prov['paginas'], value)
        totals[0] += counts[0]
        totals[1] += counts[1]
        totals[2] += counts[2] + counts[3]
        print(f'{code}: texto íntegro, criterios, ciclos, bloques y {len(entities)} procedencias correctos.')
    assert totals == [11, 46, 196]
    print('Cotejo completo: 4 ejes, 11 competencias, 46 criterios, 196 saberes y 253 procedencias.')


if __name__ == '__main__':
    main()
