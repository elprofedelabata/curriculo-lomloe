"""Extrae los dos ámbitos comunes de CFGB de Castilla-La Mancha."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import runpy
import sys
from dataclasses import replace
from pathlib import Path

import fitz


ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / "sources/es-cm/normativa"
DEST = ROOT / "data/es-cm/cfgb/materias"
BASE = "es-cm-eso-cfgb-decreto-82-2022"
FP = "es-cm-cfgb-decreto-78-2024"
AREAS = (
    ("ciencias-aplicadas", "Ciencias Aplicadas", "CA", 251, 259),
    ("comunicacion-y-ciencias-sociales", "Comunicación y Ciencias Sociales", "CCS", 259, 268),
)
COURSE_CODES = {"CA": ("3163", "3164"), "CCS": ("3161", "3162")}
pdf_tools = runpy.run_path(str(ROOT / "scripts/extract-es-cm-eso.py"))
read_lines = pdf_tools["read_lines"]
paragraphs = pdf_tools["paragraphs"]
heading = pdf_tools["heading"]
competencies = pdf_tools["competencies"]
criteria = pdf_tools["criteria"]
knowledge = pdf_tools["knowledge"]
source_metadata = pdf_tools["source_metadata"]


def extract() -> list[dict]:
    catalog = json.loads((NORMATIVE / "catalogo.json").read_text(encoding="utf-8"))
    sources = {item["id"]: item for item in catalog["documentos"]}
    for source_id in (BASE, FP):
        source = sources[source_id]
        assert hashlib.sha256((NORMATIVE / source["archivo"]).read_bytes()).hexdigest() == source["sha256"]
    result = []
    with fitz.open(NORMATIVE / sources[BASE]["archivo"]) as pdf:
        lines = read_lines(pdf, 251, 269)
        for index, (slug, name, code, first, last) in enumerate(AREAS):
            next_title = AREAS[index + 1][1] if index + 1 < len(AREAS) else "Anexo VI"
            area = lines[heading(lines, name) + 1:heading(lines, next_title)]
            assert (area[0].page, area[-1].page) == (first, last)
            intro_end = heading(area, "Competencias específicas")
            criteria_start = heading(area, "Criterios de evaluación")
            saber_start = heading(area, "Saberes básicos")
            intro = paragraphs(area[:intro_end])
            if code == "CA":
                old, new = "con las que estos se vinculan directamente", "con los que estas se vinculan directamente"
                assert sum(text.count(old) for text in intro) == 1
                intro = [text.replace(old, new) for text in intro]
            ce_lines = area[intro_end + 1:criteria_start]
            if code == "CCS":
                assert sum(line.text.count("salida: CL3,") for line in ce_lines) == 1
                ce_lines = [replace(line, text=line.text.replace("salida: CL3,", "salida: CCL3,")) for line in ce_lines]
            ce = competencies(ce_lines, code)
            if code == "CCS":
                description = ce[5]["descripcion"]["es"]
                assert sum(text.count("desde un lectura") for text in description) == 1
                ce[5]["descripcion"]["es"] = [text.replace("desde un lectura", "desde una lectura") for text in description]
            # Dos viñetas del bloque C aparecen pegadas al texto en la edición.
            saber_lines = [replace(line, text=re.sub(r"^-(?=\S)", "- ", line.text)) for line in area[saber_start + 1:]]
            developments = []
            for course in (1, 2):
                course_criteria = criteria(area[criteria_start + 1:saber_start], code, course, len(ce))
                if code == "CCS":
                    criterion, = (item for item in course_criteria if item["codigoOficial"] == "2.2")
                    assert "contra el cambio el climático" in criterion["texto"]["es"]
                    criterion["texto"]["es"] = criterion["texto"]["es"].replace("contra el cambio el climático", "contra el cambio climático")
                blocks = knowledge(saber_lines, code, course)
                saber = blocks[0]["saberes"][1 if code == "CA" else 3]
                text = saber["texto"]["es"]
                assert text.endswith("generados, entre otros)" if code == "CA" else "España y Castilla-La Mancha")
                saber["texto"]["es"] = text + "."
                developments.append({"curso": course, "criteriosEvaluacion": course_criteria, "bloquesSaberes": blocks})
            result.append({
                "$schema": "../../../../schemas/materia.schema.json", "schemaVersion": "0.8.0",
                "id": f"es-cm.cfgb.{slug}", "territorio": "es-cm", "etapa": "cfgb",
                "materia": {"codigo": code, "nombre": {"es": name},
                            "cursos": [{"curso": course, "caracter": "ambito",
                                        "codigoOficial": COURSE_CODES[code][course - 1]}
                                       for course in (1, 2)]},
                "vigencia": {"entradaEnVigor": "2022-07-15", "aplicableDesdeCurso": "2022/2023", "hasta": None, "estado": "vigente"},
                "fuentes": [source_metadata(sources[BASE], first, last, "V"), source_metadata(sources[FP], 8, 19)],
                "introduccion": {"es": intro}, "competenciasEspecificas": ce, "desarrollos": developments,
                "revision": {"estado": "revisado", "fuenteComprobada": True, "fechaUltimaRevision": "2026-12-01",
                             "metodo": "Extracción de texto y coordenadas del PDF y contraste independiente con Poppler.",
                             "notas": [
                                 "La abreviatura del ámbito y los identificadores individuales de saberes son internos. Se conservan las letras de bloque y los números de apartado publicados.",
                                 "El anexo V publica un currículo común para el ciclo. Los criterios y saberes se reproducen en ambos cursos para representar su aplicación, con identificadores internos distintos por curso.",
                                 "La distribución del currículo común entre los cursos corresponde a la programación de los centros. La presencia de un elemento en ambos desarrollos indica su pertenencia al marco común del ciclo.",
                                 "Los descriptores se vinculan a las competencias específicas. Los criterios y los saberes se publican por separado.",
                                 "El Decreto 82/2022 se implanta en primero en 2022/2023 y en segundo en 2023/2024. El Decreto 78/2024 remite al mismo currículo completo y actualiza la organización y los horarios desde 2024/2025 en primero y 2025/2026 en segundo.",
                             ]},
            })
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for document in extract():
        counts = [[development["curso"], len(development["criteriosEvaluacion"]),
                   sum(len(node["saberes"]) for block in development["bloquesSaberes"]
                       for node in block.get("apartados", [block]))] for development in document["desarrollos"]]
        print(json.dumps({"materia": document["materia"]["nombre"]["es"],
                          "competencias": len(document["competenciasEspecificas"]), "cursos": counts}, ensure_ascii=False))
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            path = DEST / (document["id"].rsplit(".", 1)[-1] + ".json")
            path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
