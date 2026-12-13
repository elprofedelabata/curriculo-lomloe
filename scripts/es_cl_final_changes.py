"""Transformaciones editoriales aprobadas en la auditoría final de Castilla y León.

Las propuestas de texto son datos explícitos del informe; no se modifican los PDF.
La lectura de coordenadas, los bloques y los párrafos se resuelven en el extractor.
"""
from __future__ import annotations

from difflib import SequenceMatcher
from functools import lru_cache
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DATE = '2026-12-11'
NOTE = 'Auditoría final: límites de bloques y párrafos, separación de palabras y correcciones editoriales comprobados y confirmados el 11 de diciembre de 2026.'


@lru_cache(maxsize=1)
def proposals():
    return json.loads((ROOT / 'sources/es-cl/AUDITORIA-DETALLE.json').read_text(encoding='utf-8'))


def compact(value):
    return re.sub(r'\s+', '', value)


def punctuation_delta(value, original, corrected):
    """Traslada los cambios de signos conservando los espacios ya restituidos."""
    before, after = compact(original), compact(corrected)
    if compact(value) == after:
        return value
    assert compact(value) == before, (value, original)
    positions = [m.start() for m in re.finditer(r'\S', value)]
    changes = SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
    for kind, a, b, c, d in reversed(changes):
        if kind == 'equal':
            continue
        start = positions[a] if a < len(positions) else len(value)
        end = positions[b - 1] + 1 if b > a else start
        value = value[:start] + after[c:d] + value[end:]
    assert compact(value) == after
    return value


def elements(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from elements(item)
    elif isinstance(value, list):
        for item in value:
            yield from elements(item)


def apply_final_changes(doc):
    if NOTE in doc['revision']['notas']:
        return
    stage, code = doc['etapa'], doc['materia']['codigo']
    relative = f"data/es-cl/{stage}/materias/{doc['id'].rsplit('.', 1)[-1]}.json"
    affected = False
    # Estas dos divisiones son artefactos de la capa de texto, no palabras distintas.
    if stage == 'bachillerato' and code == 'AE':
        doc['introduccion']['es'] = [p.replace('aborda l a escenificación', 'aborda la escenificación') for p in doc['introduccion']['es']]
    if stage == 'primaria' and code == 'LE':
        for item in elements(doc['desarrollos']):
            if item.get('id') == 'LE.4.D.2.09':
                item['texto']['es'] = item['texto']['es'].replace('adver bios', 'adverbios')
    for item in proposals()['espacios']['propuestas']:
        if item['archivo'] != relative:
            continue
        parts = item['ruta'].strip('/').split('/')
        parent = doc
        for part in parts[:-1]:
            parent = parent[int(part)] if isinstance(parent, list) else parent[part]
        key = int(parts[-1]) if isinstance(parent, list) else parts[-1]
        assert compact(parent[key]) == compact(item['textoActual']), (relative, item['ruta'])
        parent[key] = item['textoPropuesto']
        affected = True
    by_id = {item['id']: item for item in elements(doc) if 'id' in item}
    for item in proposals()['parentesisLenguas']['propuestas']:
        if item['archivo'] != relative:
            continue
        node = by_id[item['id']]
        node['texto']['es'] = punctuation_delta(node['texto']['es'], item['texto'], item['textoPropuesto'])
        affected = True
    if stage == 'primaria' and code == 'CN':
        paragraph = doc['introduccion']['es'][66]
        assert paragraph.count('”,,') == 1
        doc['introduccion']['es'][66] = paragraph.replace('”,,', '”,')
        affected = True
    if stage == 'eso':
        if code == 'DIG':
            ce = by_id['ce-1']
            assert sum(p.count('conexión de objetivos (IoT)') for p in ce['descripcion']['es']) == 1
            ce['descripcion']['es'] = [p.replace('conexión de objetivos (IoT)', 'conexión de objetos (IoT)') for p in ce['descripcion']['es']]
            affected = True
        elif code == 'LC':
            node = by_id['LC.4.B.08']['texto']
            assert 'péndulo y muelles)' in node['es']
            node['es'] = node['es'].replace('péndulo y muelles)', 'péndulo y muelles')
            affected = True
        elif code == 'LCC':
            by_id['cri-2-1-1']['texto']['es'] = by_id['cri-2-1-1']['texto']['es'].replace('Interpretar y analizar de textos', 'Interpretar y analizar textos')
            value = by_id['cri-2-2-2']['texto']['es']
            assert value.endswith(', tanto en.')
            by_id['cri-2-2-2']['texto']['es'] = value[:-len(', tanto en.')] + '.'
            company = next(s for s in elements(doc['desarrollos'][-1]['bloquesSaberes'][-1]) if s.get('texto', {}).get('es', '').startswith('Expresión de la compañía'))
            assert company['texto']['es'].count('(') == company['texto']['es'].count(')') + 1
            company['texto']['es'] += ')'
            affected = True
        elif code == 'LE':
            value = by_id['LE.3.D.4.05']['texto']['es']
            assert value.endswith('in cima a..')
            by_id['LE.3.D.4.05']['texto']['es'] = value + '.'
            affected = True
        if code in {'LU', 'TAP', 'TEC'}:
            affected = True
    if stage == 'bachillerato' and code in {'LE', 'SLE'}:
        matches = 0
        for item in elements(doc['desarrollos']):
            if 'texto' in item:
                matches += item['texto']['es'].count('sesenta anos')
                item['texto']['es'] = item['texto']['es'].replace('sesenta anos', 'sessenta anos')
        assert matches == 2, (code, matches)
        if code == 'LE':
            for identifier in ['LE.1.D.5.04', 'LE.1.D.5.05']:
                item = by_id[identifier]['texto']
                assert item['es'].count(', duración, frecuencia') == 1
                item['es'] = item['es'].replace(', duración, frecuencia', ', frecuencia')
        affected = True
    if affected:
        doc['revision']['fechaUltimaRevision'] = DATE
        doc['revision']['notas'].append(NOTE)
