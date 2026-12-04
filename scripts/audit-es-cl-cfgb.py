"""Coteja CFGB de Castilla y León con Poppler, incluidos los mapas de CE y criterios.

No importa el extractor. Comprueba el texto completo y todas las procedencias.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

import fitz

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ID = 'es-cl-cfgb-orden-edu-1285-2024'
spec = importlib.util.spec_from_file_location('cl_cfgb_audit_base', ROOT / 'scripts/audit-es-cl-eso.py')
base = importlib.util.module_from_spec(spec); sys.modules[spec.name] = base; spec.loader.exec_module(base)
spec = importlib.util.spec_from_file_location('cl_cfgb_map_words', ROOT / 'scripts/audit-es-cl-eso-mapas.py')
maps = importlib.util.module_from_spec(spec); sys.modules[spec.name] = maps; spec.loader.exec_module(maps)
EVENTS = []


def published(value, code, identifier=None, field='texto'):
    reversions = {
        ('CA', None, 'introduccion'): [('en segundo lugar, contribuir al desarrollo', 'en segundo lugar, contribuye al desarrollo'), ('con los que estas se vinculan directamente', 'con las que estos se vinculan directamente'), ('interpretación de los datos', 'interpretación delos datos'), ('dada la especificidad', 'dado la especificidad'), ('El bloque formativo Formación física contiene', 'El bloque formativo Formación física, contiene'), ('contextos funcionales de práctica física', 'contextos funciones de práctica física')],
        ('CCS', 'ce-6', 'descripcion'): [('desde una lectura', 'desde un lectura')],
        ('CCS', 'cri-1-2-2', 'texto'): [('cambio climático', 'cambio el climático')],
        ('CCS', 'cri-2-2-2', 'texto'): [('cambio climático', 'cambio el climático')],
        ('CCS', 'cri-1-3-2', 'texto'): [('algún modelo de organización social y política que se ha ido gestando', 'algún modelo de organización social y política que se han ido gestando')],
        ('CCS', 'cri-1-5-3', 'texto'): [('cohesionado y con precisión', 'cohesionado y, con precisión')],
        ('CCS', 'cri-2-8-1', 'texto'): [('utilizando y seleccionando', 'utilizando, seleccionando')],
        ('CCS', 'CCS.1.A.12', 'texto'): [('conservación del patrimonio', 'conservación, del patrimonio')],
        ('CCS', 'CCS.2.A.06', 'texto'): [('conservación del patrimonio', 'conservación, del patrimonio')],
        ('CCS', 'CCS.1.C.02', 'texto'): [('planificación y ejecución', 'planificación, y ejecución')],
        ('CCS', 'CCS.2.B.2.02', 'texto'): [('expositivas y argumentativas', 'expositivas y argumentativa')],
        ('CA', 'ce-1', 'enunciado'): [('leyes y teorías científicas', 'leyes y teoría científicas')],
        ('CA', 'ce-2', 'descripcion'): [('El razonamiento y la resolución de problemas se consideran destrezas esenciales', 'El razonamiento y la resolución de problemas se considera una destreza esencial')],
        ('CA', 'ce-3', 'enunciado'): [('metodologías científicas.', 'metodologías científicas..')],
        ('CA', 'ce-9', 'descripcion'): [('El buen uso de la tecnología debe ser aliado', 'El buen uso de la tecnología debe ser aliada')],
        ('CA', 'CA.2.I.02', 'texto'): [('Castilla y León', 'Casilla y León')],
    }
    for normalized, original in reversions.get((code, identifier, field), []): value = value.replace(normalized, original)
    return value


def body(page):
    rows = [line for line in page.splitlines() if not re.match(r'^\s*(?:Boletín Oficial de Castilla y León|Núm\. 234|CV: BOCYL-D-02122024-1)', line)]
    return base.compact(re.sub(r'(?m)^\s*[–−-]\s+', '-', '\n'.join(rows)))


def verify(doc, source):
    code = doc['materia']['codigo']; start_area = source.position
    origins = references = criteria_count = contents_count = 0
    ids = []

    def origin(item, start):
        nonlocal origins
        expected = {'fuenteRef': SOURCE_ID, 'paginas': source.pages_since(start)}
        assert item['procedencia'] == expected, (code, item['id'], item['procedencia'], expected)
        origins += 1

    def text(item):
        value = published(item['texto']['es'], code, item['id']); wanted = base.compact(value)
        if source.text[source.position:source.position + len(wanted)] == wanted: source.take(value)
        else:
            assert value.endswith('.') and source.text[source.position:source.position + len(wanted) - 1] == wanted[:-1], (code, item['id'], wanted, source.text[source.position:source.position + 100])
            source.take(value[:-1]); EVENTS.append({'tipo': 'punto-final', 'materia': code, 'id': item['id']})

    def descriptors(values):
        nonlocal references
        assert set(values) <= base.VALID_DESCRIPTORS and len(values) == len(set(values))
        source.take(','.join(values)); source.period(); references += len(values)

    def competencies(values):
        for ce in values:
            start = source.position; ids.append(ce['id'])
            assert ce['id'] == 'ce-' + ce['codigoOficial']
            source.take(ce['codigoOficial'] + '. ' + published(ce['enunciado']['es'], code, ce['id'], 'enunciado'))
            for paragraph in ce['descripcion']['es']: source.take(published(paragraph, code, ce['id'], 'descripcion'))
            source.take('Esta competencia específica se conecta con los siguientes descriptores del Perfil de salida:')
            descriptors(ce['descriptoresOperativosRefs']); origin(ce, start)

    def development(dev, physical=False, first=False):
        nonlocal criteria_count, contents_count
        course = dev['curso']
        if not (code == 'CA' and first and not physical):
            source.take('PRIMER CURSO' if course == 1 else 'SEGUNDO CURSO')
            source.take('Criterios de evaluación bloque formativo Formación física' if physical else 'Criterios de evaluación')
        previous = None
        selected = [c for c in dev['criteriosEvaluacion'] if (int(c['codigoOficial'].split('.')[0]) >= 9) == physical]
        for c in selected:
            number = c['codigoOficial'].split('.')[0]
            if number != previous: source.take('Competencia específica ' + number + '.'); previous = number
            start = source.position; source.take(c['codigoOficial']); source.period(); text(c)
            source.take('('); descriptors(c['descriptoresOperativosRefs']); source.take(')'); source.period()
            assert c['competenciaEspecificaRef'] == 'ce-' + number and not c['saberesBasicosRefs']
            assert c['competenciaEspecificaRef'] in ids
            ids.append(c['id']); origin(c, start); criteria_count += 1
        source.take('Contenidos')
        if physical and course == 1: source.take('Contenidos bloque formativo Formación física:')
        blocks = [b for b in dev['bloquesSaberes'] if (b.get('componente') == {'es': 'Formación física'}) == physical]
        for block in blocks:
            source.take(block['codigo']); source.period(); source.take(block['nombre']['es']); source.period()
            for part in block.get('apartados', [block]):
                if part is not block: source.take(part['codigo']); source.period(); source.take(part['nombre']['es']); source.period()
                for item in part['saberes']:
                    start = source.position; source.take('-'); text(item); origin(item, start)
                    assert item['codigoOficial'] is None
                    ids.append(item['id']); contents_count += 1

    source.take(doc['materia']['nombre']['es'].upper())
    for paragraph in doc['introduccion']['es']: source.take(published(paragraph, code, field='introduccion'))
    source.take('Currículo del ámbito. Competencias Específicas')
    ce = doc['competenciasEspecificas']
    assert [c['codigoOficial'] for c in ce] == [str(i) for i in range(1, 9 if code == 'CCS' else 11)]
    competencies(ce[:8])
    assert [d['curso'] for d in doc['desarrollos']] == [1, 2]
    for dev in doc['desarrollos']: development(dev, first=dev['curso'] == 1)
    if code == 'CA':
        source.take('Bloque formativo: Formación física Competencias Específicas del bloque formativo Formación física.')
        assert all(c.get('componente') == {'es': 'Formación física'} for c in ce[8:])
        competencies(ce[8:])
        for dev in doc['desarrollos']: development(dev, physical=True)
    assert len(ids) == len(set(ids))
    pages = source.pages_since(start_area)
    assert doc['fuentes'][0]['paginasMateria'] == {'desde': pages[0], 'hasta': pages[-1]}
    expected = (46, 108) if code == 'CCS' else (44, 111)
    assert (criteria_count, contents_count) == expected, (code, criteria_count, contents_count)
    return {'materia': code, 'competencias': len(ce), 'desarrollos': 2, 'criterios': criteria_count, 'contenidos': contents_count, 'procedencias': origins, 'referenciasDescriptor': references}


def grid_boundaries(drawings, columns):
    left, right = columns[0][0] - 4, columns[-1][0] + 4
    lines = []
    for drawing in drawings:
        for item in drawing['items']:
            if item[0] != 're': continue
            rect = item[1]
            if rect.height > 2 or rect.width < 2 or rect.x1 < left or rect.x0 > right: continue
            center = (rect.y0 + rect.y1) / 2
            group = next((g for g in lines if abs(g[0] - center) < .8), None)
            if group is None: group = [center, []]; lines.append(group)
            group[1].append((max(left, rect.x0), min(right, rect.x1)))
    boundaries = []
    for y, intervals in lines:
        end = left; coverage = 0
        for x0, x1 in sorted(intervals):
            if x1 > end:
                # Las uniones con los bordes verticales dejan huecos de 1,44 pt.
                if 0 < x0 - end < 2: coverage += x0 - end
                coverage += x1 - max(x0, end); end = x1
        if coverage >= (right - left) * .9: boundaries.append(y)
    return sorted(boundaries)


def read_tables(data, drawings, criteria=False, page=None):
    # Las cabeceras giradas comparten su centro vertical; la página 54 y
    # algunas hojas criteriales contienen dos matrices independientes.
    groups = []
    for text, x, y, top in data:
        if text not in base.VALID_DESCRIPTORS or x < 130: continue
        bottom = 2 * y - top
        group = next((g for g in groups if abs(g['center'] - y) < 1), None)
        if group is None: group = {'center': y, 'bottom': bottom, 'top': top, 'cols': []}; groups.append(group)
        group['top'] = min(group['top'], top); group['bottom'] = max(group['bottom'], bottom); group['cols'].append((x, text))
    groups.sort(key=lambda g: g['bottom']); output = []; count = 0
    for index, group in enumerate(groups):
        cols = sorted(group['cols'])
        incomplete = criteria and page == 58 and index == 1
        assert {c for x, c in cols} == base.VALID_DESCRIPTORS - ({'CCEC4'} if incomplete else set()), (page, index, cols)
        assert len(cols) == (33 if incomplete else 34)
        bottom = groups[index + 1]['top'] if index + 1 < len(groups) else 805
        table = [(t, x, y, top) for t, x, y, top in data if group['bottom'] < y < bottom]
        pattern = r'\d+\.\d+' if criteria else r'(?:[1-9]|10)'
        rows = sorted((y, t) for t, x, y, top in table if 60 < x < cols[0][0] and re.fullmatch(pattern, t))
        result = {label: [] for y, label in rows}; assert len(result) == len(rows) and rows
        boundaries = [y for y in grid_boundaries(drawings, cols) if group['bottom'] < y < bottom]
        bands = {}
        for row_y, label in rows:
            band = next(((a, b) for a, b in zip(boundaries, boundaries[1:]) if a < row_y < b), None)
            assert band and band not in bands, (page, label, row_y, boundaries)
            bands[band] = label
        for t, x, y, top in table:
            if t not in maps.TICKS: continue
            if incomplete:
                # La matriz publicada omite CCEC4; toda la zona CCEC está vacía.
                assert x < next(cx for cx, c in cols if c == 'CCEC1') - 7
            # La altura del texto del rótulo no siempre coincide con la marca.
            # Se asigna por los bordes de la celda, no por cercanía al número.
            label = next((label for (a, b), label in bands.items() if a < y < b), None)
            assert label is not None, (page, x, y, bands)
            col_x, descriptor = min(cols, key=lambda col: abs(col[0] - x))
            assert abs(col_x - x) < 7, (t, x, y, label, descriptor, col_x)
            assert descriptor not in result[label], (label, descriptor)
            result[label].append(descriptor); count += 1
        output.append({label: sorted(values, key=lambda descriptor: next(x for x, c in cols if c == descriptor)) for label, values in result.items()})
    assert count == sum(t in maps.TICKS for t, x, y, top in data), 'Marcas sin asignar'
    return output, count


def verify_maps(pdf, documents):
    differences = []; counts = {}; doc_by_code = {d['materia']['codigo']: d for d in documents}
    for kind in ('competencia', 'criterio'):
        rows_count = marks = 0
        plans = [('CCS', None, [53]), ('CA', None, [54])] if kind == 'competencia' else [('CCS', 1, [55, 56]), ('CA', 1, [57, 58]), ('CCS', 2, [59, 60]), ('CA', 2, [61, 62])]
        for code, course, pages in plans:
            collected = {}; page_by_row = {}
            for page in pages:
                data = maps.words(pdf, page)
                with fitz.open(pdf) as source_pdf: drawings = source_pdf[page - 1].get_drawings()
                tables, n = read_tables(data, drawings, kind == 'criterio', page); marks += n
                for table in tables:
                    assert not set(table) & set(collected), (page, 'Filas repetidas')
                    collected.update(table); page_by_row.update({k: page for k in table})
            doc = doc_by_code[code]
            values = doc['competenciasEspecificas'] if kind == 'competencia' else next(d for d in doc['desarrollos'] if d['curso'] == course)['criteriosEvaluacion']
            expected = {item['codigoOficial']: item['descriptoresOperativosRefs'] for item in values}
            assert set(collected) == set(expected), (code, course, set(collected) - set(expected), set(expected) - set(collected))
            for number, listed in expected.items():
                if set(collected[number]) != set(listed): differences.append({'materia': code, 'elemento': kind, 'curso': course, 'codigo': number, 'paginaMapa': page_by_row[number], 'mapa': collected[number], 'lista': listed})
            rows_count += len(collected)
        counts[kind] = {'filas': rows_count, 'marcas': marks}
    assert counts == {'competencia': {'filas': 18, 'marcas': 130}, 'criterio': {'filas': 90, 'marcas': 390}}, counts
    assert not differences, differences
    return {'recuentos': counts, 'discrepancias': differences, 'cabeceraIncompleta': {'pagina': 58, 'componente': 'Formación física', 'descriptorAusente': 'CCEC4', 'marcasEnZonaCCEC': 0}}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--packages', type=Path); parser.add_argument('--report', type=Path); args = parser.parse_args()
    if args.packages: sys.path.insert(0, str(args.packages.resolve()))
    import jsonschema
    catalog = json.loads((ROOT / 'sources/es-cl/normativa/catalogo.json').read_text(encoding='utf-8'))
    for key in (SOURCE_ID, 'es-cl-cfgb-orden-edu-391-2026'):
        src = next(s for s in catalog['documentos'] if s['id'] == key)
        assert hashlib.sha256((ROOT / 'sources/es-cl/normativa' / src['archivo']).read_bytes()).hexdigest() == src['sha256']
    src = next(s for s in catalog['documentos'] if s['id'] == SOURCE_ID); pdf = ROOT / 'sources/es-cl/normativa' / src['archivo']
    source = base.Source([body(p) for p in base.raw_pages(pdf, 12, 52)], first=12)
    source.take('ANEXO I.A ÁMBITOS DE COMUNICACIÓN Y CIENCIAS SOCIALES Y DE CIENCIAS APLICADAS DE LOS CICLOS FORMATIVOS DE GRADO BÁSICO')
    validator = jsonschema.Draft202012Validator(json.loads((ROOT / 'schemas/materia.schema.json').read_text(encoding='utf-8')), format_checker=jsonschema.FormatChecker())
    documents = []; counts = []
    for slug in ('comunicacion-y-ciencias-sociales', 'ciencias-aplicadas'):
        doc = json.loads((ROOT / 'data/es-cl/cfgb/materias' / (slug + '.json')).read_text(encoding='utf-8')); validator.validate(doc)
        assert doc['revision']['estado'] == 'revisado' and doc['revision']['fuenteComprobada']
        assert [c['codigoOficial'] for c in doc['materia']['cursos']] == (['3161', '3162'] if doc['materia']['codigo'] == 'CCS' else ['3163', '3164'])
        counts.append(verify(doc, source)); documents.append(doc)
    assert source.position == len(source.text), source.text[source.position:source.position + 150]
    assert {(e['materia'], e['id']) for e in EVENTS} == {('CCS', 'CCS.2.C.14'), ('CA', 'CA.1.A.01')}
    result = {'recuentos': counts, 'mapas': verify_maps(pdf, documents), 'normalizaciones': EVENTS, 'erroresEsquema': 0, 'diferenciasCobertura': 0}
    if args.report: args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__': main()
