"""Extrae la primera tanda de Bachillerato de Castilla y León (ocho capítulos)."""
from __future__ import annotations

import argparse
from dataclasses import replace
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

from es_cl_final_changes import apply_final_changes
import fitz

ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / 'sources/es-cl/normativa'
DEST = ROOT / 'data/es-cl/bachillerato/materias'
SOURCE_ID = 'es-cl-bachillerato-decreto-40-2022'
CORRECTION = 'es-cl-bachillerato-correccion-decreto-40-2022'
AREAS = (
    ('analisis-musical', 'Análisis Musical', 'AM', (1, 2), 'modalidad', 63, 75),
    ('anatomia-aplicada', 'Anatomía Aplicada', 'AA', (1,), 'optativa', 76, 90),
    ('artes-escenicas', 'Artes Escénicas', 'AE', (1, 2), 'modalidad', 91, 103),
    ('biologia', 'Biología', 'BIO', (2,), 'modalidad', 104, 116),
    ('biologia-geologia-y-ciencias-ambientales', 'Biología, Geología y Ciencias Ambientales', 'BGCA', (1,), 'modalidad', 117, 130),
    ('ciencias-generales', 'Ciencias Generales', 'CG', (2,), 'modalidad', 131, 141),
    ('coro-y-tecnica-vocal', 'Coro y Técnica Vocal', 'CTV', (1, 2), 'modalidad', 142, 154),
    ('cultura-audiovisual', 'Cultura Audiovisual', 'CAU', (1,), 'modalidad', 155, 166),
)
VALID_DESCRIPTORS = {f'{p}{i}' for p, n in [('CCL', 5), ('CP', 3), ('STEM', 5), ('CD', 5), ('CC', 4), ('CE', 3)] for i in range(1, n + 1)} | {'CPSAA1.1', 'CPSAA1.2', 'CPSAA2', 'CPSAA3.1', 'CPSAA3.2', 'CPSAA4', 'CPSAA5', 'CCEC1', 'CCEC2', 'CCEC3.1', 'CCEC3.2', 'CCEC4.1', 'CCEC4.2'}
ALIASES = {'CCCL1': 'CCL1', 'CCCL2': 'CCL2', 'CCCL3': 'CCL3', 'CCLC1': 'CCL1', 'CCLC2': 'CCL2', 'CCE3': 'CC3', 'CPSAA1.3': 'CPSAA3.1'}
EVENTS = []

# Se reutilizan únicamente lectores de coordenadas, párrafos y listas.
# No se ejecuta la extracción de ESO ni se modifican sus archivos.
spec = importlib.util.spec_from_file_location('cl_layout', ROOT / 'scripts/extract-es-cl-eso.py')
layout = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = layout
spec.loader.exec_module(layout)
layout.SOURCE_ID = SOURCE_ID


def descriptors(text, where):
    raw = re.sub(r'\s+', '', text).rstrip('.,')
    tokens = list(re.finditer(r'[A-Z]+\d+(?:\.\d+)?', raw))
    remainder = re.sub(r'[A-Z]+\d+(?:\.\d+)?', '', raw)
    assert tokens and re.fullmatch(r'[,.;y]*', remainder), (where, text, remainder)
    values = [ALIASES.get(m[0], m[0]) for m in tokens]
    assert set(values) <= VALID_DESCRIPTORS, (where, text, set(values) - VALID_DESCRIPTORS)
    values = list(dict.fromkeys(values))
    comparison = re.sub(r'(?<=\d)y(?=[A-Z])', ',', raw)
    if comparison != ','.join(values):
        EVENTS.append({'tipo': 'descriptores', 'localizador': list(where), 'publicado': text, 'normalizado': values})
    return values


layout.descriptors = descriptors


def iter_saberes(node):
    yield from node.get('saberes', [])
    for part in node.get('apartados', []):
        yield from iter_saberes(part)


