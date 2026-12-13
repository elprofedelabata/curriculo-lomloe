"""Extrae los ámbitos comunes de CFGB de Cataluña del anexo 6."""

import argparse
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import runpy
import string

import fitz


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'sources/es-ct/normativa'
DEST = ROOT / 'data/es-ct/cfgb/materias'
BASE = 'es-ct-educacion-basica-decreto-175-2022'
GUIDE = 'es-ct-cfgb-doigc-2026'
ESO = runpy.run_path(str(ROOT / 'scripts/extract-es-ct-eso.py'))
LOCAL_LANGUAGES = 'Comunicació en llengua catalana i castellana i aranès, a Aran'
LOCAL_SECTIONS = {'Alfabetització informacional', 'Comunicació', 'Educació literària', 'Reflexió sobre la llengua'}
PHYSICAL = 'Educació Física'
PARTS = (
    ('Ciències Aplicades', 458, 469, 8),
    ('Comunicació i Ciències Socials', 470, 481, 8),
    (PHYSICAL, 482, 487, 4),
)


def parse_part(lines, title, first, last, expected):
    chapter = ESO['Chapter'](first, last, expected, ((1, 2),), ())
    heading = next(i for i, line in enumerate(lines) if line.bold and line.text == title)
    competencies_heading = next(i for i, line in enumerate(lines) if line.text == 'Competències específiques')
    knowledge_heading = next(i for i, line in enumerate(lines) if line.bold and line.text == 'Sabers')
    intro = ESO['paragraphs'](lines[heading + 1:competencies_heading])
    ce_pattern = ESO['CE']
    starts = [i for i in range(competencies_heading + 1, knowledge_heading)
              if lines[i].bold and ce_pattern.fullmatch(lines[i].text)]
    assert len(starts) == expected, title
    competencies, criteria = [], []
    for ordinal, (start, end) in enumerate(zip(starts, starts[1:] + [knowledge_heading]), 1):
        assert int(ce_pattern.fullmatch(lines[start].text)[1]) == ordinal, lines[start]
        boundary = next(i for i in range(start, end) if ESO['CRITERIA_HEADING'].fullmatch(lines[i].text))
        statement = lines[start + 1:boundary]
        groups, description = ESO['read_criteria'](lines[boundary + 1:end], chapter, ordinal)
        competencies.append({
            'id': f'ce-{ordinal}', 'codigoOficial': str(ordinal),
            'enunciado': {'ca': ESO['join'](statement)},
            'descripcion': {'ca': ESO['paragraphs'](description)},
            'descriptoresOperativosRefs': [],
            'procedencia': ESO['provenance'](statement + description, BASE),
        })
        for parent, suffix, text, provenance in groups[0]:
            assert int(parent) == ordinal, (title, parent, ordinal)
            criteria.append((ordinal, suffix, text, provenance))
    after = lines[knowledge_heading + 1:]
    first_block = next(i for i, line in enumerate(after) if line.bold)
    block_lines = after[first_block:]
    if title == PARTS[1][0]:
        begin = next(i for i, line in enumerate(block_lines) if line.text == LOCAL_LANGUAGES)
        close = next(i for i, line in enumerate(block_lines) if line.text == 'Comunicació en llengua estrangera')
        block_lines = [
            replace(line, text='● ' + line.text) if begin < i < close and line.bold and line.text in LOCAL_SECTIONS
            else line for i, line in enumerate(block_lines)
        ]
    assert len({(n, s) for n, s, _, _ in criteria}) == len(criteria), title
    return {
        'intro': intro, 'competencies': competencies, 'criteria': criteria,
        'knowledge_intro': ESO['paragraphs'](after[:first_block]),
        'blocks': ESO['read_blocks'](block_lines, chapter),
    }


def normalized(text):
    heading = 'Valors, autoregulació emocional i interacció social en situacions motriu'
    if text == heading:
        return heading + 's'
    return (text.replace('coneixements, destreses valors i actituds', 'coneixements, destreses, valors i actituds')
            .replace('l’addició a les noves tecnologies) cada cop més comunes',
                     'l’addicció a les noves tecnologies) cada cop més comuns'))


