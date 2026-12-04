"""Extrae los veinte capítulos finales de Bachillerato de Castilla y León."""
from __future__ import annotations

import argparse
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('cl_bach_second', ROOT / 'scripts/extract-es-cl-bachillerato-20.py')
second = importlib.util.module_from_spec(spec); sys.modules[spec.name] = second; spec.loader.exec_module(second)
base = second.base
AREAS = (
    ('historia-del-arte', 'Historia del Arte', 'HA', (2,), 'modalidad', 428, 443),
    ('historia-del-mundo-contemporaneo', 'Historia del Mundo Contemporáneo', 'HMC', (1,), 'modalidad', 444, 459),
    ('latin', 'Latín', 'LAT', (1, 2), 'modalidad', 460, 479),
    ('lengua-castellana-y-literatura', 'Lengua Castellana y Literatura', 'LCL', (1, 2), 'obligatoria', 480, 504),
    ('lenguaje-y-practica-musical', 'Lenguaje y Práctica Musical', 'LPM', (1,), 'modalidad', 505, 515),
    ('literatura-dramatica', 'Literatura Dramática', 'LD', (2,), 'modalidad', 516, 526),
    ('literatura-universal', 'Literatura Universal', 'LU', (1,), 'modalidad', 527, 538),
    ('matematicas', 'Matemáticas', 'MAT', (1, 2), 'modalidad', 539, 556),
    ('matematicas-aplicadas-a-las-ciencias-sociales', 'Matemáticas Aplicadas a las Ciencias Sociales', 'MACS', (1, 2), 'modalidad', 557, 573),
    ('matematicas-generales', 'Matemáticas Generales', 'MG', (1,), 'modalidad', 574, 586),
    ('movimientos-culturales-y-artisticos', 'Movimientos Culturales y Artísticos', 'MCA', (2,), 'modalidad', 587, 596),
    ('lengua-extranjera', 'Lengua Extranjera', 'LE', (1, 2), 'obligatoria', 597, 633),
    ('proyectos-artisticos', 'Proyectos Artísticos', 'PA', (1,), 'modalidad', 634, 642),
    ('psicologia', 'Psicología', 'PSI', (2,), 'optativa', 643, 653),
    ('quimica', 'Química', 'QUI', (2,), 'modalidad', 654, 665),
    ('segunda-lengua-extranjera', 'Segunda Lengua Extranjera', 'SLE', (1, 2), 'optativa', 666, 705),
    ('tecnicas-de-expresion-grafico-plastica', 'Técnicas de Expresión Gráfico-Plástica', 'TEGP', (2,), 'modalidad', 706, 718),
    ('tecnologias-de-la-informacion-y-la-comunicacion', 'Tecnologías de la Información y la Comunicación', 'TIC', (1, 2), 'optativa', 719, 729),
    ('tecnologia-e-ingenieria', 'Tecnología e Ingeniería', 'TI', (1, 2), 'modalidad', 730, 745),
    ('volumen', 'Volumen', 'VOL', (1,), 'modalidad', 746, 756),
)
base.ALIASES.update({'CPSSA5': 'CPSAA5', 'CCE3.1': 'CCEC3.1', 'CCCL5': 'CCL5', 'CPSAAA4': 'CPSAA4'})
original_descriptors = second.original_descriptors


def descriptors(text, where):
    original = text; retired = []
    if where[0] == 'LU': text = re.sub(r'\bCPSAA1\b(?!\.)', 'CPSAA1.1', text)
    if where[0] == 'LE' and len(where) == 3 and where[1] in {3, 4, 6}:
        assert re.search(r'\bCPSAA1\b(?!\.)', text)
        text = re.sub(r',\s*CPSAA1\b(?!\.)', '', text); retired = ['CPSAA1']
    if tuple(where[:3]) == ('PA', 1, '3.3'):
        assert text.strip() == 'CPSAA4.2'
        base.EVENTS.append({'tipo': 'retirada-descriptores', 'localizador': list(where), 'publicado': original, 'normalizado': [], 'retirados': ['CPSAA4.2']})
        return []
    count = len(base.EVENTS); values = original_descriptors(text, where)
    if text != original:
        del base.EVENTS[count:]
        base.EVENTS.append({'tipo': 'retirada-descriptores' if retired else 'descriptores', 'localizador': list(where), 'publicado': original, 'normalizado': values, **({'retirados': retired} if retired else {})})
    return values


