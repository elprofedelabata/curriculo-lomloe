"""Extrae los dos ámbitos comunes de CFGB de Castilla y León (Orden EDU/1285/2024)."""
from __future__ import annotations

import argparse
from dataclasses import replace
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

import fitz

ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / 'sources/es-cl/normativa'
DEST = ROOT / 'data/es-cl/cfgb/materias'
SOURCE_ID = 'es-cl-cfgb-orden-edu-1285-2024'
MODIFICATION = 'es-cl-cfgb-orden-edu-391-2026'
EVENTS = []
spec = importlib.util.spec_from_file_location('cl_cfgb_layout', ROOT / 'scripts/extract-es-cl-eso.py')
layout = importlib.util.module_from_spec(spec); sys.modules[spec.name] = layout; spec.loader.exec_module(layout)
layout.SOURCE_ID = SOURCE_ID
VALID = layout.VALID_DESCRIPTORS


def descriptors(text, where):
    raw = re.sub(r'\s+', '', text).strip('.,')
    tokens = re.findall(r'[A-Z]+\d+(?:\.\d+)?', raw)
    assert tokens and re.fullmatch(r'[,.;y]*', re.sub(r'[A-Z]+\d+(?:\.\d+)?', '', raw)), (where, text)
    values = list(dict.fromkeys(tokens))
    assert set(values) <= VALID, (where, text, set(values) - VALID)
    if re.sub(r'(?<=\d)y(?=[A-Z])', ',', raw) != ','.join(values):
        EVENTS.append({'tipo': 'descriptores', 'localizador': list(where), 'publicado': text, 'normalizado': values})
    return values


layout.descriptors = descriptors


def source_lines(pdf):
    result = []
    for number in range(12, 53):
        for line in layout.page_rows(pdf[number - 1], number):
            previous = result[-1] if result else None
            new = not previous or line.x > 95 or (previous.page == number and line.y - previous.y > 17)
            result.append(replace(line, new_paragraph=new))
    return result


def competencies(lines, code, numbers):
    starts = [(i, int(m[1])) for i, line in enumerate(lines) if (m := re.match(r'^(\d+)\.\s+', line.text))]
    assert [n for _, n in starts] == list(numbers), (code, starts)
    result = []
    for index, (start, number) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        section = lines[start:end]
        ref_at = [i for i, line in enumerate(section) if line.text.startswith('Esta competencia específica se conecta')]
        assert len(ref_at) == 1, (code, number, ref_at)
        ref_at = ref_at[0]
        statement, *description = layout.paragraphs(section[:ref_at])
        assert description and statement.endswith('.'), (code, number, statement)
        refs = layout.joined(section[ref_at:]).split(':', 1)[1].strip()
        result.append({'id': f'ce-{number}', 'codigoOficial': str(number), 'enunciado': {'es': re.sub(r'^\d+\.\s+', '', statement)},
                       'descripcion': {'es': description}, 'descriptoresOperativosRefs': descriptors(refs, (code, number, section[ref_at].page)),
                       'procedencia': layout.provenance(section)})
    return result


def development(lines, code, course, expected):
    content_at = layout.heading(lines, 'Contenidos')
    criteria = layout.criteria(lines[:content_at], code, course, expected)
    content = lines[content_at + 1:]
    if content and content[0].text == 'Contenidos bloque formativo Formación física:': content = content[1:]
    return {'curso': course, 'criteriosEvaluacion': criteria, 'bloquesSaberes': layout.knowledge(content, code, course)}


