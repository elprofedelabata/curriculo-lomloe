"""Extrae las materias de Bachillerato de Castilla-La Mancha."""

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
DEST = ROOT / "data/es-cm/bachillerato/materias"
BASE = "es-cm-bachillerato-decreto-83-2022"
ERRATA = "es-cm-bachillerato-correccion-decreto-83-2022"
AMENDMENT = "es-cm-bachillerato-decreto-19-2024"
AREAS = (
    ("analisis-musical", "Análisis Musical", "AM", 30, 35, (1, 2), "modalidad"),
    ("anatomia-aplicada", "Anatomía Aplicada", "AA", 35, 40, (1,), "optativa"),
    ("artes-escenicas", "Artes Escénicas", "AE", 40, 47, (1, 2), "modalidad"),
    ("biologia-geologia-y-ciencias-ambientales", "Biología, Geología y Ciencias Ambientales", "BGCA", 47, 53, (1,), "modalidad"),
    ("biologia", "Biología", "BIO", 53, 58, (2,), "modalidad"),
    ("ciencias-generales", "Ciencias Generales", "CG", 58, 64, (2,), "modalidad"),
    ("coro-y-tecnica-vocal", "Coro y Técnica Vocal", "CTV", 64, 69, (1, 2), "modalidad"),
    ("creacion-de-contenidos-artisticos-y-audiovisuales", "Creación de Contenidos Artísticos y Audiovisuales", "CCAA", 69, 75, (2,), "optativa"),
    ("cultura-audiovisual", "Cultura Audiovisual", "CAU", 75, 80, (1,), "modalidad"),
    ("desarrollo-digital", "Desarrollo Digital", "DD", 80, 85, (1,), "optativa"),
    ("dibujo-artistico", "Dibujo Artístico", "DA", 85, 94, (1, 2), "modalidad"),
    ("dibujo-tecnico-aplicado-a-las-artes-plasticas-y-al-diseno", "Dibujo Técnico Aplicado a las Artes Plásticas y al Diseño", "DTAAPD", 94, 99, (1, 2), "modalidad"),
    ("dibujo-tecnico", "Dibujo Técnico", "DT", 99, 104, (1, 2), "modalidad"),
    ("diseno", "Diseño", "DIS", 104, 110, (2,), "modalidad"),
    ("economia-emprendimiento-y-actividad-empresarial", "Economía, Emprendimiento y Actividad Empresarial", "EEAE", 110, 115, (1,), "modalidad"),
    ("economia", "Economía", "ECO", 115, 120, (1,), "modalidad"),
    ("educacion-fisica", "Educación Física", "EF", 120, 127, (1,), "obligatoria"),
    ("empresa-y-diseno-de-modelos-de-negocio", "Empresa y Diseño de Modelos de Negocio", "EDMN", 127, 132, (2,), "modalidad"),
    ("filosofia", "Filosofía", "FIL", 132, 139, (1,), "obligatoria"),
    ("fisica-y-quimica", "Física y Química", "FYQ", 139, 145, (1,), "modalidad"),
    ("fisica", "Física", "FIS", 145, 150, (2,), "modalidad"),
    ("fundamentos-artisticos", "Fundamentos Artísticos", "FA", 150, 156, (2,), "modalidad"),
    ("fundamentos-de-administracion-y-gestion", "Fundamentos de Administración y Gestión", "FAG", 156, 160, (2,), "optativa"),
    ("geografia", "Geografía", "GEO", 160, 166, (2,), "modalidad"),
    ("geologia-y-ciencias-ambientales", "Geología y Ciencias Ambientales", "GCA", 167, 173, (2,), "modalidad"),
    ("griego", "Griego", "GR", 173, 183, (1, 2), "modalidad"),
    ("historia-de-espana", "Historia de España", "HE", 183, 191, (2,), "obligatoria"),
    ("historia-de-la-musica-y-de-la-danza", "Historia de la Música y de la Danza", "HMD", 191, 195, (2,), "modalidad"),
    ("historia-del-arte", "Historia del Arte", "HA", 195, 202, (2,), "modalidad"),
    ("historia-del-mundo-contemporaneo", "Historia del Mundo Contemporáneo", "HMC", 202, 210, (1,), "modalidad"),
    ("historia-de-la-filosofia", "Historia de la Filosofía", "HF", 210, 216, (2,), "obligatoria"),
    ("investigacion-y-desarrollo-cientifico", "Investigación y Desarrollo Científico", "IDC", 216, 220, (2,), "optativa"),
    ("latin", "Latín", "LAT", 220, 230, (1, 2), "modalidad"),
    ("lengua-castellana-y-literatura", "Lengua Castellana y Literatura", "LCL", 230, 244, (1, 2), "obligatoria"),
    ("lenguaje-y-practica-musical", "Lenguaje y Práctica Musical", "LPM", 244, 248, (1,), "modalidad"),
    ("lengua-extranjera", "Lengua Extranjera", "LE", 248, 259, (1, 2), "obligatoria"),
    ("literatura-dramatica", "Literatura Dramática", "LD", 259, 265, (2,), "modalidad"),
    ("literatura-universal", "Literatura Universal", "LU", 265, 271, (1,), "modalidad"),
    ("matematicas-aplicadas-a-las-ciencias-sociales", "Matemáticas Aplicadas a las Ciencias Sociales", "MACS", 271, 281, (1, 2), "modalidad"),
    ("matematicas-generales", "Matemáticas Generales", "MG", 281, 289, (1,), "modalidad"),
    ("matematicas", "Matemáticas", "MAT", 289, 300, (1, 2), "modalidad"),
    ("movimientos-culturales-y-artisticos", "Movimientos Culturales y Artísticos", "MCA", 300, 305, (2,), "modalidad"),
    ("proyectos-artisticos-de-musica-danza-y-arte-dramatico", "Proyectos Artísticos de Música, Danza y Arte Dramático", "PAMDA", 305, 309, (2,), "optativa"),
    ("proyectos-artisticos", "Proyectos Artísticos", "PA", 309, 313, (1,), "modalidad"),
    ("psicologia", "Psicología", "PSI", 313, 317, (1,), "optativa"),
    ("quimica", "Química", "QUI", 317, 324, (2,), "modalidad"),
    ("tecnicas-de-expresion-grafico-plastica", "Técnicas de Expresión Gráfico-plástica", "TEGP", 324, 329, (2,), "modalidad"),
    ("tecnologia-e-ingenieria", "Tecnología e Ingeniería", "TI", 329, 337, (1, 2), "modalidad"),
    ("volumen", "Volumen", "VOL", 337, 341, (1,), "modalidad"),
    ("union-europea", "Unión Europea", "UE", 6, 10, (1,), "optativa"),
)
OFFICIAL_CODES = {
    ("BIO", 1): {"CEC4": "CCEC3.2"},
    ("CG", 3): {"CEC1": "CCEC1"},
    ("CG", 5): {"CEC1": "CCEC1"},
    ("DTAAPD", 1): {"CCE1": "CCEC1", "CCE2": "CCEC2"},
    ("DTAAPD", 2): {"CCE3": "CCEC3.1", "CCE4": "CCEC3.2", "CCE5": "CCEC4.1", "CCE6": "CCEC4.2"},
    ("DTAAPD", 3): {"CCE3": "CCEC3.1", "CCE4": "CCEC3.2", "CCE5": "CCEC4.1", "CCE6": "CCEC4.2"},
    ("DTAAPD", 4): {"CCE4": "CCEC3.2", "CCE5": "CCEC4.1", "CCE6": "CCEC4.2"},
    ("DTAAPD", 5): {"CCE3": "CCEC3.1", "CCE5": "CCEC4.1", "CCE6": "CCEC4.2"},
    ("DT", 5): {"CD1": "DC1", "CPSAA1": None, "CCEC4": "CCECC3.2"},
    ("FIS", 6): {"stem2": "STEM2", "stem5": "STEM5", "ce1": "CE1"},
    ("GEO", 3): {"CEC1": "CCEC1"},
    ("HE", 6): {"CEC1": "CCEC1", "CEC2": "CCEC2"},
    ("HE", 7): {"CEC1": "CCEC1", "CEC2": "CCEC2"},
}
EDITORIAL_CODES = {
    ("AE", 3): {"CCE3": "CCEC3.2"},
    ("AE", 4): {"CPAAA6": None},
    ("CCAA", 2): {"CPSAA1": None},
    ("CCAA", 4): {"CPSAA1": None},
    ("CAU", 1): {"CCEC3": "CCEC3.1"},
    ("CAU", 4): {"CCE5": "CCEC4.1"},
    ("DD", 3): {"CCL3.1": "CCL3"},
    ("DT", 3): {"STEAM3": "STEM3"},
    ("DT", 5): {"DC1": "CD1", "CCECC3.2": "CCEC3.2"},
    ("FAG", 5): {"CPSAA1": None},
    ("HMD", 4): {"CCEL3": "CCL3"},
    ("PSI", 1): {"CPSAA1": None},
    ("TEGP", 4): {"CCE3": "CCEC3.1"},
}
DESCRIPTOR = re.compile(r"[A-Za-z]+\d+(?:\.\d+)?")
REFERENCE = re.compile(r"^Esta competencia específica se (?:conecta|relaciona) con los siguientes descriptores:\s*")

