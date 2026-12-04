"""Coteja con Poppler los veinte capítulos de la segunda tanda de Bachillerato de Castilla y León."""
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
spec = importlib.util.spec_from_file_location('cl_bach_audit_first', ROOT / 'scripts/audit-es-cl-bachillerato.py')
base = importlib.util.module_from_spec(spec); sys.modules[spec.name] = base; spec.loader.exec_module(base)
VALID = base.VALID
AREAS = (
    ('cultura-cientifica', 'CC', 5, (1,), ((13, 38),)),
    ('dibujo-artistico', 'DA', 9, (1, 2), ((26, 36), (25, 37))),
    ('dibujo-tecnico', 'DT', 5, (1, 2), ((17, 28), (17, 16))),
    ('dibujo-tecnico-aplicado-a-las-artes-plasticas-y-al-diseno', 'DTAAPD', 5, (1, 2), ((20, 36), (12, 19))),
    ('diseno', 'DIS', 6, (2,), ((15, 39),)),
    ('economia', 'ECO', 6, (1,), ((14, 24),)),
    ('economia-emprendimiento-y-actividad-empresarial', 'EEAE', 6, (1,), ((11, 25),)),
    ('educacion-fisica', 'EF', 5, (1,), ((20, 32),)),
    ('empresa-y-diseno-de-modelos-de-negocio', 'EDMN', 5, (2,), ((16, 25),)),
    ('filosofia', 'FIL', 10, (1,), ((17, 36),)),
    ('fisica', 'FIS', 6, (2,), ((15, 30),)),
    ('fisica-y-quimica', 'FYQ', 6, (1,), ((17, 22),)),
    ('fundamentos-artisticos', 'FA', 7, (2,), ((21, 32),)),
    ('fundamentos-de-administracion-y-gestion', 'FAG', 6, (2,), ((24, 25),)),
    ('geografia', 'GEO', 7, (2,), ((13, 15),)),
    ('geologia-y-ciencias-ambientales', 'GCA', 6, (2,), ((17, 47),)),
    ('griego', 'GR', 5, (1, 2), ((20, 54), (20, 47))),
    ('historia-de-espana', 'HE', 8, (2,), ((17, 45),)),
    ('historia-de-la-filosofia', 'HF', 7, (2,), ((13, 33),)),
    ('historia-de-la-musica-y-de-la-danza', 'HMD', 5, (2,), ((20, 15),)),
)
EVENTS = []


def body(page):
    rows = [line for line in page.splitlines() if not re.match(r'^\s*(?:Boletín Oficial de Castilla y León|Núm\. 190\s|CV: BOCYL-D-30092022-4)', line)]
    return base.compact(re.sub(r'(?m)^\s*[-−–‐]\s*', '- ', '\n'.join(rows)))


def normalized(raw, where):
    tokens = re.findall(r'[A-Z]+\d+(?:\.\d+)?|\bCD\b', raw)
    aliases = {'CPSA1.1': 'CPSAA1.1', 'CEC1': 'CCEC1', 'CCCL3': 'CCL3'}
    if tuple(where) == ('GEO', 2, '1.1'): aliases['CPSAA1'] = 'CPSAA1.2'
    if tuple(where) == ('GEO', 2, '3.1'): aliases['CPSAA3'] = 'CPSAA3.1'
    if tuple(where) == ('GR', 1, '4.4'): aliases['CD'] = 'CD1'
    assert re.fullmatch(r'[,.;y]*', re.sub(r'[A-Z]+\d+(?:\.\d+)?|\bCD\b', '', raw)), (where, raw)
    return list(dict.fromkeys(aliases.get(token, token) for token in tokens))


def refs(source, values, where, criterion=False):
    if criterion:
        match = re.match(r'([^()]*)\)', source.text[source.position:]); assert match, where
        raw = match[1]
    else:
        match = re.match(r'(?:[A-Z]+\d+(?:\.\d+)?[,.]*|y)+', source.text[source.position:]); assert match, where
        raw = match[0]; following = str(int(where[1]) + 1) + '.'
        if raw.endswith(following):
            candidate = raw[:-len(following)]
            if normalized(candidate, where) == values: raw = candidate
    assert normalized(raw, where) == values and set(values) <= VALID, (where, raw, values, normalized(raw, where))
    assert len(values) == len(set(values))
    source.take(raw)
    comparison = re.sub(r'(?<=\d)y(?=[A-Z])', ',', raw.rstrip('.,'))
    if comparison != ','.join(values): EVENTS.append({'tipo': 'descriptores', 'localizador': where, 'publicado': raw, 'normalizado': values})


