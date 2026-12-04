"""Extrae la segunda tanda de veinte capítulos de Bachillerato de Castilla y León."""
from __future__ import annotations

import argparse
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('cl_bach_initial', ROOT / 'scripts/extract-es-cl-bachillerato.py')
base = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = base
spec.loader.exec_module(base)
AREAS = (
    ('cultura-cientifica', 'Cultura Científica', 'CC', (1,), 'optativa', 167, 177),
    ('dibujo-artistico', 'Dibujo Artístico', 'DA', (1, 2), 'modalidad', 178, 196),
    ('dibujo-tecnico', 'Dibujo Técnico', 'DT', (1, 2), 'modalidad', 196, 209),
    ('dibujo-tecnico-aplicado-a-las-artes-plasticas-y-al-diseno', 'Dibujo Técnico Aplicado a las Artes Plásticas y al Diseño', 'DTAAPD', (1, 2), 'modalidad', 210, 223),
    ('diseno', 'Diseño', 'DIS', (2,), 'modalidad', 224, 236),
    ('economia', 'Economía', 'ECO', (1,), 'modalidad', 237, 247),
    ('economia-emprendimiento-y-actividad-empresarial', 'Economía, Emprendimiento y Actividad Empresarial', 'EEAE', (1,), 'modalidad', 248, 258),
    ('educacion-fisica', 'Educación Física', 'EF', (1,), 'obligatoria', 259, 272),
    ('empresa-y-diseno-de-modelos-de-negocio', 'Empresa y Diseño de Modelos de Negocio', 'EDMN', (2,), 'modalidad', 273, 284),
    ('filosofia', 'Filosofía', 'FIL', (1,), 'obligatoria', 285, 298),
    ('fisica', 'Física', 'FIS', (2,), 'modalidad', 299, 309),
    ('fisica-y-quimica', 'Física y Química', 'FYQ', (1,), 'modalidad', 310, 321),
    ('fundamentos-artisticos', 'Fundamentos Artísticos', 'FA', (2,), 'modalidad', 322, 333),
    ('fundamentos-de-administracion-y-gestion', 'Fundamentos de Administración y Gestión', 'FAG', (2,), 'optativa', 334, 343),
    ('geografia', 'Geografía', 'GEO', (2,), 'modalidad', 344, 354),
    ('geologia-y-ciencias-ambientales', 'Geología y Ciencias Ambientales', 'GCA', (2,), 'modalidad', 355, 369),
    ('griego', 'Griego', 'GR', (1, 2), 'modalidad', 369, 388),
    ('historia-de-espana', 'Historia de España', 'HE', (2,), 'obligatoria', 389, 405),
    ('historia-de-la-filosofia', 'Historia de la Filosofía', 'HF', (2,), 'obligatoria', 406, 416),
    ('historia-de-la-musica-y-de-la-danza', 'Historia de la Música y de la Danza', 'HMD', (2,), 'modalidad', 417, 427),
)
base.ALIASES.update({'CPSA1.1': 'CPSAA1.1', 'CEC1': 'CCEC1'})
original_descriptors = base.descriptors
original_criteria = base.layout.criteria
original_knowledge = base.layout.knowledge


def knowledge(lines, code, course):
    # La letra y el título se separan en el esquema, con independencia de
    # que la fuente use punto o dos puntos como separador tipográfico.
    lines = [replace(line, text=re.sub(r'^([A-Z])[.:]\s*(?=[A-ZÁÉÍÓÚ])', r'\1. ', re.sub(r'^‐(?=\s|$)', '-', line.text))) for line in lines]
    merged = []
    for line in lines:
        if line.text in {'-', '−', '–'} and merged and merged[-1].page == line.page and abs(merged[-1].y - line.y) < 5 and merged[-1].x > line.x:
            previous = merged[-1]
            merged[-1] = replace(previous, text='- ' + previous.text, x=line.x)
        else:
            merged.append(line)
    lines = merged
    lines = [replace(line, x=117) if 118 <= line.x < 140 and re.match(r'^[-−–]\s+', line.text) else line for line in lines]
    return original_knowledge(lines, code, course)


def criteria(lines, code, course, expected):
    lines = [replace(line, text=re.sub(r'^Competencia especifica\b', 'Competencia específica', line.text)) for line in lines]
    repairs = {('DT', 1): ('5.2', 'STEM2'), ('DTAAPD', 1): ('2.3', 'STEM1')}
    if (code, course) in repairs:
        criterion, descriptor = repairs[code, course]
        active = False; fixed = 0; updated = []
        for line in lines:
            if re.match(r'^\d+\.\d+\.?\s', line.text):
                active = line.text.startswith(criterion + ' ')
            if active and descriptor in line.text:
                text = line.text.replace(descriptor, '(' + descriptor, 1)
                base.EVENTS.append({'tipo': 'parentesis', 'materia': code, 'id': f'cri-{course}-{criterion.replace(".", "-")}', 'paginas': [line.page], 'publicado': line.text, 'normalizado': text})
                line = replace(line, text=text); fixed += 1
            updated.append(line)
        assert fixed == 1, (code, course, fixed)
        lines = updated
    return original_criteria(lines, code, course, expected)


