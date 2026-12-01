"""Coteja los dos ámbitos comunes de CFGB de Castilla-La Mancha con Poppler."""

from __future__ import annotations

import argparse
import json
import re
import runpy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / "sources/es-cm/normativa"
DATA = ROOT / "data/es-cm/cfgb/materias"
BASE = "es-cm-eso-cfgb-decreto-82-2022"
FP = "es-cm-cfgb-decreto-78-2024"
AREAS = (
    ("ciencias-aplicadas", "Ciencias Aplicadas", "CA", 18, 56,
     (("A", 6), ("B", 6), ("C", 4), ("D", 3), ("E", 6), ("F", 3),
      ("G", 6), ("H", 5), ("I", 7), ("J", 5), ("K", 5))),
    ("comunicacion-y-ciencias-sociales", "Comunicación y Ciencias Sociales", "CCS", 26, 62,
     (("A", 20), ("B", 28), ("C", 14))),
)
pdf_tools = runpy.run_path(str(ROOT / "scripts/audit-es-cm-eso.py"))
Source = pdf_tools["Source"]
raw_pages = pdf_tools["raw_pages"]
compact = pdf_tools["compact"]
PROFILE = re.compile(r"\b(?:CCL|CP|STEM|CD|CPSAA|CCEC|CC|CE)\d+\b")