def normalize(document):
    """Registra normalizaciones; el estado de revisión se indica por separado."""
    code = document['materia']['codigo']
    intro_changes = {
        'AM': (63, 'para abordar la práctica interpretativa fomentará', 'para abordar la práctica interpretativa fomentarán'),
        'CTV': (145, 'La distribución de los agrupamientos, de los tiempos y de los espacios serán flexibles', 'La distribución de los agrupamientos, de los tiempos y de los espacios será flexible'),
    }
    if code in intro_changes:
        page, old, new = intro_changes[code]
        assert sum(p.count(old) for p in document['introduccion']['es']) == 1
        document['introduccion']['es'] = [p.replace(old, new) for p in document['introduccion']['es']]
        EVENTS.append({'tipo': 'redaccion-introduccion', 'materia': code, 'paginas': [page], 'publicado': old, 'normalizado': new})
    # Espacios visibles en la página, ausentes en la capa de texto del PDF.
    if code == 'CAU':
        ce = document['competenciasEspecificas'][2]
        before = ce['enunciado']['es']
        ce['enunciado']['es'] = before.replace('dellenguajeyla producciónaudiovisual,teniendoencuentatodossusaspectos', 'del lenguaje y la producción audiovisual, teniendo en cuenta todos sus aspectos').replace('etc.),para', 'etc.), para')
        assert re.sub(r'\s+', '', before) == re.sub(r'\s+', '', ce['enunciado']['es'])
    if code == 'BGCA':
        criterion = next(c for c in document['desarrollos'][0]['criteriosEvaluacion'] if c['codigoOficial'] == '2.2')
        criterion['texto']['es'] = criterion['texto']['es'].replace('digitales,y', 'digitales, y')
    if code == 'CTV':
        document['introduccion']['es'] = [p.replace('Literatura,se', 'Literatura, se') for p in document['introduccion']['es']]
    text_changes = {
        ('AM', 'cri-1-4-5'): ('audición y e interpretación musical', 'audición e interpretación musical'),
        ('CAU', 'cri-1-1-2'): ('reglas y códigos por las que', 'reglas y códigos por los que'),
    }
    for dev in document['desarrollos']:
        elements = [(c, 'criterio') for c in dev['criteriosEvaluacion']]
        elements += [(s, 'contenido') for b in dev['bloquesSaberes'] if not (code in {'LE', 'SLE'} and b['codigo'] == 'D') for s in iter_saberes(b)]
        for item, kind in elements:
            value = item['texto']['es']
            if not value.endswith(('.', '?', '!', '…')):
                EVENTS.append({'tipo': 'punto-final', 'materia': code, 'elemento': kind, 'id': item['id'], 'paginas': item['procedencia']['paginas'], 'publicado': value})
                item['texto']['es'] += '.'
            if (code, item['id']) in text_changes:
                old, new = text_changes[code, item['id']]
                assert item['texto']['es'].count(old) == 1
                item['texto']['es'] = item['texto']['es'].replace(old, new)
                EVENTS.append({'tipo': 'redaccion', 'materia': code, 'elemento': kind, 'id': item['id'], 'paginas': item['procedencia']['paginas'], 'publicado': old, 'normalizado': new})