def descriptors(text, where):
    original = text
    if tuple(where[:3]) == ('GEO', 2, '1.1'):
        text = re.sub(r'\bCPSAA1\b(?!\.)', 'CPSAA1.2', text)
    if tuple(where[:3]) == ('GEO', 2, '3.1'):
        text = re.sub(r'\bCPSAA3\b(?!\.)', 'CPSAA3.1', text)
    if tuple(where[:3]) == ('GR', 1, '4.4'):
        text = re.sub(r'\bCD\b(?!\d)', 'CD1', text)
    count = len(base.EVENTS)
    values = original_descriptors(text, where)
    if text != original:
        del base.EVENTS[count:]
        base.EVENTS.append({'tipo': 'descriptores', 'localizador': list(where), 'publicado': original, 'normalizado': values})
    return values


def competencies(lines, code):
    starts = [(i, int(m[1])) for i, line in enumerate(lines) if (m := re.match(r'^(\d+)\.\s*', line.text))]
    assert [n for i, n in starts] == list(range(1, len(starts) + 1)), (code, starts)
    result = []
    for index, (start, number) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        section = lines[start:end]
        positions = [i for i, line in enumerate(section) if re.match(r'Esta competencia(?: específica)? se (?:conecta|relaciona)', line.text)]
        assert len(positions) == 1, (code, number, positions)
        first = positions[0]; last = first + 1
        while last < len(section) and re.fullmatch(r'[A-Z0-9.,; y]+', section[last].text):
            last += 1
        before = base.layout.paragraphs(section[:first]); statement = before[0]
        description = before[1:] + (base.layout.paragraphs(section[last:]) if last < len(section) else [])
        assert description or code == 'PSI', (code, number, statement)
        if not statement.endswith('.'):
            base.EVENTS.append({'tipo': 'punto-enunciado', 'materia': code, 'id': f'ce-{number}', 'paginas': sorted({line.page for line in section[:first]}), 'publicado': statement})
            statement += '.'
        ref_text = base.layout.joined(section[first:last])
        match = re.fullmatch(r'Esta competencia(?: específica)? se (?:conecta|relaciona) con los siguientes(?: descriptores(?: operativos)?)?(?: de[l]? Perfil\s*de salida)?[:;]\s*(.+)', ref_text)
        assert match, (code, number, ref_text)
        result.append({'id': f'ce-{number}', 'codigoOficial': str(number), 'enunciado': {'es': re.sub(r'^\d+\.\s*', '', statement)}, **({'descripcion': {'es': description}} if description else {}), 'descriptoresOperativosRefs': descriptors(match[1], (code, number, section[first].page)), 'procedencia': base.layout.provenance(section)})
    return result


base.layout.descriptors = descriptors
base.layout.competencies = competencies
base.layout.criteria = criteria
base.layout.knowledge = knowledge


def extract():
    documents = base.extract(AREAS, reviewed=True, review_date='2026-12-04')
    for document in documents:
        code = document['materia']['codigo']
        document['introduccion']['es'] = [p.replace('memorística.La', 'memorística. La').replace('asociacionismo,llevando', 'asociacionismo, llevando').replace('tambiénsituaciones', 'también situaciones') for p in document['introduccion']['es']]
        intro_changes = {
            'DT': (200, 'la realidad más cercana alumnado', 'la realidad más cercana al alumnado'),
            'HE': (392, 'materias de esta etapa., dando continuidad y coherencia a estas materias.', 'materias de esta etapa.'),
        }
        if code in intro_changes:
            page, old, new = intro_changes[code]
            assert sum(p.count(old) for p in document['introduccion']['es']) == 1
            document['introduccion']['es'] = [p.replace(old, new) for p in document['introduccion']['es']]
            base.EVENTS.append({'tipo': 'redaccion-introduccion', 'materia': code, 'paginas': [page], 'publicado': old, 'normalizado': new})
        if code == 'GEO':
            item = next(s for b in document['desarrollos'][0]['bloquesSaberes'] for p in b.get('apartados', [b]) for s in p['saberes'] if s['id'] == 'GEO.2.C.02')
            old = 'La: La problemática de Castilla y León.'; new = 'La problemática de Castilla y León.'
            assert item['texto']['es'].count(old) == 1
            item['texto']['es'] = item['texto']['es'].replace(old, new)
            base.EVENTS.append({'tipo': 'redaccion', 'materia': code, 'id': item['id'], 'paginas': [354], 'publicado': old, 'normalizado': new})
        if code == 'GR':
            document['revision']['notas'].append('La lista de competencias aparece bajo el rótulo Griego I y no se repite en Griego II. Se representa como marco común de los dos desarrollos, atendiendo a sus criterios y al único mapa de relaciones publicado para la materia.')
    return documents


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true'); parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    for doc in extract():
        counts = [(d['curso'], len(d['criteriosEvaluacion']), sum(len(p['saberes']) for b in d['bloquesSaberes'] for p in b.get('apartados', [b]))) for d in doc['desarrollos']]
        print(json.dumps({'materia': doc['materia']['codigo'], 'competencias': len(doc['competenciasEspecificas']), 'cursosCriteriosContenidos': counts}, ensure_ascii=False))
        if args.write:
            base.DEST.mkdir(parents=True, exist_ok=True)
            (base.DEST / (doc['id'].rsplit('.', 1)[-1] + '.json')).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if args.report:
        args.report.write_text(json.dumps(base.EVENTS, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