def verify(source: Source, document: dict, config: tuple, valid_codes: set[str]) -> tuple[int, int]:
    _, name, code, criterion_count, saber_count, block_counts = config
    area_start = source.position
    source.heading(name)
    if code == "CA":
        assert sum(text.count("con los que estas se vinculan directamente")
                   for text in document["introduccion"]["es"]) == 1
    for paragraph in document["introduccion"]["es"]:
        if code == "CA":
            paragraph = paragraph.replace("con los que estas se vinculan directamente", "con las que estos se vinculan directamente")
        source.take(paragraph)
    source.heading("Competencias específicas")
    ce = document["competenciasEspecificas"]
    assert [item["codigoOficial"] for item in ce] == [str(i) for i in range(1, 9)]
    ids = [item["id"] for item in ce]
    descriptors = 0
    for item in ce:
        start = source.position
        number = item["codigoOficial"]
        source.take(f'{number}. {item["enunciado"]["es"]}')
        if (code, number) == ("CCS", "6"):
            assert sum(text.count("desde una lectura") for text in item["descripcion"]["es"]) == 1
        for paragraph in item["descripcion"]["es"]:
            if (code, number) == ("CCS", "6"):
                paragraph = paragraph.replace("desde una lectura", "desde un lectura")
            source.take(paragraph)
        source.take("Esta competencia específica se conecta con los siguientes descriptores del Perfil de salida:")
        refs = item["descriptoresOperativosRefs"]
        assert refs and set(refs) <= valid_codes and len(refs) == len(set(refs))
        descriptors += len(refs)
        for ref in refs:
            source.prefix(r"[,;]?(?:y)?")
            source.take("CL3" if (code, number, ref) == ("CCS", "4", "CCL3") else ref)
        source.take(".")
        source.check_origin(item, start)
    course_codes = ("3163", "3164") if code == "CA" else ("3161", "3162")
    assert document["materia"]["cursos"] == [
        {"curso": course, "caracter": "ambito", "codigoOficial": official}
        for course, official in zip((1, 2), course_codes, strict=True)
    ]
    first, second = document["desarrollos"]
    assert (first["curso"], second["curso"]) == (1, 2)
    for key in ("criteriosEvaluacion", "bloquesSaberes"):
        serialized = json.dumps(first[key], ensure_ascii=False)
        expected = serialized.replace('"cri-1-', '"cri-2-').replace(f'"{code}.1.', f'"{code}.2.')
        assert second[key] == json.loads(expected), (code, key)
    source.heading("Criterios de evaluación")
    criteria = first["criteriosEvaluacion"]
    assert len(criteria) == criterion_count
    active = None
    for criterion in criteria:
        number = criterion["codigoOficial"]
        parent = number.split(".")[0]
        if active != parent:
            source.heading(f"Competencia específica {parent}")
            active = parent
        start = source.position
        source.heading(number)
        text = criterion["texto"]["es"]
        if (code, number) == ("CCS", "2.2"):
            assert "contra el cambio climático" in text
            text = text.replace("contra el cambio climático", "contra el cambio el climático")
        source.take(text)
        assert criterion["competenciaEspecificaRef"] == "ce-" + parent and criterion["saberesBasicosRefs"] == []
        source.check_origin(criterion, start)
        ids.append(criterion["id"])
    source.heading("Saberes básicos")
    count = 0
    blocks = first["bloquesSaberes"]
    assert [block["codigo"] for block in blocks] == [letter for letter, _ in block_counts]
    for block, (_, expected_count) in zip(blocks, block_counts, strict=True):
        source.heading(block["codigo"] + "." + block["nombre"]["es"])
        block_count = 0
        if (code, block["codigo"]) == ("CCS", "B"):
            assert [node["codigo"] for node in block["apartados"]] == ["1", "2", "3", "4"]
            assert [len(node["saberes"]) for node in block["apartados"]] == [5, 13, 6, 4]
        for node in block.get("apartados", [block]):
            if node is not block:
                source.heading(node["codigo"] + "." + node["nombre"]["es"])
            for saber in node["saberes"]:
                start = source.position
                text = saber["texto"]["es"]
                if saber["id"] in {"CA.1.A.02", "CCS.1.A.04"}:
                    assert text.endswith(".")
                    text = text[:-1]
                source.take("-" + text)
                source.check_origin(saber, start)
                assert saber["codigoOficial"] is None
                ids.append(saber["id"])
                count += 1
                block_count += 1
        assert block_count == expected_count, (code, block["codigo"], block_count)
    assert count == saber_count
    ids += [item["id"] for item in second["criteriosEvaluacion"]]
    ids += [saber["id"] for block in second["bloquesSaberes"]
            for node in block.get("apartados", [block]) for saber in node["saberes"]]
    assert len(ids) == len(set(ids))
    pages = source.pages_since(area_start)
    assert document["fuentes"][0]["id"] == BASE
    assert document["fuentes"][0]["paginasMateria"] == {"desde": pages[0], "hasta": pages[-1]}
    assert document["fuentes"][1]["id"] == FP
    return len(ids), descriptors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", type=Path)
    args = parser.parse_args()
    if args.packages:
        sys.path.insert(0, str(args.packages.resolve()))
    import jsonschema

    catalog = json.loads((NORMATIVE / "catalogo.json").read_text(encoding="utf-8"))
    files = {item["id"]: NORMATIVE / item["archivo"] for item in catalog["documentos"]}
    schema = json.loads((ROOT / "schemas/materia.schema.json").read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    source = Source(raw_pages(files[BASE], 251, 269), 251)
    source.take("Anexo V")
    source.heading("Ámbitos de Ciclos Formativos de Grado Básico")
    profile = "\n".join(raw_pages(files[BASE], 24, 33))
    valid_codes = set(PROFILE.findall(profile))
    assert len(valid_codes) == 34
    fp_text = compact(raw_pages(files[FP], 8, 8)[0])
    assert "cuyoscurrículoscompletosparaCastilla-LaManchaseestablecenenelanexoVdelDecreto82/2022" in fp_text
    timetable = compact(raw_pages(files[FP], 10, 10)[0])
    for label in ("3163. Ciencias aplicadas I", "3164. Ciencias aplicadas II.",
                  "3161. Comunicación y Ciencias Sociales I", "3162. Comunicación y ciencias sociales II."):
        assert compact(label) in timetable, label
    elements = descriptors = 0
    for config in AREAS:
        document = json.loads((DATA / f"{config[0]}.json").read_text(encoding="utf-8"))
        validator.validate(document)
        try:
            origins, refs = verify(source, document, config, valid_codes)
        except AssertionError as error:
            raise AssertionError(f"{config[0]}: {error}") from error
        elements += origins
        descriptors += refs
    assert source.text.startswith("AnexoVI", source.position)
    assert elements == 340
    print(json.dumps({"ambitos": len(AREAS), "elementosCotejados": elements,
                      "referenciasDeDescriptor": descriptors, "erroresDeEsquema": 0}))


if __name__ == "__main__":
    main()