def normalize(doc):
    code = doc['materia']['codigo']
    intro_changes = [] if code == 'CCS' else [
        (32, 'en segundo lugar, contribuye al desarrollo', 'en segundo lugar, contribuir al desarrollo'),
        (32, 'con las que estos se vinculan directamente', 'con los que estas se vinculan directamente'),
        (33, 'interpretación delos datos', 'interpretación de los datos'),
        (33, 'dado la especificidad', 'dada la especificidad'),
        (34, 'El bloque formativo Formación física, contiene', 'El bloque formativo Formación física contiene'),
        (34, 'contextos funciones de práctica física', 'contextos funcionales de práctica física'),
    ]
    for page, old, new in intro_changes:
        assert sum(p.count(old) for p in doc['introduccion']['es']) == 1, old
        doc['introduccion']['es'] = [p.replace(old, new) for p in doc['introduccion']['es']]
        EVENTS.append({'tipo': 'redaccion-introduccion', 'materia': code, 'paginas': [page], 'publicado': old, 'normalizado': new})
    changes = {
        'CCS': [
            ('ce-6', 'descripcion', 17, 'desde un lectura', 'desde una lectura'),
            ('cri-1-2-2', 'texto', 19, 'cambio el climático', 'cambio climático'),
            ('cri-2-2-2', 'texto', 25, 'cambio el climático', 'cambio climático'),
            ('cri-1-3-2', 'texto', 19, 'algún modelo de organización social y política que se han ido gestando', 'algún modelo de organización social y política que se ha ido gestando'),
            ('cri-1-5-3', 'texto', 20, 'cohesionado y, con precisión', 'cohesionado y con precisión'),
            ('cri-2-8-1', 'texto', 27, 'utilizando, seleccionando', 'utilizando y seleccionando'),
            ('CCS.1.A.12', 'texto', 22, 'conservación, del patrimonio', 'conservación del patrimonio'),
            ('CCS.2.A.06', 'texto', 28, 'conservación, del patrimonio', 'conservación del patrimonio'),
            ('CCS.1.C.02', 'texto', 24, 'planificación, y ejecución', 'planificación y ejecución'),
            ('CCS.2.B.2.02', 'texto', 29, 'expositivas y argumentativa', 'expositivas y argumentativas'),
        ],
        'CA': [
            ('ce-1', 'enunciado', 34, 'leyes y teoría científicas', 'leyes y teorías científicas'),
            ('ce-2', 'descripcion', 34, 'El razonamiento y la resolución de problemas se considera una destreza esencial', 'El razonamiento y la resolución de problemas se consideran destrezas esenciales'),
            ('ce-3', 'enunciado', 35, 'metodologías científicas..', 'metodologías científicas.'),
            ('ce-9', 'descripcion', 48, 'El buen uso de la tecnología debe ser aliada', 'El buen uso de la tecnología debe ser aliado'),
            ('CA.2.I.02', 'texto', 47, 'Casilla y León', 'Castilla y León'),
        ],
    }
    nodes = doc['competenciasEspecificas'] + [c for d in doc['desarrollos'] for c in d['criteriosEvaluacion']]
    nodes += [s for d in doc['desarrollos'] for b in d['bloquesSaberes'] for p in b.get('apartados', [b]) for s in p['saberes']]
    for identifier, field, page, old, new in changes[code]:
        node = next(n for n in nodes if n['id'] == identifier)
        value = node[field]['es']; values = value if isinstance(value, list) else [value]
        assert sum(p.count(old) for p in values) == 1, (identifier, old)
        normalized = [p.replace(old, new) for p in values]
        node[field]['es'] = normalized if isinstance(value, list) else normalized[0]
        EVENTS.append({'tipo': 'redaccion', 'materia': code, 'id': identifier, 'campo': field, 'paginas': [page], 'publicado': old, 'normalizado': new})
    for dev in doc['desarrollos']:
        entries = [('criterio', c) for c in dev['criteriosEvaluacion']]
        entries += [('contenido', s) for b in dev['bloquesSaberes'] for s in b.get('saberes', [s for p in b.get('apartados', []) for s in p['saberes']])]
        for kind, item in entries:
            old = item['texto']['es']
            if old[-1] not in '.?!…':
                item['texto']['es'] += '.'
                EVENTS.append({'tipo': 'punto-final', 'materia': code, 'id': item['id'], 'elemento': kind, 'paginas': item['procedencia']['paginas'], 'publicado': old})