# La maquetación del DOCM y las estructuras de criterios y saberes son comunes a ESO.
pdf_tools = runpy.run_path(str(ROOT / "scripts/extract-es-cm-eso.py"))
read_lines = pdf_tools["read_lines"]
joined = pdf_tools["joined"]
paragraphs = pdf_tools["paragraphs"]
origin = pdf_tools["origin"]
criteria = pdf_tools["criteria"]
knowledge = pdf_tools["knowledge"]
source_metadata = pdf_tools["source_metadata"]


def heading(lines: list, text: str) -> int:
    positions = [index for index, line in enumerate(lines)
                 if line.text[0].isupper() and line.text.rstrip(".:").casefold() == text.casefold()]
    assert len(positions) == 1, (text, positions)
    return positions[0]


def area_heading(lines: list, title: str, page: int) -> int:
    positions = [index for index, line in enumerate(lines) if line.page == page
                 and line.text.lstrip("«").rstrip(".:") == title and
                 (line.paragraph_start or index == 0 or lines[index - 1].page != page)]
    assert len(positions) == 1, (title, page, positions)
    return positions[0]


def design_amendment(pdf: fitz.Document) -> list[str]:
    lines = read_lines(pdf, 6, 6)
    start, = (i for i, line in enumerate(lines) if line.text.startswith("«3. Analizar de manera crítica"))
    end = next(i for i in range(start, len(lines)) if lines[i].text.endswith("propaganda.»"))
    corrected = paragraphs(lines[start:end + 1])
    assert len(corrected) == 2
    return [corrected[0].removeprefix("«"), corrected[1].removesuffix("»")]