def knowledge(lines, code, course):
    captions = [i for i, line in enumerate(lines) if line.text.startswith(('Estructuras sintáctico', 'Contenidos sintáctico'))]
    if not captions: return nested_knowledge(lines, code, course) if code in {'LD', 'LU'} else second.knowledge(lines, code, course)
    assert code in {'LE', 'SLE'} and len(captions) == 1
    at = captions[0]; blocks = second.knowledge(lines[:at], code, course)
    assert 'D' not in {b['codigo'] for b in blocks}
    return blocks + [base.layout.grammar(lines[at:], code, course)]


def criteria(lines, code, course, expected):
    result = []
    for line in lines:
        if result and line.text == result[-1].text and re.fullmatch(r'Competencia específica \d+', line.text): continue
        result.append(line)
    return second.criteria(result, code, course, expected)


def competencies(lines, code):
    result = []
    for line in lines:
        if result and result[-1].text.endswith('con los siguientes') and (match := re.fullmatch(r'(descriptores(?: operativos)?):\s*(.+)', line.text)):
            result[-1] = replace(result[-1], text=result[-1].text + ' ' + match[1] + ':')
            line = replace(line, text=match[2])
        match = re.search(r'Esta competencia(?: específica)? se (?:conecta|relaciona)', line.text)
        if match and match.start() > 0:
            result.append(replace(line, text=line.text[:match.start()].rstrip()))
            result.append(replace(line, text=line.text[match.start():], new_paragraph=True))
        else: result.append(line)
    return second.competencies(result, code)


def nested_knowledge(lines, code, course):
    blocks = []; current = None; container = None; parts = {}
    for line in lines:
        line = replace(line, text=line.text.replace('\uf0b7', '•'))
        if match := re.fullmatch(r'([A-ZÑ])[.:]\s*(.+)', line.text):
            letter, name = match.groups(); current = {'code': letter, 'name': [replace(line, text=name)], 'parts': [], 'items': []}
            blocks.append(current); container = current; parts = {}; continue
        assert current is not None, (code, course, line)
        if line.x < 130 and (match := re.fullmatch(r'(\d+(?:\.\d+)*)\.?\s+(.+)', line.text)):
            number, title = match.groups(); node = {'code': number, 'name': [replace(line, text=title)], 'parts': [], 'items': []}
            if '.' in number:
                parent = parts[number.rsplit('.', 1)[0]]; parent['parts'].append(node)
            else: current['parts'].append(node)
            parts[number] = node; container = node; continue
        if match := re.fullmatch(r'[-−–‐]\s+(.+)', line.text): container['items'].append([replace(line, text=match[1])])
        else: (container['items'][-1] if container['items'] else container['name']).append(line)

    def convert(node, prefix, block_prefix=None):
        if block_prefix is None: block_prefix = prefix
        name = base.layout.joined(node['name']); result = {'codigo': node['code'], 'nombre': {'es': name.rstrip('.')}}
        if node['parts']:
            assert not node['items']
            result['apartados'] = [convert(part, block_prefix + '.' + part['code'], block_prefix) for part in node['parts']]
        elif node['items']:
            result['saberes'] = [base.layout.saber(words, prefix + '.' + f'{n:02d}') for n, words in enumerate(node['items'], 1)]
        else:
            match = re.match(r'^(.+?[:.])\s+(.+)$', name)
            if match:
                title, body = match.groups(); result['nombre'] = {'es': title.rstrip('.:')}
                item = base.layout.saber([replace(node['name'][0], text=body)], prefix + '.01')
                item['procedencia'] = base.layout.provenance(node['name']); result['saberes'] = [item]
            else:
                item = base.layout.saber(node['name'], prefix + '.01'); item['numeracionFuente'] = node['code']; result['saberes'] = [item]
        return result
    return [convert(block, f'{code}.{course}.{block["code"]}') for block in blocks]