def text(source, value, code, identifier):
    if (code, identifier) == ('GEO', 'GEO.2.C.02'): value = value.replace('La problemática de Castilla y León.', 'La: La problemática de Castilla y León.')
    wanted = base.compact(value)
    if source.text[source.position:source.position + len(wanted)] == wanted: source.take(value)
    else:
        assert value.endswith('.') and source.text[source.position:source.position + len(wanted) - 1] == wanted[:-1], (code, identifier, wanted, source.text[source.position:source.position + len(wanted) + 60])
        source.take(value[:-1]); EVENTS.append({'tipo': 'punto-final', 'materia': code, 'id': identifier})


def verify(doc, source, expected, courses, counts):
    code = doc['materia']['codigo']; start_area = source.position
    source.take(doc['materia']['nombre']['es'].upper())
    for paragraph in doc['introduccion']['es']:
        if code == 'DT': paragraph = paragraph.replace('la realidad más cercana al alumnado', 'la realidad más cercana alumnado')
        if code == 'HE': paragraph = paragraph.replace('materias de esta etapa.', 'materias de esta etapa., dando continuidad y coherencia a estas materias.')
        source.take(paragraph)
    source.prefix(r'(?:Currículodelamateria|CURRÍCULODELAMATERIA)'); source.period()
    if code == 'GR': source.take('Griego I')
    source.prefix(r'Competencias[Ee]specíficas')
    assert len(doc['competenciasEspecificas']) == expected
    ids = []; origins = references = criteria_count = contents_count = 0

    def origin(item, start):
        nonlocal origins
        assert item['procedencia'] == {'fuenteRef': SOURCE_ID, 'paginas': source.pages_since(start)}, (code, item['id'], item['procedencia'], source.pages_since(start))
        origins += 1

    def ce_refs(ce):
        source.prefix(r'Estacompetencia(?:específica)?se(?:conecta|relaciona)conlossiguientes(?:descriptores(?:operativos)?)?:')
        refs(source, ce['descriptoresOperativosRefs'], [code, ce['codigoOficial']])

    for ce in doc['competenciasEspecificas']:
        start = source.position; ids.append(ce['id'])
        source.take(ce['codigoOficial'] + '. ' + ce['enunciado']['es'])
        if code == 'GEO': ce_refs(ce)
        for paragraph in ce['descripcion']['es']: source.take(paragraph)
        if code != 'GEO': ce_refs(ce)
        references += len(ce['descriptoresOperativosRefs']); origin(ce, start)
    assert [d['curso'] for d in doc['desarrollos']] == list(courses)
    for dev, (criteria_expected, contents_expected) in zip(doc['desarrollos'], counts):
        course = dev['curso']
        if len(courses) == 2 and not (code == 'GR' and course == 1): source.take(doc['materia']['nombre']['es'] + (' I' if course == 1 else ' II'))
        source.take('Criterios de evaluación'); previous = None
        for criterion in dev['criteriosEvaluacion']:
            number = criterion['codigoOficial'].split('.')[0]
            if number != previous:
                source.prefix(r'Competenciaespec[ií]fica' + number); source.period(); previous = number
            start = source.position
            source.take(criterion['codigoOficial']); source.period(); text(source, criterion['texto']['es'], code, criterion['id'])
            if (code, course, criterion['codigoOficial']) in {('DT', 1, '5.2'), ('DTAAPD', 1, '2.3')}:
                assert source.text[source.position:].startswith('STEM'), (code, criterion['id'])
                EVENTS.append({'tipo': 'parentesis', 'materia': code, 'id': criterion['id']})
            else: source.take('(')
            refs(source, criterion['descriptoresOperativosRefs'], [code, course, criterion['codigoOficial']], True)
            source.take(')'); source.period()
            assert criterion['competenciaEspecificaRef'] == 'ce-' + number and not criterion['saberesBasicosRefs'] and criterion['competenciaEspecificaRef'] in ids
            ids.append(criterion['id']); origin(criterion, start); references += len(criterion['descriptoresOperativosRefs'])
        assert len(dev['criteriosEvaluacion']) == criteria_expected
        criteria_count += criteria_expected
        source.take('Contenidos'); count = 0
        for block in dev['bloquesSaberes']:
            source.take(block['codigo']); source.prefix(r'[.:]?'); source.take(block['nombre']['es']); source.period()
            for part in block.get('apartados', [block]):
                if part is not block: source.take(part['codigo']); source.period(); source.take(part['nombre']['es']); source.period()
                for content in part['saberes']:
                    start = source.position; source.take('-'); text(source, content['texto']['es'], code, content['id'])
                    assert content['codigoOficial'] is None
                    ids.append(content['id']); origin(content, start); count += 1
        assert count == contents_expected, (code, course, count, contents_expected)
        contents_count += count
    # Una viñeta vacía queda al final de GCA, antes de Griego, en la 369.
    if code == 'GCA': source.prefix(r'-')
    assert len(ids) == len(set(ids))
    pages = source.pages_since(start_area); assert doc['fuentes'][0]['paginasMateria'] == {'desde': pages[0], 'hasta': pages[-1]}, (code, doc['fuentes'][0]['paginasMateria'], pages[-2:])
    return {'materia': code, 'competencias': expected, 'desarrollos': len(courses), 'criterios': criteria_count, 'contenidos': contents_count, 'procedencias': origins, 'referenciasDescriptor': references}