def render_part(part, code, course, offset=0, block_offset=0):
    component = {'ca': PHYSICAL} if offset else None
    prefix = 'ef-' if component else ''
    competencies = deepcopy(part['competencies'])
    blocks = deepcopy(part['blocks'])
    for item in competencies:
        item['enunciado']['ca'] = normalized(item['enunciado']['ca'])
        item['descripcion']['ca'] = [normalized(text) for text in item['descripcion']['ca']]
        if component:
            item['id'] = f'ce-{offset + int(item["codigoOficial"])}'
            item['componente'] = component
    for i, block in enumerate(blocks, block_offset):
        block['codigo'] = string.ascii_uppercase[i]
        block['nombre']['ca'] = normalized(block['nombre']['ca'])
        if component:
            block['componente'] = component
    criteria = [
        {'id': f'cri-{course}-{prefix}{parent}-{suffix}', 'codigoOficial': f'{parent}.{suffix}',
         'competenciaEspecificaRef': f'ce-{offset + parent}', 'texto': {'ca': normalized(text)},
         'saberesBasicosRefs': [], 'procedencia': refs}
        for parent, suffix, text, refs in part['criteria']
    ]
    blocks = ESO['identify_knowledge'](blocks, code, course, None)
    return competencies, criteria, blocks


def document(sources, parts, code, slug, first, last, physical=None):
    title = PARTS[0 if code == 'CA' else 1][0]
    source_entry = ESO['source_entry']
    refs = [source_entry(sources[BASE], '6', first, PARTS[2][2] if physical else last),
            source_entry(sources[GUIDE], 'Apartado 2.2', 5, 6)]
    intro = parts['intro'] + ['Sabers'] + parts['knowledge_intro']
    if physical:
        intro += [PHYSICAL] + physical['intro'] + ['Sabers — Educació Física'] + physical['knowledge_intro']
    notes = [
        'El anexo publica un desarrollo común para el ciclo. Los desarrollos de primero y segundo reproducen el mismo marco por curso. La programación de centro establece la secuencia.',
        'Los números de competencias y criterios se conservan según el anexo. Las abreviaturas de los ámbitos y los identificadores individuales de saber son referencias internas.',
        'El anexo carece de enlaces individuales a descriptores operativos y de cruces entre criterios y saberes.',
    ]
    if physical:
        notes.append('Educación Física se identifica mediante componente y conserva su numeración oficial de origen. Sus 66 horas son obligatorias en el conjunto del ciclo. El centro puede concentrarlas en un curso o distribuirlas entre los dos, según el apartado 2.2 de las instrucciones.')
    developments = []
    for course in (1, 2):
        competencies, criteria, blocks = render_part(parts, code, course)
        if physical:
            physical_ce, physical_criteria, physical_blocks = render_part(physical, code, course, len(competencies), len(blocks))
            competencies += physical_ce
            criteria += physical_criteria
            blocks += physical_blocks
        developments.append({'curso': course, 'criteriosEvaluacion': criteria, 'bloquesSaberes': blocks})
    return {
        '$schema': '../../../../schemas/materia.schema.json', 'schemaVersion': '0.12.0',
        'id': f'es-ct.cfgb.{slug}', 'territorio': 'es-ct', 'etapa': 'cfgb',
        'materia': {'codigo': code, 'nombre': {'ca': title},
                    'cursos': [{'curso': c, 'caracter': 'ambito'} for c in (1, 2)]},
        'vigencia': {'entradaEnVigor': '2022-09-30', 'aplicableDesdeCurso': '2022/2023',
                     'hasta': None, 'estado': 'vigente'},
        'fuentes': refs, 'introduccion': {'ca': [normalized(text) for text in intro]},
        'competenciasEspecificas': competencies, 'desarrollos': developments,
        'revision': {'estado': 'revisado', 'fuenteComprobada': True, 'fechaUltimaRevision': '2026-12-13',
                     'metodo': 'Extracción por coordenadas, cotejo con Poppler e inspección visual.',
                     'notas': notes},
    }


def extract():
    catalog = json.loads((SOURCES / 'catalogo.json').read_text(encoding='UTF-8'))
    sources = {d['id']: d for d in catalog['documentos']}
    paths = {key: SOURCES / sources[key]['archivo'] for key in (BASE, GUIDE)}
    for key, path in paths.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == sources[key]['sha256']
    with fitz.open(paths[BASE]) as pdf:
        ESO['decode_base'](pdf)
        applied, social, physical = [
            parse_part(ESO['read_lines'](pdf, first, last), title, first, last, expected)
            for title, first, last, expected in PARTS
        ]
    return [
        document(sources, applied, 'CA', 'ciencies-aplicades', 458, 469, physical),
        document(sources, social, 'CCS', 'comunicacio-i-ciencies-socials', 470, 481),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for doc in extract():
        filename = doc['id'].rsplit('.', 1)[-1] + '.json'
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            (DEST / filename).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='UTF-8')
        print(filename, len(doc['competenciasEspecificas']), [
            (d['curso'], len(d['criteriosEvaluacion']), ESO['count_knowledge'](d['bloquesSaberes']))
            for d in doc['desarrollos']
        ])


if __name__ == '__main__':
    main()