def extract(areas=AREAS, reviewed=True, review_date='2026-12-03'):
    EVENTS.clear()
    catalog = json.loads((NORMATIVE / 'catalogo.json').read_text(encoding='utf-8'))
    src = next(s for s in catalog['documentos'] if s['id'] == SOURCE_ID)
    for source_id in [SOURCE_ID, CORRECTION]:
        source = next(s for s in catalog['documentos'] if s['id'] == source_id)
        assert hashlib.sha256((NORMATIVE / source['archivo']).read_bytes()).hexdigest() == source['sha256']
    pdf = fitz.open(NORMATIVE / src['archivo'])
    result = []
    inventory = json.loads((ROOT / 'sources/es-cl/inventario.json').read_text(encoding='utf-8'))
    chapters = [e['nombre'].upper() for e in inventory['curriculos'] if e['etapa'] == 'bachillerato']
    for slug, name, code, courses, character, first, last in areas:
        lines = layout.all_lines(pdf, first, last)
        start = next(i for i, l in enumerate(lines) if l.text == name.upper())
        lines = lines[start:]
        assert lines[0].text == name.upper()
        following = chapters[chapters.index(name.upper()) + 1:]
        next_heading = next((i for i, line in enumerate(lines[1:], 1) if line.text in following), len(lines))
        lines = lines[:next_heading]
        curriculum = layout.heading(lines, 'Currículo de la materia')
        section = lines[curriculum + 1:]
        early_course_heading = section[0].text == name + ' I'
        if early_course_heading:
            section = section[1:]
        assert section[0].text.casefold() == 'competencias específicas'
        criterion_titles = [i for i, l in enumerate(section) if l.text.casefold() == 'criterios de evaluación']
        assert len(criterion_titles) == len(courses), (code, criterion_titles)
        ce_end = criterion_titles[0] - (1 if len(courses) == 2 and not early_course_heading else 0)
        competencies = layout.competencies(section[1:ce_end], code)
        developments = []
        for index, (course, at) in enumerate(zip(courses, criterion_titles)):
            end = criterion_titles[index + 1] - 1 if index + 1 < len(courses) else len(section)
            if len(courses) == 2 and not (index == 0 and early_course_heading):
                labels = {name + (' I' if course == 1 else ' II'), 'PRIMER CURSO' if course == 1 else 'SEGUNDO CURSO'}
                if code == 'TIC' and course == 1: labels.add(name)
                assert section[at - 1].text in labels, (code, course, section[at - 1])
            content_at = layout.heading(section[at + 1:end], 'Contenidos') + at + 1
            criteria = layout.criteria(section[at + 1:content_at], code, course, len(competencies))
            blocks = layout.knowledge(section[content_at + 1:end], code, course)
            developments.append({'curso': course, 'criteriosEvaluacion': criteria, 'bloquesSaberes': blocks})
        notes = [
            'Las abreviaturas de materia y los identificadores individuales de contenidos son internos del proyecto. Se conserva la numeración oficial de los criterios, las letras y los títulos de bloques y la secuenciación publicada. Los contenidos sin código oficial individual tienen codigoOficial null.',
            'Se conservan las competencias específicas comunes a la materia y los desarrollos diferenciados de cada curso. Los descriptores de Bachillerato mantienen todos sus niveles, incluidos CPSAA1.1, CPSAA3.1 y CCEC3.1.',
            'La introducción conserva la presentación, las contribuciones, las explicaciones de los elementos curriculares y las orientaciones anteriores al currículo.',
            'No se inventan vínculos directos entre criterios y contenidos: saberesBasicosRefs queda vacío porque la fuente no publica esas asociaciones.',
            'Primero se implanta en 2022/2023 y segundo en 2023/2024. El carácter indicado corresponde a la clasificación principal; las materias de modalidad también pueden ofertarse como optativas en las condiciones de los artículos 15 a 19.',
            'La corrección oficial del 5 de octubre de 2022 afecta a disposiciones transitorias y derogatorias; no altera los currículos del anexo III.',
        ]
        doc = {'$schema': '../../../../schemas/materia.schema.json', 'schemaVersion': '0.10.0', 'id': f'es-cl.bachillerato.{slug}', 'territorio': 'es-cl', 'etapa': 'bachillerato',
               'materia': {'codigo': code, 'nombre': {'es': name}, 'cursos': [{'curso': c, 'caracter': character} for c in courses]},
               'vigencia': {'entradaEnVigor': '2022-10-01', 'aplicableDesdeCurso': '2022/2023' if 1 in courses else '2023/2024', 'hasta': None, 'estado': 'vigente'},
               'fuentes': [{'id': SOURCE_ID, 'tipo': 'decreto', 'titulo': src['titulo'], 'publicacion': 'Boletín Oficial de Castilla y León', 'numero': src['bocyl'], 'fechaPublicacion': src['fechaPublicacion'], 'cve': src['codigoBocyl'], 'urlOficial': src['urlOficial'], 'urlVerificacion': src['urlOficial'], 'anexo': 'III', 'paginasMateria': {'desde': first, 'hasta': last}}],
               'introduccion': {'es': layout.paragraphs(lines[1:curriculum])}, 'competenciasEspecificas': competencies, 'desarrollos': developments,
               'revision': {'estado': 'revisado' if reviewed else 'borrador', 'fuenteComprobada': True, 'fechaUltimaRevision': review_date, 'metodo': 'Extracción por coordenadas con PyMuPDF, cotejo íntegro independiente con Poppler, inspección visual y revisión humana final.' if reviewed else 'Extracción por coordenadas con PyMuPDF, cotejo íntegro independiente con Poppler e inspección visual.', 'notas': notes}}
        normalize(doc)
        apply_final_changes(doc)
        result.append(doc)
    return result


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    for doc in extract():
        counts = [(d['curso'], len(d['criteriosEvaluacion']), sum(len(p['saberes']) for b in d['bloquesSaberes'] for p in b.get('apartados', [b]))) for d in doc['desarrollos']]
        print(json.dumps({'materia': doc['materia']['codigo'], 'competencias': len(doc['competenciasEspecificas']), 'cursosCriteriosContenidos': counts}, ensure_ascii=False))
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            (DEST / (doc['id'].rsplit('.', 1)[-1] + '.json')).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if args.report:
        args.report.write_text(json.dumps(EVENTS, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