def competencies(lines: list, code: str, design: list[str], latin: str) -> list[dict]:
    starts = [index for index, line in enumerate(lines) if re.match(r"^\d+\.\s+", line.text)]
    assert starts and starts[0] == 0, (code, starts)
    result = []
    for number, (start, end) in enumerate(zip(starts, starts[1:] + [len(lines)]), 1):
        segment = lines[start:end]
        assert segment[0].text.startswith(f"{number}. "), (code, segment[0])
        ref_start, = (index for index, line in enumerate(segment) if REFERENCE.match(line.text))
        statement, *description = paragraphs(segment[:ref_start])
        assert description, (code, statement)
        if code == "CG" and number == 2:
            assert "los procesos del entorno y explicarlos," in statement
            statement = statement.replace("los procesos del entorno y explicarlos,", "los procesos del entorno,")
        if code == "DIS" and number == 3:
            assert "opinió1onde" in statement and statement.endswith("de la propaganda.")
            statement = design[0]
            description = [design[1], *[text.replace("como aplicaros en", "como aplicarlos en") for text in description]]
        if (code, number) == ("HE", 5):
            assert sum(text.count("el golpe de estado que supuso su fin") for text in description) == 1
            description = [text.replace("el golpe de estado que supuso su fin", "el golpe de Estado que supuso su fin")
                           for text in description]
        if (code, number) == ("LAT", 1):
            assert description[2].startswith("Asimismo, con la práctica progresiva") and "vocabulario griego" in description[2]
            description[2] = latin
        raw = REFERENCE.sub("", joined(segment[ref_start:]), count=1)
        refs = DESCRIPTOR.findall(raw)
        assert refs and not re.sub(r"\by\b", "", DESCRIPTOR.sub("", raw)).strip(" ,.\t"), (code, number, raw)
        for rules in (OFFICIAL_CODES, EDITORIAL_CODES):
            for old, new in rules.get((code, number), {}).items():
                assert refs.count(old) == 1, (code, number, refs)
                at = refs.index(old)
                if new:
                    refs[at] = new
                else:
                    refs.pop(at)
        assert len(refs) == len(set(refs)), (code, number, refs)
        result.append({
            "id": f"ce-{number}", "codigoOficial": str(number),
            "enunciado": {"es": statement.removeprefix(f"{number}. ")},
            "descripcion": {"es": description}, "descriptoresOperativosRefs": refs,
            "procedencia": origin(segment),
        })
    return result