def verify_maps(pdf, documents):
    differences = []; rows = marks = 0
    for page, doc in zip(range(765, 785), documents):
        words = base.base.bbox_words(pdf, page)
        published_title = 'Dibujo Técnico Aplicado a las Artes Plásticas' if doc['materia']['codigo'] == 'DTAAPD' else doc['materia']['nombre']['es']
        name = base.compact(published_title).casefold()
        title_lines = [''.join(t for t, x, y, top in sorted(words, key=lambda w: w[1]) if abs(top - candidate_top) < 1).casefold() for t, x, y, candidate_top in words if t.casefold() == doc['materia']['nombre']['es'].split()[0].casefold()]
        assert name in title_lines, (page, doc['materia']['nombre']['es'], title_lines)
        columns = sorted((x, word) for word, x, y, top in words if word in VALID); assert len(columns) == 38, (page, len(columns))
        row_numbers = sorted((y, word) for word, x, y, top in words if word.isdigit() and 1 <= int(word) <= 10 and 100 < x < columns[0][0])
        assert len(row_numbers) == len(doc['competenciasEspecificas']), (page, row_numbers)
        assigned = 0
        for (row_y, number), ce in zip(row_numbers, doc['competenciasEspecificas']):
            assert number == ce['codigoOficial']
            ticks = [(x, y) for t, x, y, top in words if t in {'\uf0fc', '✓', '✔'} and abs(y - row_y) < 10]
            descriptors = []
            for x, y in ticks:
                col_x, descriptor = min(columns, key=lambda c: abs(c[0] - x)); assert abs(x - col_x) < 7, (page, x, col_x)
                descriptors.append(descriptor)
            assert len(descriptors) == len(set(descriptors))
            descriptors.sort(key=lambda descriptor: next(x for x, c in columns if c == descriptor))
            if set(descriptors) != set(ce['descriptoresOperativosRefs']): differences.append({'materia': doc['materia']['codigo'], 'competencia': number, 'paginaMapa': page, 'mapa': descriptors, 'narrativa': ce['descriptoresOperativosRefs']})
            assigned += len(ticks); rows += 1
        assert assigned == sum(t in {'\uf0fc', '✓', '✔'} for t, x, y, top in words), (page, 'marcas sin asignar')
        marks += assigned
    assert rows == 125 and marks == 1135
    assert {(d['materia'], d['competencia'], d['paginaMapa']) for d in differences} == {('FIL', '1', 774), ('FIL', '2', 774)}
    for difference in differences:
        extra_map = set(difference['mapa']) - set(difference['narrativa'])
        extra_list = set(difference['narrativa']) - set(difference['mapa'])
        assert (extra_map, extra_list) == (({'CP2'}, set()) if difference['competencia'] == '1' else (set(), {'CP2'}))
    return {'filas': rows, 'marcas': marks, 'discrepancias': differences}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--packages', type=Path); parser.add_argument('--report', type=Path); args = parser.parse_args()
    if args.packages: sys.path.insert(0, str(args.packages.resolve()))
    import jsonschema
    catalog = json.loads((ROOT / 'sources/es-cl/normativa/catalogo.json').read_text(encoding='utf-8')); src = next(s for s in catalog['documentos'] if s['id'] == SOURCE_ID)
    pdf = ROOT / 'sources/es-cl/normativa' / src['archivo']; assert hashlib.sha256(pdf.read_bytes()).hexdigest() == src['sha256']
    source = base.base.Source([body(p) for p in base.base.raw_pages(pdf, 167, 427)], first=167)
    validator = jsonschema.Draft202012Validator(json.loads((ROOT / 'schemas/materia.schema.json').read_text(encoding='utf-8')), format_checker=jsonschema.FormatChecker())
    documents = []; counts = []
    for slug, code, expected, courses, count in AREAS:
        doc = json.loads((ROOT / 'data/es-cl/bachillerato/materias' / (slug + '.json')).read_text(encoding='utf-8')); validator.validate(doc)
        assert doc['revision']['estado'] == 'revisado' and doc['revision']['fuenteComprobada']
        counts.append(verify(doc, source, expected, courses, count)); documents.append(doc); print(json.dumps(counts[-1], ensure_ascii=False))
    assert source.position == len(source.text), source.text[source.position:source.position + 200]
    result = {'recuentos': counts, 'mapas': verify_maps(pdf, documents), 'normalizaciones': EVENTS, 'erroresEsquema': 0, 'diferenciasCobertura': 0}
    if args.report: args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: sum(c[k] for c in counts) for k in counts[0] if k != 'materia'}, ensure_ascii=False)); print(json.dumps(result['mapas'], ensure_ascii=False))


if __name__ == '__main__': main()
