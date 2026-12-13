"""Coteja con Poppler los veinte capítulos finales de Bachillerato de Castilla y León."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

from es_cl_final_audit import published_final

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ID = 'es-cl-bachillerato-decreto-40-2022'
spec = importlib.util.spec_from_file_location('cl_bach_audit_second', ROOT / 'scripts/audit-es-cl-bachillerato-20.py')
second = importlib.util.module_from_spec(spec); sys.modules[spec.name] = second; spec.loader.exec_module(second)
base = second.base
VALID = base.VALID
AREAS = (
    ('historia-del-arte', 'HA', 8, (2,), ((12, 56),)),
    ('historia-del-mundo-contemporaneo', 'HMC', 8, (1,), ((18, 50),)),
    ('latin', 'LAT', 5, (1, 2), ((24, 58), (23, 51))),
    ('lengua-castellana-y-literatura', 'LCL', 10, (1, 2), ((37, 54), (24, 53))),
    ('lenguaje-y-practica-musical', 'LPM', 5, (1,), ((21, 23),)),
    ('literatura-dramatica', 'LD', 5, (2,), ((10, 30),)),
    ('literatura-universal', 'LU', 5, (1,), ((12, 27),)),
    ('matematicas', 'MAT', 9, (1, 2), ((18, 48), (18, 46))),
    ('matematicas-aplicadas-a-las-ciencias-sociales', 'MACS', 9, (1, 2), ((18, 40), (17, 36))),
    ('matematicas-generales', 'MG', 9, (1,), ((18, 36),)),
    ('movimientos-culturales-y-artisticos', 'MCA', 5, (2,), ((15, 28),)),
    ('lengua-extranjera', 'LE', 6, (1, 2), ((18, 95), (20, 95))),
    ('proyectos-artisticos', 'PA', 5, (1,), ((16, 12),)),
    ('psicologia', 'PSI', 6, (2,), ((22, 51),)),
    ('quimica', 'QUI', 6, (2,), ((19, 42),)),
    ('segunda-lengua-extranjera', 'SLE', 6, (1, 2), ((18, 90), (20, 95))),
    ('tecnicas-de-expresion-grafico-plastica', 'TEGP', 5, (2,), ((19, 38),)),
    ('tecnologias-de-la-informacion-y-la-comunicacion', 'TIC', 3, (1, 2), ((8, 8), (9, 12))),
    ('tecnologia-e-ingenieria', 'TI', 6, (1, 2), ((20, 21), (16, 18))),
    ('volumen', 'VOL', 4, (1,), ((14, 32),)),
)
EVENTS = []


def normalized(raw, where):
    tokens = re.findall(r'[A-Z]+\d+(?:\.\d+)?', raw)
    assert re.fullmatch(r'[,.;y]*', re.sub(r'[A-Z]+\d+(?:\.\d+)?', '', raw)), (where, raw)
    aliases = {'CPSSA5': 'CPSAA5', 'CEC1': 'CCEC1', 'CCE3.1': 'CCEC3.1', 'CCCL5': 'CCL5', 'CPSAAA4': 'CPSAA4'}
    if where[0] == 'LU': aliases['CPSAA1'] = 'CPSAA1.1'
    if where[0] == 'LE' and len(where) == 2 and where[1] in {'3', '4', '6'}:
        assert 'CPSAA1' in tokens; tokens.remove('CPSAA1')
    if tuple(where) == ('PA', 1, '3.3'):
        assert tokens == ['CPSAA4.2']; return []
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
    if re.sub(r'(?<=\d)y(?=[A-Z])', ',', raw.rstrip('.,')) != ','.join(values):
        EVENTS.append({'tipo': 'descriptores', 'localizador': where, 'publicado': raw, 'normalizado': values})


def text(source, value, code, identifier):
    if (code, identifier) == ('LPM', 'LPM.1.A.08'): value = value.replace('urbanas.', 'urbanas-')
    if (code, identifier) == ('LD', 'LD.2.A.5.08'): value = value.replace('continuación).', 'continuación.')
    if (code, identifier) == ('PSI', 'cri-2-4-2'): value = value.replace('y el concepto de CI.', 'y el concepto de')
    value = published_final(value, 'bachillerato', code, identifier)
    wanted = base.compact(value)
    if source.text[source.position:source.position + len(wanted)] == wanted: source.take(value)
    else:
        assert value.endswith('.') and source.text[source.position:source.position + len(wanted) - 1] == wanted[:-1], (code, identifier, wanted, source.text[source.position:source.position + len(wanted) + 60])
        source.take(value[:-1]); EVENTS.append({'tipo': 'punto-final', 'materia': code, 'id': identifier})


def verify(doc, source, expected, courses, counts):
    code = doc['materia']['codigo']; start_area = source.position
    source.take(doc['materia']['nombre']['es'].upper())
    for paragraph in doc['introduccion']['es']:
        if code == 'LU': paragraph = paragraph.replace('otros modelos', 'otros.modelos')
        if code == 'PA': paragraph = paragraph.replace('su papel dentro de la sociedad', 'su papel dentro la sociedad').replace('sea capaz de', 'sea de capaz de')
        source.take(paragraph)
    source.prefix(r'(?:Currículodelamateria|CURRÍCULODELAMATERIA)'); source.period(); source.prefix(r'Competencias[Ee]specíficas')
    assert len(doc['competenciasEspecificas']) == expected
    ids = []; origins = references = criteria_count = contents_count = grammar_count = 0

    def origin(item, start):
        nonlocal origins
        assert item['procedencia'] == {'fuenteRef': SOURCE_ID, 'paginas': source.pages_since(start)}, (code, item['id'], item['procedencia'], source.pages_since(start))
        origins += 1

    for ce in doc['competenciasEspecificas']:
        start = source.position; ids.append(ce['id'])
        source.take(ce['codigoOficial'] + '. ' + ce['enunciado']['es'])
        for paragraph in ce.get('descripcion', {}).get('es', []): source.take(paragraph)
        source.prefix(r'Estacompetencia(?:específica)?se(?:conecta|relaciona)conlossiguientes(?:descriptores(?:operativos)?)?:')
        refs(source, ce['descriptoresOperativosRefs'], [code, ce['codigoOficial']]); references += len(ce['descriptoresOperativosRefs']); origin(ce, start)
    assert [d['curso'] for d in doc['desarrollos']] == list(courses)

    def item(content, source_start=None, bullet=True):
        nonlocal contents_count
        start = source.position if source_start is None else source_start
        if bullet: source.take('-')
        text(source, content['texto']['es'], code, content['id']); assert content['codigoOficial'] is None
        ids.append(content['id']); origin(content, start); contents_count += 1

    def part(node):
        start = source.position
        source.take(node['codigo']); source.period()
        children = node.get('apartados')
        if children:
            source.take(node['nombre']['es']); source.prefix(r'[.:]?')
            for child in children: part(child)
            return
        entries = node['saberes']
        if len(entries) == 1 and entries[0].get('numeracionFuente') == node['codigo']:
            assert base.compact(entries[0]['texto']['es']).rstrip('.') == base.compact(node['nombre']['es']).rstrip('.')
            item(entries[0], start, False); return
        name_start = source.position
        source.take(node['nombre']['es']); source.prefix(r'[.:]?')
        if source.text[source.position:source.position + 1] != '-':
            assert len(entries) == 1, (code, node['codigo'], source.text[source.position:source.position + 100])
            item(entries[0], name_start, False)
        else:
            for entry in entries: item(entry)

    for dev, (criteria_expected, contents_expected) in zip(doc['desarrollos'], counts):
        course = dev['curso']
        if len(courses) == 2:
            if code in {'MAT', 'MACS'} or (code == 'TIC' and course == 2): source.take('PRIMER CURSO' if course == 1 else 'SEGUNDO CURSO')
            else: source.take(doc['materia']['nombre']['es'] + ('' if code == 'TIC' and course == 1 else ' I' if course == 1 else ' II'))
        source.take('Criterios de evaluación'); previous = None
        for criterion in dev['criteriosEvaluacion']:
            number = criterion['codigoOficial'].split('.')[0]
            if number != previous:
                source.prefix(r'Competenciaespec[ií]fica' + number); source.period(); previous = number
                if code == 'MACS' and course == 2 and number == '1': source.take('Competencia específica 1')
            start = source.position; source.take(criterion['codigoOficial']); source.period()
            text(source, criterion['texto']['es'], code, criterion['id']); source.take('(')
            refs(source, criterion['descriptoresOperativosRefs'], [code, course, criterion['codigoOficial']], True); source.take(')'); source.period()
            assert criterion['competenciaEspecificaRef'] == 'ce-' + number and not criterion['saberesBasicosRefs'] and criterion['competenciaEspecificaRef'] in ids
            ids.append(criterion['id']); origin(criterion, start); references += len(criterion['descriptoresOperativosRefs'])
        assert len(dev['criteriosEvaluacion']) == criteria_expected; criteria_count += criteria_expected
        source.take('Contenidos'); before_count = contents_count
        for block in dev['bloquesSaberes']:
            if code in {'LE', 'SLE'} and block['codigo'] == 'D':
                source.take(block['nombre']['es'])
                assert [p['codigo'] for p in block['apartados']] == ['de', 'fr', 'en', 'it', 'pt']
                for language in block['apartados']:
                    assert len(language['saberes']) == (12 if code == 'SLE' and course == 1 else 13)
                    source.take(language['nombre']['es'])
                    for entry in language['saberes']: item(entry, bullet=False); grammar_count += 1
                continue
            source.take(block['codigo']); source.prefix(r'[.:]?'); source.take(block['nombre']['es']); source.period()
            if 'apartados' in block:
                for node in block['apartados']: part(node)
            else:
                for entry in block['saberes']: item(entry)
        assert contents_count - before_count == contents_expected, (code, course, contents_count - before_count, contents_expected)
    assert len(ids) == len(set(ids))
    pages = source.pages_since(start_area); assert doc['fuentes'][0]['paginasMateria'] == {'desde': pages[0], 'hasta': pages[-1]}, (code, pages[-2:])
    return {'materia': code, 'competencias': expected, 'desarrollos': len(courses), 'criterios': criteria_count, 'contenidos': contents_count, 'procedencias': origins, 'referenciasDescriptor': references, 'contenidosGramaticales': grammar_count}


def verify_maps(pdf, documents):
    differences = []; rows = marks = 0
    # El anexo IV invierte el orden de TI y TIC respecto al anexo III.
    pages = {doc['materia']['codigo']: page for page, doc in zip(range(785, 805), documents)}
    pages.update(TI=802, TIC=803)
    for doc in documents:
        page = pages[doc['materia']['codigo']]
        title = second.body(base.base.raw_pages(pdf, page, page)[0]).split('CCL')[0]
        assert base.compact(doc['materia']['nombre']['es']).casefold() in base.compact(title).casefold(), (page, title)
        words = base.base.bbox_words(pdf, page)
        columns = sorted((x, word) for word, x, y, top in words if word in VALID); assert len(columns) == 38, (page, len(columns))
        row_numbers = sorted((y, word) for word, x, y, top in words if word.isdigit() and 1 <= int(word) <= 10 and 100 < x < columns[0][0]); assert len(row_numbers) == len(doc['competenciasEspecificas']), (page, row_numbers)
        assigned = 0
        for (row_y, number), ce in zip(row_numbers, doc['competenciasEspecificas']):
            assert number == ce['codigoOficial']
            ticks = [(x, y) for t, x, y, top in words if t in {'\uf0fc', '✓', '✔'} and abs(y - row_y) < 10]
            descriptors = []
            for x, y in ticks:
                col_x, descriptor = min(columns, key=lambda c: abs(c[0] - x)); assert abs(x - col_x) < 7; descriptors.append(descriptor)
            assert len(descriptors) == len(set(descriptors))
            descriptors.sort(key=lambda descriptor: next(x for x, c in columns if c == descriptor))
            if set(descriptors) != set(ce['descriptoresOperativosRefs']): differences.append({'materia': doc['materia']['codigo'], 'competencia': number, 'paginaMapa': page, 'mapa': descriptors, 'narrativa': ce['descriptoresOperativosRefs']})
            assigned += len(ticks); rows += 1
        assert assigned == sum(t in {'\uf0fc', '✓', '✔'} for t, x, y, top in words), (page, 'marcas sin asignar'); marks += assigned
    expected = {
        ('LPM', '5', 789): ({'CC1', 'CC3'}, set()),
        ('LE', '1', 796): ({'CPSAA5', 'CE1', 'CCEC2'}, set()),
        ('LE', '2', 796): ({'CPSAA5'}, set()),
        ('LE', '3', 796): ({'CD2'}, set()),
        ('LE', '5', 796): ({'CCL4', 'CCL5', 'CC2', 'CC3', 'CCEC1', 'CCEC2'}, set()),
        ('LE', '6', 796): ({'CP2', 'CC2', 'CCEC2'}, set()),
        ('PSI', '4', 798): (set(), {'CPSAA4', 'CPSAA5'}),
        ('TEGP', '4', 801): ({'CCEC3.1'}, set()),
        ('TEGP', '5', 801): (set(), {'CCL1', 'CP2', 'CPSAA2', 'CPSAA4', 'CC3', 'CE1'}),
        ('VOL', '3', 804): ({'STEM3', 'CPSAA4'}, set()),
        ('VOL', '4', 804): ({'CPSAA5'}, {'CC4'}),
    }
    actual = {(d['materia'], d['competencia'], d['paginaMapa']): (set(d['narrativa']) - set(d['mapa']), set(d['mapa']) - set(d['narrativa'])) for d in differences}
    assert actual == expected, actual
    assert (rows, marks) == (125, 1244), (rows, marks)
    return {'filas': rows, 'marcas': marks, 'discrepancias': differences}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--packages', type=Path); parser.add_argument('--report', type=Path); args = parser.parse_args()
    if args.packages: sys.path.insert(0, str(args.packages.resolve()))
    import jsonschema
    catalog = json.loads((ROOT / 'sources/es-cl/normativa/catalogo.json').read_text(encoding='utf-8')); src = next(s for s in catalog['documentos'] if s['id'] == SOURCE_ID)
    pdf = ROOT / 'sources/es-cl/normativa' / src['archivo']; assert hashlib.sha256(pdf.read_bytes()).hexdigest() == src['sha256']
    source = base.base.Source([second.body(p).replace('\uf0b7', '•') for p in base.base.raw_pages(pdf, 428, 756)], first=428)
    validator = jsonschema.Draft202012Validator(json.loads((ROOT / 'schemas/materia.schema.json').read_text(encoding='utf-8')), format_checker=jsonschema.FormatChecker())
    documents = []; counts = []
    for slug, code, expected, courses, count in AREAS:
        doc = json.loads((ROOT / 'data/es-cl/bachillerato/materias' / (slug + '.json')).read_text(encoding='utf-8')); validator.validate(doc)
        assert doc['revision']['estado'] == 'revisado' and doc['revision']['fuenteComprobada']
        counts.append(verify(doc, source, expected, courses, count)); documents.append(doc); print(json.dumps(counts[-1], ensure_ascii=False))
    assert source.position == len(source.text), source.text[source.position:source.position + 200]
    expected_periods = {'LCL': 2, 'LPM': 2, 'LD': 1, 'LU': 12, 'MACS': 1, 'MCA': 15, 'PA': 16, 'PSI': 1, 'SLE': 1, 'TEGP': 1, 'TI': 2, 'VOL': 1}
    actual_periods = {code: sum(e['tipo'] == 'punto-final' and e.get('materia') == code for e in EVENTS) for code in expected_periods}
    assert actual_periods == expected_periods and sum(e['tipo'] == 'punto-final' for e in EVENTS) == 55
    assert sum(e['tipo'] == 'descriptores' for e in EVENTS) == 27
    result = {'recuentos': counts, 'mapas': verify_maps(pdf, documents), 'normalizaciones': EVENTS, 'erroresEsquema': 0, 'diferenciasCobertura': 0}
    if args.report: args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: sum(c[k] for c in counts) for k in counts[0] if k != 'materia'}, ensure_ascii=False)); print(json.dumps(result['mapas'], ensure_ascii=False))


if __name__ == '__main__': main()