def course_criteria(lines: list, code: str, course: int, count: int) -> list[dict]:
    if (code, course) == ("TI", 1):
        # El PDF sitúa el encabezado de la CE 4 en la misma línea que el criterio 3.2.
        tail = " Competencia específica 4."
        index, = (i for i, line in enumerate(lines) if line.text.startswith("3.2 ") and line.text.endswith(tail))
        line = lines[index]
        lines = [*lines[:index], replace(line, text=line.text.removesuffix(tail)),
                 replace(line, text=tail.strip(), paragraph_start=True), *lines[index + 1:]]
    if (code, course) != ("AE", 2):
        return criteria(lines, code, course, count)
    # Se conservan los dos 4.3 publicados y se distingue el segundo con un ID interno.
    index, = (i for i, line in enumerate(lines) if line.text.startswith("4.3 Adaptar, mezclar o actualizar"))
    assert lines[index].page == 46
    distinct = [*lines[:index], replace(lines[index], text="4.5" + lines[index].text[3:]), *lines[index + 1:]]
    result = criteria(distinct, code, course, count)
    duplicate, = (item for item in result if item["codigoOficial"] == "4.5")
    duplicate.update(codigoOficial="4.3", id="cri-2-4-3-b")
    return result


def classical_knowledge(lines: list, code: str, course: int) -> list[dict]:
    roman = ("I", "II", "III", "IV", "V")
    marked = []
    for line in lines:
        text = line.text
        if match := re.fullmatch(r"(I|II|III|IV|V)\.\s+(.+)", text):
            text = chr(65 + roman.index(match[1])) + ". " + match[2]
        elif match := re.fullmatch(r"([AB])\.\s+(.+)", text):
            text = str(ord(match[1]) - 64) + ". " + match[2]
        elif code == "GR" and line.page == 179 and text.startswith("-Léxico:"):
            text = "- " + text[1:]
        marked.append(replace(line, text=text))
    blocks = knowledge(marked, code, course)
    assert len(blocks) == len(roman)
    for block, numeral in zip(blocks, roman, strict=True):
        block["codigo"] = numeral
        for node in block.get("apartados", [block]):
            if node is not block:
                node["codigo"] = chr(64 + int(node["codigo"]))
    return blocks