second.descriptors = descriptors
base.layout.descriptors = descriptors
base.layout.knowledge = knowledge
base.layout.criteria = criteria
base.layout.competencies = competencies


def extract():
    documents = base.extract(AREAS, reviewed=True, review_date='2026-12-04')
    for doc in documents:
        code = doc['materia']['codigo']
        intro_changes = {'LU': [(529, 'otros.modelos', 'otros modelos')], 'PA': [(638, 'su papel dentro la sociedad', 'su papel dentro de la sociedad'), (638, 'sea de capaz de', 'sea capaz de')]}
        for page, old, new in intro_changes.get(code, []):
            assert sum(p.count(old) for p in doc['introduccion']['es']) == 1
            doc['introduccion']['es'] = [p.replace(old, new) for p in doc['introduccion']['es']]
            base.EVENTS.append({'tipo': 'redaccion-introduccion', 'materia': code, 'paginas': [page], 'publicado': old, 'normalizado': new})
        changes = {'LPM': ('LPM.1.A.08', 'urbanas-.', 'urbanas.'), 'LD': ('LD.2.A.5.08', 'continuación.', 'continuación).')}
        if code in changes:
            identifier, old, new = changes[code]
            item = next(s for dev in doc['desarrollos'] for block in dev['bloquesSaberes'] for s in base.iter_saberes(block) if s['id'] == identifier)
            assert item['texto']['es'].count(old) == 1
            item['texto']['es'] = item['texto']['es'].replace(old, new)
            if code == 'LPM': base.EVENTS[:] = [e for e in base.EVENTS if not (e['tipo'] == 'punto-final' and e.get('materia') == code and e.get('id') == identifier)]
            base.EVENTS.append({'tipo': 'redaccion', 'materia': code, 'id': identifier, 'paginas': item['procedencia']['paginas'], 'publicado': old[:-1] if code == 'LPM' else old, 'normalizado': new})
        if code == 'PSI':
            item = next(c for c in doc['desarrollos'][0]['criteriosEvaluacion'] if c['codigoOficial'] == '4.2')
            assert item['texto']['es'].endswith('y el concepto de.')
            item['texto']['es'] = item['texto']['es'][:-1] + ' CI.'
            base.EVENTS[:] = [e for e in base.EVENTS if not (e['tipo'] == 'punto-final' and e.get('materia') == code and e.get('id') == item['id'])]
            base.EVENTS.append({'tipo': 'redaccion', 'materia': code, 'id': item['id'], 'paginas': [650], 'publicado': 'y el concepto de', 'normalizado': 'y el concepto de CI.'})
        if code in {'LE', 'SLE'}:
            doc['revision']['notas'].append('D es un agrupador interno para la sección de estructuras sintáctico-discursivas publicada sin letra, no un cuarto bloque oficial. Sus apartados de, fr, en, it y pt identifican alemán, francés, inglés, italiano y portugués. Cada unidad funcional numerada se mantiene íntegra con sus ejemplos y puntuación.')
    return documents


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--write', action='store_true'); parser.add_argument('--report', type=Path); args = parser.parse_args()
    for doc in extract():
        counts = [(d['curso'], len(d['criteriosEvaluacion']), sum(1 for b in d['bloquesSaberes'] for s in base.iter_saberes(b))) for d in doc['desarrollos']]
        print(json.dumps({'materia': doc['materia']['codigo'], 'competencias': len(doc['competenciasEspecificas']), 'cursosCriteriosContenidos': counts}, ensure_ascii=False))
        if args.write:
            base.DEST.mkdir(parents=True, exist_ok=True)
            (base.DEST / (doc['id'].rsplit('.', 1)[-1] + '.json')).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if args.report: args.report.write_text(json.dumps(base.EVENTS, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__': main()
