"""Coteja íntegramente Infantil de Castilla y León con Poppler y el esquema común."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / 'sources/es-cl/normativa'
DATA = ROOT / 'data/es-cl/infantil/materias'
SOURCE_ID = 'es-cl-infantil-decreto-37-2022'
KEY_PREFIX = 'Esta competencia específica se concreta a partir de las siguientes competencias clave:'
AREAS = (
    ('crecimiento-en-armonia', 'Crecimiento en Armonía', 4, ((16, 37, 4), (22, 49, 4), (22, 49, 4), (22, 49, 4))),
    ('descubrimiento-y-exploracion-del-entorno', 'Descubrimiento y Exploración del Entorno', 3, ((8, 19, 3), (14, 28, 3), (14, 28, 3), (14, 28, 3))),
    ('comunicacion-y-representacion-de-la-realidad', 'Comunicación y Representación de la Realidad', 5, ((20, 44, 8), (26, 66, 9), (26, 67, 9), (26, 67, 9))),
)
VALID_KEYS = {'CCL', 'CP', 'STEM', 'CD', 'CPSAA', 'CC', 'CE', 'CCEC'}
TEXT_REVERSALS = (
    ('Los contenidos de Crecimiento en Armonía se estructuran', 'Los contenidos Crecimiento en Armonía se estructuran'),
    ('hábitos saludables que contribuyan al cuidado', 'hábitos saludables que contribuya al cuidado'),
    ('que favorezcan comprender', 'que favorezca comprender'),
    ('seguridad y prevención contribuye al cuidado', 'seguridad y prevención, contribuyen al cuidado'),
    ('afectivas con los demás son el resultado', 'afectivas con los demás, es el resultado'),
    ('el desarrollo de la dimensión personal y social es inseparable y complementario', 'el desarrollo de la dimensión personal y social en inseparable y complementaria'),
    ('responsabilidad hacia el medio ambiente', 'responsabilidad hacía el medio ambiente'),
    ('interés, respeto, curiosidad, asombro, cuestionamiento y deseos de conocimiento', 'interés, respeto curiosidad, asombro, cuestionamiento y deseos de conocimiento'),
    ('Aprenderán, así, a utilizar', 'Aprenderán, así a utilizar'),
    ('el alumnado estructura su pensamiento, amplía sus conocimientos sobre la realidad y establece relaciones', 'el alumnado estructura su pensamiento, amplían sus conocimientos sobre la realidad y establecen relaciones'),
    ('desarrolla su imaginación y creatividad, construye su identidad personal, muestra sus emociones', 'desarrolla su imaginación y creatividad, construyen su identidad personal, muestran sus emociones'),
    ('el uso saludable y responsable de las tecnologías', 'el uso saludable y responsable las tecnologías'),
    ('Éstos potencian momentos', 'Éstos, potencian momentos'),
    ('Primeras hipótesis para la comprensión con mediación del adulto.', 'Primeras hipótesis para la compresión con mediación del adulto.'),
    ('Primeras hipótesis para la interpretación y comprensión.', 'Primeras hipótesis para la interpretación y compresión.'),
)
ENDING_IDS = {'CA.2.A.1.02', 'CA.2.A.1.03', 'CA.2.A.1.12', 'CA.2.B.2.03', 'CA.2.B.2.06', 'DEE.2.B.1.05'}


def published(value: str) -> str:
    for new, old in TEXT_REVERSALS:
        value = value.replace(new, old)
    return value


def compact(value: str) -> str:
    return re.sub(r'\s+', '', unicodedata.normalize('NFC', value))


def raw_pages(pdf: Path, first: int, last: int) -> list[str]:
    data = subprocess.check_output(['pdftotext', '-layout', '-enc', 'UTF-8', '-f', str(first), '-l', str(last), str(pdf), '-'], text=True, encoding='utf-8')
    pages = data.split('\f')
    assert not pages[-1].strip() and len(pages) - 1 == last - first + 1
    return pages[:-1]


def source_body(value: str) -> str:
    lines = [line for line in value.splitlines() if not re.match(r'^\s*(?:Boletín Oficial de Castilla y León|Núm\. 190\s|CV: BOCYL-D-30092022-1)', line)]
    return compact(re.sub(r'(?m)^\s*[-−–]\s+', '- ', '\n'.join(lines)))


class Source:
    def __init__(self, pages: list[str]):
        self.text = ''.join(pages)
        self.position = 0
        self.spans = []
        cursor = 0
        for number, page in enumerate(pages, 39):
            self.spans.append((number, cursor, cursor + len(page)))
            cursor += len(page)

    def take(self, value: str):
        target = compact(value)
        actual = self.text[self.position:self.position + len(target)]
        if actual != target:
            index = next((i for i, (left, right) in enumerate(zip(target, actual)) if left != right), min(len(actual), len(target)))
            raise AssertionError({'position': self.position + index,
                                  'expected': target[max(0, index - 25):index + 90],
                                  'source': self.text[self.position + max(0, index - 25):self.position + index + 90]})
        self.position += len(target)

    def period(self):
        if self.text[self.position:self.position + 1] == '.':
            self.position += 1

    def pages_since(self, start: int):
        return [page for page, left, right in self.spans if left < self.position and right > start]


def verify(document: dict, stream: Source, name: str, expected: int, counts: tuple) -> tuple:
    area_start = stream.position
    stream.take(name.upper())
    for paragraph in document['introduccion']['es']:
        # Evita revertir la locución correcta en otros pasajes o áreas.
        if document['materia']['codigo'] == 'CA' and 'Del mismo modo, y especialmente desde esta área' in paragraph:
            paragraph = paragraph.replace('desde esta área', 'desde está área')
        stream.take(published(paragraph))
    stream.take('Currículo del área. Competencias Específicas')
    ces = document['competenciasEspecificas']
    assert len(ces) == expected and [c['codigoOficial'] for c in ces] == [str(n) for n in range(1, expected + 1)]
    assert [c['id'] for c in ces] == [f'ce-{n}' for n in range(1, expected + 1)]
    identifiers = [c['id'] for c in ces]
    origins = keys_total = 0

    def origin(item: dict, start: int):
        nonlocal origins
        assert item['procedencia'] == {'fuenteRef': SOURCE_ID, 'paginas': stream.pages_since(start)}, item['id']
        origins += 1

    for ce in ces:
        start = stream.position
        stream.take(ce['codigoOficial'] + '. ' + ce['enunciado']['es'])
        for paragraph in ce['descripcion']['es']:
            stream.take(published(paragraph))
        stream.take(KEY_PREFIX)
        keys = ce['competenciasClaveRefs']
        assert not ce['descriptoresOperativosRefs'] and set(keys) <= VALID_KEYS
        published_keys = ['CCEE' if key == 'CCEC' and document['materia']['codigo'] == 'CRR' and ce['id'] == 'ce-2' else key for key in keys]
        stream.take(', '.join(published_keys) + '.')
        keys_total += len(keys)
        origin(ce, start)
    developments = document['desarrollos']
    assert [(d['ciclo'], d.get('cursoEnCiclo')) for d in developments] == [(1, None), (2, 1), (2, 2), (2, 3)]
    total_criteria = total_sabers = 0
    for index, (dev, (crit_count, saber_count, block_count)) in enumerate(zip(developments, counts)):
        if index == 0:
            stream.take('PRIMER CICLO')
        elif index == 1:
            stream.take('SEGUNDO CICLO PRIMER CURSO')
        else:
            stream.take('SEGUNDO CURSO' if index == 2 else 'TERCER CURSO')
        stream.take('Criterios de evaluación')
        criteria = dev['criteriosEvaluacion']
        assert len(criteria) == crit_count
        current = None
        local_codes = []
        for criterion in criteria:
            code = criterion['codigoOficial']
            number = code.split('.')[0]
            if number != current:
                stream.take('Competencia específica ' + number)
                stream.period()
                current = number
            start = stream.position
            stream.take(code)
            stream.period()
            text = criterion['texto']['es']
            if document['materia']['codigo'] == 'CA' and criterion['id'] == 'cri-2-c2-4-7':
                assert text.endswith('.')
                text = text[:-1]
            stream.take(published(text))
            assert criterion['competenciaEspecificaRef'] == 'ce-' + number and not criterion['saberesBasicosRefs']
            origin(criterion, start)
            identifiers.append(criterion['id'])
            local_codes.append(code)
        assert len(local_codes) == len(set(local_codes))
        stream.take('Contenidos')
        blocks = dev['bloquesSaberes']
        assert len(blocks) == block_count and [b['codigo'] for b in blocks] == [chr(65 + n) for n in range(block_count)]
        assert sum(len(b['saberes']) for b in blocks) == saber_count
        for block in blocks:
            stream.take(block['codigo'])
            stream.period()
            stream.take(block['nombre']['es'])
            stream.period()
            for saber in block['saberes']:
                start = stream.position
                text = saber['texto']['es']
                if saber['id'] in ENDING_IDS:
                    assert text.endswith('.')
                    text = text[:-1]
                stream.take('- ' + published(text))
                assert saber['codigoOficial'] is None
                origin(saber, start)
                identifiers.append(saber['id'])
        total_criteria += crit_count
        total_sabers += saber_count
    assert len(identifiers) == len(set(identifiers))
    pages = stream.pages_since(area_start)
    assert document['fuentes'][0]['paginasMateria'] == {'desde': pages[0], 'hasta': pages[-1]}
    return origins, keys_total, total_criteria, total_sabers


def verify_map(pdf: Path, documents: list[dict]):
    """Lee las 12 filas del anexo IV desde las coordenadas generadas por Poppler."""
    xml = subprocess.check_output(['pdftotext', '-bbox', '-enc', 'UTF-8', '-f', '125', '-l', '125', str(pdf), '-'], text=True, encoding='utf-8')
    words = [(w.text, (float(w.attrib['xMin']) + float(w.attrib['xMax'])) / 2,
              (float(w.attrib['yMin']) + float(w.attrib['yMax'])) / 2)
             for w in ET.fromstring(xml).iter('{http://www.w3.org/1999/xhtml}word')]
    columns = sorted((x, text) for text, x, y in words if text in VALID_KEYS and 180 < y < 200)
    assert len(columns) == 8
    rows = sorted((y, int(text)) for text, x, y in words if text in {'1', '2', '3', '4', '5'} and 225 < x < 230)
    competencies = [ce for doc in documents for ce in doc['competenciasEspecificas']]
    assert len(rows) == len(competencies) == 12
    total = 0
    for (row_y, number), ce in zip(rows, competencies):
        assert ce['codigoOficial'] == str(number)
        marked = sorted(x for text, x, y in words if text == '' and abs(y - row_y) < 3)
        keys = [min(columns, key=lambda col: abs(col[0] - x))[1] for x in marked]
        if ce is documents[1]['competenciasEspecificas'][2]:
            # CL-INF-010: CPSAA aparece en la lista narrativa, pero no en el mapa.
            assert keys == ['CCL', 'CP', 'STEM', 'CC', 'CCEC']
            assert ce['competenciasClaveRefs'] == ['CCL', 'CP', 'STEM', 'CPSAA', 'CC', 'CCEC']
        else:
            assert keys == ce['competenciasClaveRefs'], (number, keys, ce['competenciasClaveRefs'])
        total += len(keys)
    assert total == 63


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packages', type=Path)
    args = parser.parse_args()
    if args.packages:
        sys.path.insert(0, str(args.packages.resolve()))
    import jsonschema

    catalog = json.loads((NORMATIVE / 'catalogo.json').read_text(encoding='utf-8'))
    entry = next(d for d in catalog['documentos'] if d['id'] == SOURCE_ID)
    pdf = NORMATIVE / entry['archivo']
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == entry['sha256']
    schema = json.loads((ROOT / 'schemas/materia.schema.json').read_text(encoding='utf-8'))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    stream = Source([source_body(page) for page in raw_pages(pdf, 39, 124)])
    stream.take('ANEXO III ÁREAS DE LA EDUCACIÓN INFANTIL')
    totals = [0, 0, 0, 0]
    documents = []
    assert {p.stem for p in DATA.glob('*.json')} == {a[0] for a in AREAS}
    for slug, name, expected, counts in AREAS:
        doc = json.loads((DATA / (slug + '.json')).read_text(encoding='utf-8'))
        validator.validate(doc)
        assert doc['schemaVersion'] == '0.10.0' and doc['revision']['fuenteComprobada'] and doc['revision']['estado'] == 'revisado'
        assert doc['territorio'] == 'es-cl' and doc['etapa'] == 'infantil'
        assert doc['vigencia']['entradaEnVigor'] == '2022-10-01' and doc['vigencia']['aplicableDesdeCurso'] == '2022/2023'
        assert [c['ciclo'] for c in doc['materia']['ciclos']] == [1, 2]
        counts = verify(doc, stream, name, expected, counts)
        totals = [left + right for left, right in zip(totals, counts)]
        documents.append(doc)
    assert stream.position == len(stream.text), stream.text[stream.position:stream.position + 200]
    verify_map(pdf, documents)
    print(json.dumps(dict(areas=3, competencias=12, procedencias=totals[0], vinculosClave=totals[1], filasDelMapa=12, discrepanciasNarrativaMapa=1, criterios=totals[2], saberes=totals[3], erroresDeEsquema=0, diferenciasDeCobertura=0), ensure_ascii=False))


if __name__ == '__main__':
    main()