def literary_knowledge(lines: list, code: str, course: int) -> list[dict]:
    blocks = []
    node = None
    for line in lines:
        if match := re.fullmatch(r"([A-Z]|\d+(?:\.\d+)?)\.?\s+(.+)", line.text):
            label, title = match.groups()
            node = {"label": label, "title": [replace(line, text=title)], "children": [], "items": []}
            if label.isalpha():
                blocks.append(node)
            elif "." in label:
                parent = blocks[-1]["children"][-1]
                assert label.split(".")[0] == parent["label"], line
                parent["children"].append(node)
            else:
                blocks[-1]["children"].append(node)
        elif match := re.fullmatch(r"[-–−]\s+(.+)", line.text):
            node["items"].append([replace(line, text=match[1])])
        elif node["items"]:
            node["items"][-1].append(line)
        else:
            node["title"].append(line)

    result = []
    for block in blocks:
        number = 0

        def value(node: dict) -> dict:
            nonlocal number
            name = joined(node["title"])
            entry = {"codigo": node["label"], "nombre": {"es": name.rstrip(".")}}
            if node["children"]:
                assert not node["items"], node
                entry["apartados"] = [value(child) for child in node["children"]]
            else:
                entry["saberes"] = []
                for words in node["items"] or [node["title"]]:
                    number += 1
                    entry["saberes"].append({
                        "id": f"{code}.{course}.{block['label']}.{number:02d}",
                        "codigoOficial": None, "texto": {"es": joined(words)}, "procedencia": origin(words),
                    })
            return entry

        result.append(value(block))
    return result


