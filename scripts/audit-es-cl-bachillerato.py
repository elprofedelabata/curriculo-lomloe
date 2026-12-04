"""Coteja íntegramente los ocho primeros capítulos y mapas de Bachillerato de Castilla y León."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ID = 'es-cl-bachillerato-decreto-40-2022'
VALID = {f'{p}{i}' for p, n in [('CCL', 5), ('CP', 3), ('STEM', 5), ('CD', 5), ('CC', 4), ('CE', 3)] for i in range(1, n + 1)} | {'CPSAA1.1', 'CPSAA1.2', 'CPSAA2', 'CPSAA3.1', 'CPSAA3.2', 'CPSAA4', 'CPSAA5', 'CCEC1', 'CCEC2', 'CCEC3.1', 'CCEC3.2', 'CCEC4.1', 'CCEC4.2'}
AREAS = (
    ('analisis-musical', 'AM', 5, (1, 2), ((16, 18), (21, 22))),
    ('anatomia-aplicada', 'AA', 6, (1,), ((32, 41),)),
    ('artes-escenicas', 'AE', 5, (1, 2), ((10, 28), (11, 32))),
    ('biologia', 'BIO', 6, (2,), ((15, 41),)),
    ('biologia-geologia-y-ciencias-ambientales', 'BGCA', 6, (1,), ((19, 53),)),
    ('ciencias-generales', 'CG', 6, (2,), ((15, 30),)),
    ('coro-y-tecnica-vocal', 'CTV', 4, (1, 2), ((14, 23), (12, 21))),
    ('cultura-audiovisual', 'CAU', 4, (1,), ((20, 29),)),
)
spec = importlib.util.spec_from_file_location('cl_poppler', ROOT / 'scripts/audit-es-cl-eso.py')
base = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = base
spec.loader.exec_module(base)
compact = base.compact
EVENTS = []


def body(page):
    rows = [line for line in page.splitlines() if not re.match(r'^\s*(?:Boletín Oficial de Castilla y León|Núm\. 190\s|CV: BOCYL-D-30092022-4)', line)]
    return compact(re.sub(r'(?m)^\s*[-−–]\s*', '- ', '\n'.join(rows)))


def take_text(source, value, code, identifier):
    if (code, identifier) == ('AM', 'cri-1-4-5'):
        value = value.replace('audición e interpretación musical', 'audición y e interpretación musical')
    if (code, identifier) == ('CAU', 'cri-1-1-2'):
        value = value.replace('reglas y códigos por los que', 'reglas y códigos por las que')
    target = compact(value)
    if source.text[source.position:source.position + len(target)] == target:
        source.take(value)
    else:
        assert value.endswith('.') and source.text[source.position:source.position + len(target) - 1] == target[:-1], (code, identifier, target, source.text[source.position:source.position + len(target) + 60])
        source.take(value[:-1])
        EVENTS.append({'tipo': 'punto-final', 'materia': code, 'id': identifier})


def refs(source, values, where, criterion=False):
    if criterion:
        match = re.match(r'([^()]*)\)', source.text[source.position:])
        assert match, where
        raw = match[1]
    else:
        match = re.match(r'(?:[A-Z]+\d+(?:\.\d+)?[,.]*|y)+', source.text[source.position:])
        assert match, (where, source.text[source.position:source.position + 100])
        raw = match[0]
    aliases = {'CCCL2': 'CCL2', 'CCCL3': 'CCL3', 'CCLC1': 'CCL1', 'CCLC2': 'CCL2', 'CCE3': 'CC3', 'CPSAA1.3': 'CPSAA3.1'}
    # Sin espacios, un descriptor final sin punto puede pegarse al número
    # de la competencia siguiente. Solo se separa si la lista entera coincide.
    if not criterion:
        following = str(int(where[1]) + 1) + '.'
        if raw.endswith(following):
            candidate = raw[:-len(following)]
            candidate_values = [aliases.get(t, t) for t in re.findall(r'[A-Z]+\d+(?:\.\d+)?', candidate)]
            if candidate_values == values:
                raw = candidate
    tokens = re.findall(r'[A-Z]+\d+(?:\.\d+)?', raw)
    assert re.fullmatch(r'[,.;y]*', re.sub(r'[A-Z]+\d+(?:\.\d+)?', '', raw)), (where, raw)
    normalized = [aliases.get(t, t) for t in tokens]
    assert normalized == values and set(values) <= VALID, (where, raw, values, normalized)
    assert len(values) == len(set(values))
    source.take(raw)
    if raw.rstrip('.,') != ','.join(values):
        EVENTS.append({'tipo': 'descriptores', 'localizador': where, 'publicado': raw, 'normalizado': values})


def verify(doc, source, expected, courses, counts):
    code = doc['materia']['codigo']; start_area = source.position
    source.take(doc['materia']['nombre']['es'].upper())
    for paragraph in doc['introduccion']['es']:
        if code == 'AM':
            paragraph = paragraph.replace('para abordar la práctica interpretativa fomentarán', 'para abordar la práctica interpretativa fomentará')
        if code == 'CTV':
            paragraph = paragraph.replace('La distribución de los agrupamientos, de los tiempos y de los espacios será flexible', 'La distribución de los agrupamientos, de los tiempos y de los espacios serán flexibles')
        source.take(paragraph)
    source.take('Currículo de la materia')
    source.period(); source.prefix(r'Competencias[Ee]specíficas')
    assert len(doc['competenciasEspecificas']) == expected
    ids = []; origins = references = criteria_count = contents_count = 0

    def origin(item, start):
        nonlocal origins
        assert item['procedencia'] == {'fuenteRef': SOURCE_ID, 'paginas': source.pages_since(start)}, (code, item['id'], item['procedencia'], source.pages_since(start))
        origins += 1

    for ce in doc['competenciasEspecificas']:
        start = source.position; ids.append(ce['id'])
        source.take(ce['codigoOficial'] + '. ' + ce['enunciado']['es'])
        for paragraph in ce['descripcion']['es']:
            source.take(paragraph)
        source.prefix(r'Estacompetencia(?:específica)?seconectaconlossiguientesdescriptores:')
        refs(source, ce['descriptoresOperativosRefs'], [code, ce['codigoOficial']])
        references += len(ce['descriptoresOperativosRefs']); origin(ce, start)
    assert [d['curso'] for d in doc['desarrollos']] == list(courses)
    for dev, (criteria_expected, contents_expected) in zip(doc['desarrollos'], counts):
        course = dev['curso']
        if len(courses) == 2:
            source.take(doc['materia']['nombre']['es'] + (' I' if course == 1 else ' II'))
        source.take('Criterios de evaluación')
        previous = None
        for criterion in dev['criteriosEvaluacion']:
            number = criterion['codigoOficial'].split('.')[0]
            if number != previous:
                source.take('Competencia específica ' + number); source.period(); previous = number
            start = source.position
            source.take(criterion['codigoOficial']); source.period()
            take_text(source, criterion['texto']['es'], code, criterion['id'])
            source.take('('); refs(source, criterion['descriptoresOperativosRefs'], [code, course, criterion['codigoOficial']], True)
            source.take(')'); source.period()
            assert criterion['competenciaEspecificaRef'] == 'ce-' + number and not criterion['saberesBasicosRefs']
            assert criterion['competenciaEspecificaRef'] in ids
            ids.append(criterion['id']); origin(criterion, start)
            references += len(criterion['descriptoresOperativosRefs'])
        assert len(dev['criteriosEvaluacion']) == criteria_expected
        criteria_count += criteria_expected
        source.take('Contenidos'); count = 0
        for block in dev['bloquesSaberes']:
            source.take(block['codigo']); source.period(); source.take(block['nombre']['es']); source.period()
            for part in block.get('apartados', [block]):
                if part is not block:
                    source.take(part['codigo']); source.period(); source.take(part['nombre']['es']); source.period()
                for content in part['saberes']:
                    start = source.position
                    source.take('-'); take_text(source, content['texto']['es'], code, content['id'])
                    assert content['codigoOficial'] is None
                    ids.append(content['id']); origin(content, start); count += 1
        assert count == contents_expected, (code, course, count, contents_expected)
        contents_count += count
    assert len(ids) == len(set(ids))
    pages = source.pages_since(start_area)
    assert doc['fuentes'][0]['paginasMateria'] == {'desde': pages[0], 'hasta': pages[-1]}
    return {'materia': code, 'competencias': expected, 'desarrollos': len(courses), 'criterios': criteria_count, 'contenidos': contents_count, 'procedencias': origins, 'referenciasDescriptor': references}


def verify_maps(pdf, documents):
    differences = []; rows = marks = 0
    for page, doc in zip(range(757, 765), documents):
        words = base.bbox_words(pdf, page)
        name = compact(doc['materia']['nombre']['es']).casefold()
        title_lines = [''.join(t for t, x, y, top in sorted(words, key=lambda w: w[1]) if abs(top - candidate_top) < 1).casefold() for t, x, y, candidate_top in words if t.casefold() == doc['materia']['nombre']['es'].split()[0].casefold()]
        assert name in title_lines, (page, doc['materia']['nombre']['es'], title_lines)
        columns = sorted((x, text) for text, x, y, top in words if text in VALID)
        assert len(columns) == 38, (page, len(columns))
        row_numbers = sorted((y, text) for text, x, y, top in words if text.isdigit() and 1 <= int(text) <= 10 and 100 < x < columns[0][0])
        assert len(row_numbers) == len(doc['competenciasEspecificas']), (page, row_numbers)
        assigned = 0
        for (row_y, number), ce in zip(row_numbers, doc['competenciasEspecificas']):
            assert number == ce['codigoOficial']
            ticks = [(x, y) for t, x, y, top in words if t in {'\uf0fc', '✓', '✔'} and abs(y - row_y) < 10]
            descriptors = []
            for x, y in ticks:
                col_x, descriptor = min(columns, key=lambda c: abs(c[0] - x))
                assert abs(x - col_x) < 7, (page, x, col_x)
                descriptors.append(descriptor)
            assert len(descriptors) == len(set(descriptors))
            descriptors.sort(key=lambda descriptor: next(x for x, code in columns if code == descriptor))
            if set(descriptors) != set(ce['descriptoresOperativosRefs']):
                differences.append({'materia': doc['materia']['codigo'], 'competencia': number, 'paginaMapa': page, 'mapa': descriptors, 'narrativa': ce['descriptoresOperativosRefs']})
            assigned += len(ticks); rows += 1
        assert assigned == sum(t in {'\uf0fc', '✓', '✔'} for t, x, y, top in words), (page, 'marcas sin asignar')
        marks += assigned
    assert rows == 42 and marks == 514
    assert len(differences) == 1 and (differences[0]['materia'], differences[0]['competencia'], differences[0]['paginaMapa']) == ('CAU', '3', 764)
    assert set(differences[0]['narrativa']) - set(differences[0]['mapa']) == {'CPSAA5'}
    assert not set(differences[0]['mapa']) - set(differences[0]['narrativa'])
    return {'filas': rows, 'marcas': marks, 'discrepancias': differences}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packages', type=Path); parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    if args.packages:
        sys.path.insert(0, str(args.packages.resolve()))
    import jsonschema
    catalog = json.loads((ROOT / 'sources/es-cl/normativa/catalogo.json').read_text(encoding='utf-8'))
    src = next(s for s in catalog['documentos'] if s['id'] == SOURCE_ID)
    pdf = ROOT / 'sources/es-cl/normativa' / src['archivo']
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == src['sha256']
    source = base.Source([body(p) for p in base.raw_pages(pdf, 63, 166)], first=63)
    source.take('ANEXO III MATERIAS DE BACHILLERATO')
    validator = jsonschema.Draft202012Validator(json.loads((ROOT / 'schemas/materia.schema.json').read_text(encoding='utf-8')), format_checker=jsonschema.FormatChecker())
    documents = []; counts = []
    for slug, code, expected, courses, count in AREAS:
        doc = json.loads((ROOT / 'data/es-cl/bachillerato/materias' / (slug + '.json')).read_text(encoding='utf-8'))
        validator.validate(doc)
        assert doc['revision']['estado'] == 'revisado' and doc['revision']['fuenteComprobada']
        counts.append(verify(doc, source, expected, courses, count)); documents.append(doc)
        print(json.dumps(counts[-1], ensure_ascii=False))
    assert source.position == len(source.text), source.text[source.position:source.position + 200]
    expected_periods = {('AE', 'AE.1.D.08'), ('BGCA', 'BGCA.1.F.07'), ('CAU', 'cri-1-1-2'), ('CAU', 'cri-1-3-3'), ('CAU', 'cri-1-4-5')}
    actual_periods = {(e['materia'], e['id']) for e in EVENTS if e['tipo'] == 'punto-final'}
    assert actual_periods == expected_periods
    expected_lists = {('AM', '2'), ('AM', '3'), ('AM', 2, '3.1'), ('AM', 2, '3.2'), ('AM', 2, '3.3'), ('AM', 2, '3.4'), ('AE', '5'), ('AE', 1, '2.2'), ('CTV', '2'), ('CTV', 1, '1.1'), ('CTV', 1, '3.1')}
    actual_lists = {tuple(e['localizador']) for e in EVENTS if e['tipo'] == 'descriptores'}
    assert actual_lists == expected_lists
    result = {'recuentos': counts, 'mapas': verify_maps(pdf, documents), 'normalizaciones': EVENTS, 'erroresEsquema': 0, 'diferenciasCobertura': 0}
    if args.report:
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: sum(c[k] for c in counts) for k in counts[0] if k != 'materia'}, ensure_ascii=False))
    print(json.dumps(result['mapas'], ensure_ascii=False))


if __name__ == '__main__':
    main()