def extract():
    catalog = json.loads((NORMATIVE / 'catalogo.json').read_text(encoding='utf-8'))
    sources = {s['id']: s for s in catalog['documentos']}
    for key in (SOURCE_ID, MODIFICATION):
        assert hashlib.sha256((NORMATIVE / sources[key]['archivo']).read_bytes()).hexdigest() == sources[key]['sha256']
    with fitz.open(NORMATIVE / sources[SOURCE_ID]['archivo']) as pdf: lines = source_lines(pdf)
    ccs_at = layout.heading(lines, 'COMUNICACIÓN Y CIENCIAS SOCIALES')
    ca_at = layout.heading(lines, 'CIENCIAS APLICADAS')
    ccs, ca = lines[ccs_at + 1:ca_at], lines[ca_at + 1:]
    ff_at = layout.heading(ca, 'Bloque formativo: Formación física')
    ca, ff = ca[:ff_at], ca[ff_at + 1:]
    result = []
    for slug, name, code, part, first, last, official in (
        ('comunicacion-y-ciencias-sociales', 'Comunicación y Ciencias Sociales', 'CCS', ccs, 12, 31, ('3161', '3162')),
        ('ciencias-aplicadas', 'Ciencias Aplicadas', 'CA', ca, 32, 52, ('3163', '3164')),
    ):
        curriculum = layout.heading(part, 'Currículo del ámbito')
        ce_at = layout.heading(part, 'Competencias Específicas')
        first_at = layout.heading(part, 'PRIMER CURSO') if code == 'CCS' else next(i for i, line in enumerate(part) if line.text == 'Competencia específica 1.')
        second_at = layout.heading(part, 'SEGUNDO CURSO')
        ce = competencies(part[ce_at + 1:first_at], code, range(1, 9))
        if code == 'CCS':
            assert part[first_at + 1].text == part[second_at + 1].text == 'Criterios de evaluación'
            first_dev = part[first_at + 2:second_at]
        else: first_dev = part[first_at:second_at]
        assert part[second_at + 1].text == 'Criterios de evaluación'
        developments = [development(first_dev, code, 1, 8), development(part[second_at + 2:], code, 2, 8)]
        if code == 'CA':
            ff_first = layout.heading(ff, 'PRIMER CURSO'); ff_second = layout.heading(ff, 'SEGUNDO CURSO')
            assert ff[0].text == 'Competencias Específicas del bloque formativo Formación física.'
            physical_ce = competencies(ff[1:ff_first], 'FF', range(9, 11))
            for item in physical_ce: item['componente'] = {'es': 'Formación física'}
            ce.extend(physical_ce)
            for course, physical_lines in [(1, ff[ff_first + 2:ff_second]), (2, ff[ff_second + 2:])]:
                assert ff[(ff_first if course == 1 else ff_second) + 1].text == 'Criterios de evaluación bloque formativo Formación física'
                physical = development(physical_lines, code, course, 10)
                for block in physical['bloquesSaberes']: block['componente'] = {'es': 'Formación física'}
                developments[course - 1]['criteriosEvaluacion'].extend(physical['criteriosEvaluacion'])
                developments[course - 1]['bloquesSaberes'].extend(physical['bloquesSaberes'])
        src = sources[SOURCE_ID]
        doc = {'$schema': '../../../../schemas/materia.schema.json', 'schemaVersion': '0.10.0', 'id': f'es-cl.cfgb.{slug}', 'territorio': 'es-cl', 'etapa': 'cfgb',
               'materia': {'codigo': code, 'nombre': {'es': name}, 'cursos': [{'curso': c, 'caracter': 'ambito', 'codigoOficial': official[c-1]} for c in (1, 2)]},
               'vigencia': {'entradaEnVigor': '2024-12-03', 'aplicableDesdeCurso': '2024/2025', 'hasta': None, 'estado': 'vigente'},
               'fuentes': [{'id': SOURCE_ID, 'tipo': 'orden', 'titulo': src['titulo'], 'publicacion': 'Boletín Oficial de Castilla y León', 'numero': src['bocyl'], 'fechaPublicacion': src['fechaPublicacion'], 'cve': src['codigoBocyl'], 'urlOficial': src['urlOficial'], 'urlVerificacion': src['urlOficial'], 'anexo': 'I.A', 'paginasMateria': {'desde': first, 'hasta': last}}],
               'introduccion': {'es': layout.paragraphs(part[:curriculum])}, 'competenciasEspecificas': ce, 'desarrollos': developments,
               'revision': {'estado': 'revisado', 'fuenteComprobada': True, 'fechaUltimaRevision': '2026-12-04', 'metodo': 'Extracción por coordenadas con PyMuPDF, cotejo íntegro independiente con Poppler, inspección visual y revisión humana final.', 'notas': [
                   'Las abreviaturas de ámbito y los identificadores individuales de contenidos son internos del proyecto. Se conserva la numeración oficial de competencias y criterios, las letras y los títulos de bloques y la secuenciación publicada. Los contenidos sin código oficial individual tienen codigoOficial null.',
                   'La fuente publica desarrollos diferenciados de primero y segundo. No se inventan vínculos directos entre criterios y contenidos: saberesBasicosRefs queda vacío.',
                   'Los códigos por curso proceden del anexo II. La entrada en vigor es el 3 de diciembre de 2024; la disposición adicional segunda distingue al alumnado de estudios iniciados antes de 2024/2025. No se aplica esta orden retroactivamente al inicio de ese curso.',
                   'La Orden EDU/391/2026 añade el título de Acceso y Conservación en Instalaciones Deportivas al anexo II; no modifica el currículo común del anexo I.A.',
               ]}}
        if code == 'CA':
            doc['revision']['notas'].append('Formación física pertenece al ámbito de Ciencias Aplicadas según el artículo 2.1.b. Conserva las competencias oficiales 9 y 10 y los bloques L, M y N dentro de cada curso. El campo componente identifica ese bloque formativo sin crear otro ámbito ni reiniciar su numeración.')
            doc['revision']['notas'].append('3163 y 3164 identifican los módulos Ciencias aplicadas I y II en el anexo II. Formación física I y II figuran separadamente y sin código propio; no se les atribuyen esos códigos ni se inventa otro. Este JSON conserva el ámbito completo, incluido su bloque físico.')
        normalize(doc); result.append(doc)
    return result


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--write', action='store_true'); parser.add_argument('--report', type=Path); args = parser.parse_args()
    for doc in extract():
        counts = [(d['curso'], len(d['criteriosEvaluacion']), sum(len(p['saberes']) for b in d['bloquesSaberes'] for p in b.get('apartados', [b]))) for d in doc['desarrollos']]
        print(json.dumps({'materia': doc['materia']['codigo'], 'competencias': len(doc['competenciasEspecificas']), 'cursosCriteriosContenidos': counts}, ensure_ascii=False))
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            (DEST / (doc['id'].rsplit('.', 1)[-1] + '.json')).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if args.report: args.report.write_text(json.dumps(EVENTS, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__': main()