def extract() -> list[dict]:
    catalog = json.loads((NORMATIVE / "catalogo.json").read_text(encoding="utf-8"))
    sources = {item["id"]: item for item in catalog["documentos"]}
    for source_id in (BASE, ERRATA, AMENDMENT):
        source = sources[source_id]
        assert hashlib.sha256((NORMATIVE / source["archivo"]).read_bytes()).hexdigest() == source["sha256"]
    result = []
    with (fitz.open(NORMATIVE / sources[AMENDMENT]["archivo"]) as amended,
          fitz.open(NORMATIVE / sources[BASE]["archivo"]) as pdf):
        design = design_amendment(amended)
        amendment_lines = read_lines(amended, 6, 6)
        start, = (i for i, line in enumerate(amendment_lines) if line.text.startswith("«Asimismo, con la práctica progresiva"))
        latin = joined(amendment_lines[start:start + 3]).removeprefix("«").removesuffix("»")
        assert latin.endswith("base de nuestra civilización.")
        for index, (slug, name, code, first, last, courses, kind) in enumerate(AREAS):
            source_id = AMENDMENT if code == "UE" else BASE
            if source_id == AMENDMENT:
                lines = [replace(line, source=source_id) for line in read_lines(amended, first, last)]
                area = lines[area_heading(lines, name, first) + 1:]
                assert area[-1].text.endswith("oportunidades laborales.»")
                area[-1] = replace(area[-1], text=area[-1].text.removesuffix("»"))
            else:
                next_title, next_page = ("Anexo III", 342) if code == "VOL" else (AREAS[index + 1][1], AREAS[index + 1][3])
                lines = [replace(line, source=source_id) for line in read_lines(pdf, first, next_page)]
                area = lines[area_heading(lines, name, first) + 1:area_heading(lines, next_title, next_page)]
            assert area[-1].page == last, (name, area[-1])
            intro_end = heading(area, "Competencias específicas")
            labels = [f"{name} {ordinal}" for ordinal in ("I", "II")] if len(courses) == 2 else []
            starts = [heading(area, label) for label in labels] if labels else [heading(area, "Criterios de evaluación")]
            ce = competencies(area[intro_end + 1:starts[0]], code, design, latin)
            developments = []
            for course, start, end in zip(courses, starts, starts[1:] + [len(area)], strict=True):
                section = area[start + bool(labels):end]
                assert heading(section, "Criterios de evaluación") == 0
                saber_start = heading(section, "Saberes básicos")
                saber_lines = section[saber_start + 1:]
                if code == "HE":
                    saber_lines = [replace(line, text=line.text.replace("El golpe de estado de 1936", "El golpe de Estado de 1936"))
                                   if line.page == 190 else line for line in saber_lines]
                if code in {"GR", "LAT"}:
                    blocks = classical_knowledge(saber_lines, code, course)
                elif code in {"LD", "LU"}:
                    blocks = literary_knowledge(saber_lines, code, course)
                else:
                    blocks = knowledge(saber_lines, code, course)
                developments.append({
                    "curso": course, "criteriosEvaluacion": course_criteria(section[1:saber_start], code, course, len(ce)),
                    "bloquesSaberes": blocks,
                })
            references = [source_metadata(sources[source_id], first, last, "II")]
            if any(key[0] == code for key in OFFICIAL_CODES):
                references.append(source_metadata(sources[ERRATA], 1, 1))
            if source_id == BASE:
                references.append(source_metadata(sources[AMENDMENT], 6, 15) if code in {"DIS", "LAT"}
                                  else source_metadata(sources[AMENDMENT], 11, 15, "IV"))
            notes = [
                "La abreviatura de materia y los identificadores individuales de saberes son internos. Se conservan las letras de bloque de la fuente.",
                "Los descriptores se vinculan a la competencia específica. El anexo publica los criterios y saberes por separado.",
                "Los cursos y el carácter de oferta se contrastan con el articulado y el horario del anexo IV.",
            ]
            if len(courses) == 2:
                notes.append("La introducción y las competencias específicas son comunes. Los criterios y saberes se mantienen por separado para I y II.")
            if code == "DIS":
                notes.append("La competencia específica 3 incorpora el enunciado y el párrafo que restituye el Decreto 19/2024.")
            if code == "LAT":
                notes.append("La competencia específica 1 incorpora el párrafo sustituido por el Decreto 19/2024.")
            if code in {"GR", "LAT"}:
                notes.append("Se conservan los números romanos de los bloques y las letras de apartado. Los identificadores internos de saber usan letras de bloque de A a E.")
            if code in {"LD", "LU"}:
                notes.append("Los subapartados sin viñetas se representan mediante un único saber con el texto íntegro del título.")
            result.append({
                "$schema": "../../../../schemas/materia.schema.json", "schemaVersion": "0.8.0",
                "id": f"es-cm.bachillerato.{slug}", "territorio": "es-cm", "etapa": "bachillerato",
                "materia": {"codigo": code, "nombre": {"es": name},
                            "cursos": [{"curso": course, "caracter": kind} for course in courses]},
                "vigencia": {"entradaEnVigor": "2024-05-06" if code == "UE" else "2022-07-15",
                             "aplicableDesdeCurso": "2024/2025" if code == "UE" else ("2022/2023" if 1 in courses else "2023/2024"),
                             "hasta": None, "estado": "vigente"},
                "fuentes": references, "introduccion": {"es": paragraphs(area[:intro_end])},
                "competenciasEspecificas": ce, "desarrollos": developments,
                "revision": {"estado": "revisado", "fuenteComprobada": True, "fechaUltimaRevision": "2026-12-01",
                             "metodo": "Extracción de texto y coordenadas del PDF y contraste independiente con Poppler.",
                             "notas": notes},
            })
    return result


def iter_sabers(nodes: list[dict]):
    for node in nodes:
        if "apartados" in node:
            yield from iter_sabers(node["apartados"])
        else:
            yield from node["saberes"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for doc in extract():
        courses = [[dev["curso"], len(dev["criteriosEvaluacion"]),
                    sum(1 for _ in iter_sabers(dev["bloquesSaberes"]))] for dev in doc["desarrollos"]]
        print(json.dumps({"materia": doc["materia"]["nombre"]["es"],
                          "competencias": len(doc["competenciasEspecificas"]), "cursos": courses}, ensure_ascii=False))
        if args.write:
            DEST.mkdir(parents=True, exist_ok=True)
            path = DEST / (doc["id"].rsplit(".", 1)[-1] + ".json")
            path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
