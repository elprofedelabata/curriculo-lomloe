"""Reconstruye únicamente las erratas publicadas aprobadas el 11-12-2026.

El cotejo sigue usando Poppler y no importa código de los extractores.
Las propuestas de paréntesis son el contrato editorial explícito del informe.
"""
from functools import lru_cache
import json
from pathlib import Path
import re
import unicodedata


def compact(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFC', value))


@lru_cache(maxsize=1)
def parentheses():
    path = Path(__file__).resolve().parents[1] / 'sources/es-cl/AUDITORIA-DETALLE.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    result = {}
    for item in data['parentesisLenguas']['propuestas']:
        parts = Path(item['archivo']).parts
        # El ámbito de cada propuesta procede de su ruta, nunca de coincidencias de texto.
        stage = parts[2]
        code = 'SLE' if parts[-1] == 'segunda-lengua-extranjera.json' else 'LE'
        result[stage, code, item['id']] = (compact(item['texto']), compact(item['textoPropuesto']))
    return result


def published_final(value, stage, code, identifier=None):
    value = compact(value)
    if stage == 'primaria' and code == 'CN':
        value = value.replace('saludableysostenible”,', 'saludableysostenible”,,')
    if stage == 'eso':
        if code == 'DIG':
            value = value.replace('conexióndeobjetos(IoT)', 'conexióndeobjetivos(IoT)')
        elif code == 'LC' and identifier == 'LC.4.B.08':
            value = value.replace('pénduloymuelles.', 'pénduloymuelles).')
        elif code == 'LCC':
            if identifier == 'cri-2-1-1':
                value = value.replace('Interpretaryanalizartextos', 'Interpretaryanalizardetextos')
            elif identifier == 'cri-2-2-2':
                assert value.endswith('loscuatrotonosdelchino.')
                value = value[:-1] + ',tantoen.'
            elif identifier == 'cri-1-2-4':
                assert value.endswith('digitales.')
                value = value[:-1] + ','
            elif identifier and identifier.startswith('LCC.4.D.') and value.startswith('Expresióndelacompañía'):
                assert value.endswith(')')
                value = value[:-1]
        elif code == 'LE' and identifier == 'LE.3.D.4.05':
            assert value.endswith('incimaa...')
            value = value[:-1]
    if stage == 'bachillerato':
        if identifier in {'LE.1.D.5.08', 'LE.2.D.5.08', 'SLE.1.D.5.05', 'SLE.1.D.5.08'}:
            assert value.count('sessentaanos') == 1
            value = value.replace('sessentaanos', 'sesentaanos')
        if identifier in {'LE.1.D.5.04', 'LE.1.D.5.05'}:
            assert value.count('posterioridad,frecuencia') == 1
            value = value.replace('posterioridad,frecuencia', 'posterioridad,duración,frecuencia')
    pair = parentheses().get((stage, code, identifier))
    if pair:
        original, corrected = pair
        assert value == corrected, (stage, code, identifier, value, corrected)
        value = original
    return value
