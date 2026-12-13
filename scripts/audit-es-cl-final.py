"""Auditoría transversal de Castilla y León, sin modificar los datos.

Complementa, sin sustituir, los nueve cotejos de texto y mapas de las etapas.
Comprueba también los límites y separaciones corregidos en la auditoría final.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

import fitz

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {"infantil": 3, "primaria": 10, "eso": 39, "bachillerato": 48, "cfgb": 2}
KEYS = {"CCL", "CP", "STEM", "CD", "CPSAA", "CC", "CE", "CCEC"}
COMMON = {f"{p}{i}" for p, n in [("CCL", 5), ("CP", 3), ("STEM", 5), ("CD", 5), ("CC", 4), ("CE", 3)] for i in range(1, n + 1)}
COMPULSORY = COMMON | {f"CPSAA{i}" for i in range(1, 6)} | {f"CCEC{i}" for i in range(1, 5)}
BACH = COMMON | {"CPSAA1.1", "CPSAA1.2", "CPSAA2", "CPSAA3.1", "CPSAA3.2", "CPSAA4", "CPSAA5", "CCEC1", "CCEC2", "CCEC3.1", "CCEC3.2", "CCEC4.1", "CCEC4.2"}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        assert key not in result, f"Clave JSON repetida: {key}"
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def nodes(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from nodes(item)
    elif isinstance(value, list):
        for item in value:
            yield from nodes(item)


def final_corrections(files):
    """Regresiones sobre la estructura publicada y las palabras que se separaron."""
    documents = {p.relative_to(ROOT).as_posix(): read(p) for p in files}
    for slug, counts in [('literatura-universal', [8, 6, 9]), ('taller-de-artes-plasticas', [5, 15, 17, 9])]:
        doc = documents[f'data/es-cl/eso/materias/{slug}.json']
        blocks = doc['desarrollos'][0]['bloquesSaberes']
        assert [b['codigo'] for b in blocks] == [chr(65 + i) for i in range(len(counts))]
        assert [len(b['saberes']) for b in blocks] == counts, slug
    chinese = documents['data/es-cl/eso/materias/lengua-y-cultura-china.json']
    topic = re.compile(r'Orden básico del chino|Expresión de|Afirmación:|Negación\s*\(|Interrogación\s*\(|Exclamación:')
    for development, count in zip(chinese['desarrollos'], [14, 16, 24, 28]):
        contents = development['bloquesSaberes'][-1]['saberes']
        assert len(contents) == count
        assert all(topic.match(s['texto']['es']) and len(topic.findall(s['texto']['es'])) == 1 for s in contents)
        assert all(s['texto']['es'].count('(') == s['texto']['es'].count(')') for s in contents)
    detail = read(ROOT / 'sources/es-cl/AUDITORIA-DETALLE.json')
    boundaries = 0
    for proposal in detail['espacios']['propuestas']:
        value = documents[proposal['archivo']]
        for key in proposal['ruta'].strip('/').split('/'):
            value = value[int(key)] if isinstance(value, list) else value[key]
        for offset, position in enumerate(proposal['posicionesSinEspacio']):
            expected = proposal['textoPropuesto']
            boundary = position + offset
            left = re.search(r'(\w+)\W*$', expected[:boundary])
            right = re.match(r'\W*(\w+)', expected[boundary + 1:])
            assert left and right, (proposal['archivo'], position)
            pattern = re.escape(expected[left.start():boundary]) + r'\s+' + re.escape(expected[boundary + 1:boundary + 1 + right.end()]) + r'(?!\w)'
            assert re.search(pattern, value), (proposal['archivo'], proposal['ruta'], left[1], right[1])
            boundaries += 1
    assert boundaries == 128
    for proposal in detail['parentesisLenguas']['propuestas']:
        item = next(n for n in nodes(documents[proposal['archivo']]) if n.get('id') == proposal['id'])
        text = item['texto']['es']
        assert text.count('(') == text.count(')'), proposal['id']
    mapping = read(ROOT / 'sources/es-cl/CORRESPONDENCIA-IDENTIFICADORES.json')
    assert len(mapping['contenidos']) == 93
    for item in mapping['contenidos']:
        current_ids = {n['id'] for n in nodes(documents[item['archivo']]) if 'id' in n}
        assert item['actuales'] and set(item['actuales']) <= current_ids, item
    return dict(bloquesRestituidos=3, parrafosChino=82, separaciones=boundaries, unidadesConParentesis=23, correspondencias=len(mapping['contenidos']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", type=Path, help="Carpeta adicional que contiene jsonschema")
    parser.add_argument("--report", type=Path, help="Resumen JSON de las comprobaciones")
    args = parser.parse_args()
    if args.packages:
        sys.path.insert(0, str(args.packages.resolve()))
    from jsonschema import Draft202012Validator

    schema = Draft202012Validator(read(ROOT / "schemas/materia.schema.json"))
    catalog = read(ROOT / "sources/es-cl/normativa/catalogo.json")
    inventory = read(ROOT / "sources/es-cl/inventario.json")
    assert catalog["territorio"] == inventory["territorio"] == "es-cl"
    sources = {item["id"]: item for item in catalog["documentos"]}
    assert len(sources) == len(catalog["documentos"]) == 9
    for source in sources.values():
        path = ROOT / "sources/es-cl/normativa" / source["archivo"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source["sha256"], path
        with fitz.open(path) as pdf:
            assert len(pdf) == source["paginas"], path

    files = sorted((ROOT / "data/es-cl").glob("*/materias/*.json"))
    indexed = [item for item in inventory["curriculos"] if Path(item.get("jsonPath", "")).parent.name == "materias"]
    assert all(item["estado"] == "revisado" for item in indexed)
    assert len(indexed) == len(files) == sum(EXPECTED.values())
    by_path = {item["jsonPath"]: item for item in indexed}
    assert len(by_path) == len(indexed)
    assert set(by_path) == {path.relative_to(ROOT).as_posix() for path in files}
    open_items = [item for item in inventory["curriculos"] if item not in indexed]
    assert len(open_items) == 1 and open_items[0]["estado"] == "documentado"
    fiche_path = ROOT / "data/es-cl/eso/optativas-abiertas.json"
    fiche = read(fiche_path)
    Draft202012Validator(read(ROOT / "schemas/optativas-abiertas.schema.json")).validate(fiche)
    assert fiche["fuenteId"] in sources and len(fiche["optativas"]) == 1
    assert fiche["optativas"][0]["cursos"] == [4]

    totals = {stage: Counter() for stage in EXPECTED}
    global_ids = set()
    for path in files:
        doc = read(path)
        schema.validate(doc)
        rel = path.relative_to(ROOT).as_posix()
        stage = doc["etapa"]
        assert doc["territorio"] == "es-cl" and path.parts[-3] == stage, rel
        assert doc["id"] not in global_ids, rel
        global_ids.add(doc["id"])
        assert (path.parent / doc["$schema"]).resolve() == (ROOT / "schemas/materia.schema.json").resolve(), rel
        assert doc["revision"]["estado"] == "revisado" and doc["revision"]["fuenteComprobada"], rel
        assert by_path[rel]["etapa"] == stage, rel
        local_sources = {item["id"]: item for item in doc["fuentes"]}
        assert len(local_sources) == len(doc["fuentes"]), rel
        for identifier, source in local_sources.items():
            original = sources[identifier]
            assert stage in original["etapas"], rel
            for key, source_key in [("titulo", "titulo"), ("urlOficial", "urlOficial"), ("fechaPublicacion", "fechaPublicacion"), ("cve", "codigoBocyl")]:
                assert source[key] == original[source_key], (rel, key)
            interval = source["paginasMateria"]
            assert 1 <= interval["desde"] <= interval["hasta"] <= original["paginas"], rel

        items = list(nodes(doc))
        ids = [item["id"] for item in items if "procedencia" in item and "id" in item]
        assert len(ids) == len(set(ids)), (rel, "id repetido")
        ce_ids = {item["id"] for item in doc["competenciasEspecificas"]}
        stats = totals[stage]
        stats.update(archivos=1, competencias=len(ce_ids), desarrollos=len(doc["desarrollos"]))
        development_keys = set()
        for development in doc["desarrollos"]:
            key = tuple(development.get(k) for k in ("curso", "ciclo", "cursoEnCiclo")) + (development.get("variante", {}).get("codigo"),)
            assert key not in development_keys, (rel, key)
            development_keys.add(key)
            contents = {item["id"] for item in nodes(development["bloquesSaberes"]) if "texto" in item and "id" in item}
            stats.update(criterios=len(development["criteriosEvaluacion"]), saberes=len(contents))
            for criterion in development["criteriosEvaluacion"]:
                assert criterion["competenciaEspecificaRef"] in ce_ids, (rel, criterion["id"])
                assert set(criterion["saberesBasicosRefs"]) <= contents, (rel, criterion["id"])
            for item in development.get("bloquesCompetenciales", []):
                assert item["competenciaEspecificaRef"] in ce_ids, rel
        for field, singular in [("cursos", "curso"), ("ciclos", "ciclo")]:
            if field in doc["materia"]:
                offered = [item[singular] for item in doc["materia"][field]]
                assert len(offered) == len(set(offered)), rel
                assert set(offered) == {item[singular] for item in doc["desarrollos"]}, rel
                assert set(by_path[rel][field]) == set(offered), rel

        valid = BACH if stage == "bachillerato" else COMPULSORY
        for item in items:
            assert not any(re.search(r"incidenc", key, re.I) for key in item), (rel, "incidencias en el JSON")
            refs = item.get("descriptoresOperativosRefs", [])
            assert len(refs) == len(set(refs)) and set(refs) <= valid, (rel, refs)
            keys = item.get("competenciasClaveRefs", [])
            assert len(keys) == len(set(keys)) and set(keys) <= KEYS, (rel, keys)
            stats.update(descriptores=len(refs), competenciasClave=len(keys))
            if "procedencia" in item:
                origin = item["procedencia"]
                source = local_sources[origin["fuenteRef"]]
                pages = origin["paginas"]
                assert pages == sorted(set(pages)), (rel, pages)
                assert all(source["paginasMateria"]["desde"] <= page <= source["paginasMateria"]["hasta"] for page in pages), (rel, pages)
                stats.update(procedencias=1)

    for stage, expected in EXPECTED.items():
        assert totals[stage]["archivos"] == expected, stage
    incident_text = (ROOT / "incidencias/es-cl.md").read_text(encoding="utf-8")
    decisions = re.findall(r"^\| \[([XxN? ])\] \| (CL-(?:INF|PRIM|ESO|BACH|CFGB)-\d{3}) \|", incident_text, re.M)
    assert len(decisions) == len({identifier for _, identifier in decisions}) == 281
    assert all(state.upper() == "X" for state, _ in decisions)
    for prefix, count in [("INF", 19), ("PRIM", 27), ("ESO", 86), ("BACH", 127), ("CFGB", 22)]:
        assert [identifier for _, identifier in decisions if identifier.startswith(f"CL-{prefix}-")] == [f"CL-{prefix}-{i:03d}" for i in range(1, count + 1)]
    result = dict(territorio="es-cl", etapas=totals, documentosNormativos=len(sources), fichasAbiertas=len(open_items), decisionesConfirmadas=len(decisions), correccionesFinales=final_corrections(files))
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
