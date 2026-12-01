"""Coteja las materias de Bachillerato de Castilla-La Mancha con Poppler."""

from __future__ import annotations

import argparse
import json
import re
import runpy
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / "sources/es-cm/normativa"
DATA = ROOT / "data/es-cm/bachillerato/materias"
BASE = "es-cm-bachillerato-decreto-83-2022"
ERRATA = "es-cm-bachillerato-correccion-decreto-83-2022"
AMENDMENT = "es-cm-bachillerato-decreto-19-2024"
AREAS = (
    ("analisis-musical", "Análisis Musical", 5, ((1, "Análisis Musical I", 10, 11), (2, "Análisis Musical II", 12, 9))),
    ("anatomia-aplicada", "Anatomía Aplicada", 5, ((1, None, 15, 45),)),
    ("artes-escenicas", "Artes Escénicas", 5, ((1, "Artes Escénicas I", 17, 30), (2, "Artes escénicas II", 17, 27))),
    ("biologia-geologia-y-ciencias-ambientales", "Biología, Geología y Ciencias Ambientales", 6, ((1, None, 17, 48),)),
    ("biologia", "Biología", 6, ((2, None, 12, 37),)),
    ("ciencias-generales", "Ciencias Generales", 6, ((2, None, 15, 32),)),
    ("coro-y-tecnica-vocal", "Coro y Técnica Vocal", 4, ((1, "Coro y Técnica Vocal I", 8, 24), (2, "Coro y Técnica Vocal II", 10, 24))),
    ("creacion-de-contenidos-artisticos-y-audiovisuales", "Creación de Contenidos Artísticos y Audiovisuales", 7, ((2, None, 18, 21),)),
    ("cultura-audiovisual", "Cultura Audiovisual", 4, ((1, None, 13, 27),)),
    ("desarrollo-digital", "Desarrollo Digital", 6, ((1, None, 15, 25),)),
    ("dibujo-artistico", "Dibujo Artístico", 9, ((1, "Dibujo Artístico I", 22, 29), (2, "Dibujo Artístico II", 23, 27))),
    ("dibujo-tecnico-aplicado-a-las-artes-plasticas-y-al-diseno", "Dibujo Técnico Aplicado a las Artes Plásticas y al Diseño", 5,
     ((1, "Dibujo Técnico Aplicado a las Artes Plásticas y al Diseño I", 10, 18), (2, "Dibujo Técnico Aplicado a las Artes Plásticas y al Diseño II", 7, 16))),
    ("dibujo-tecnico", "Dibujo Técnico", 5, ((1, "Dibujo Técnico I", 13, 21), (2, "Dibujo Técnico II", 11, 13))),
    ("diseno", "Diseño", 6, ((2, None, 15, 33),)),
    ("economia-emprendimiento-y-actividad-empresarial", "Economía, Emprendimiento y Actividad Empresarial", 6, ((1, None, 10, 23),)),
    ("economia", "Economía", 6, ((1, None, 14, 22),)),
    ("educacion-fisica", "Educación Física", 5, ((1, None, 15, 37),)),
    ("empresa-y-diseno-de-modelos-de-negocio", "Empresa y Diseño de Modelos de Negocio", 5, ((2, None, 17, 27),)),
    ("filosofia", "Filosofía", 9, ((1, None, 14, 30),)),
    ("fisica-y-quimica", "Física y Química", 6, ((1, None, 17, 19),)),
    ("fisica", "Física", 6, ((2, None, 15, 20),)),
    ("fundamentos-artisticos", "Fundamentos Artísticos", 7, ((2, None, 14, 31),)),
    ("fundamentos-de-administracion-y-gestion", "Fundamentos de Administración y Gestión", 5, ((2, None, 14, 27),)),
    ("geografia", "Geografía", 7, ((2, None, 13, 14),)),
    ("geologia-y-ciencias-ambientales", "Geología y Ciencias Ambientales", 6, ((2, None, 13, 38),)),
    ("griego", "Griego", 5, ((1, "Griego I", 18, 51), (2, "Griego II", 18, 48))),
    ("historia-de-espana", "Historia de España", 8, ((2, None, 17, 37),)),
    ("historia-de-la-musica-y-de-la-danza", "Historia de la Música y de la Danza", 5, ((2, None, 14, 15),)),
    ("historia-del-arte", "Historia del Arte", 8, ((2, None, 12, 24),)),
    ("historia-del-mundo-contemporaneo", "Historia del Mundo Contemporáneo", 8, ((1, None, 19, 35),)),
    ("historia-de-la-filosofia", "Historia de la Filosofía", 7, ((2, None, 11, 25),)),
    ("investigacion-y-desarrollo-cientifico", "Investigación y Desarrollo Científico", 5, ((2, None, 15, 23),)),
    ("latin", "Latín", 5, ((1, "Latín I", 19, 54), (2, "Latín II", 19, 50))),
    ("lengua-castellana-y-literatura", "Lengua Castellana y Literatura", 10, ((1, "Lengua Castellana y Literatura I", 23, 41), (2, "Lengua Castellana y Literatura II", 21, 41))),
    ("lenguaje-y-practica-musical", "Lenguaje y Práctica Musical", 5, ((1, None, 12, 17),)),
    ("lengua-extranjera", "Lengua Extranjera", 6, ((1, "Lengua Extranjera I", 16, 30), (2, "Lengua Extranjera II", 16, 31))),
    ("literatura-dramatica", "Literatura Dramática", 5, ((2, None, 17, 37),)),
    ("literatura-universal", "Literatura Universal", 5, ((1, None, 10, 26),)),
    ("matematicas-aplicadas-a-las-ciencias-sociales", "Matemáticas Aplicadas a las Ciencias Sociales", 9, ((1, "Matemáticas Aplicadas a las Ciencias Sociales I", 18, 36), (2, "Matemáticas aplicadas a las Ciencias Sociales II", 17, 33))),
    ("matematicas-generales", "Matemáticas Generales", 9, ((1, None, 18, 33),)),
    ("matematicas", "Matemáticas", 9, ((1, "Matemáticas I", 18, 39), (2, "Matemáticas II", 18, 38))),
    ("movimientos-culturales-y-artisticos", "Movimientos Culturales y Artísticos", 5, ((2, None, 15, 30),)),
    ("proyectos-artisticos-de-musica-danza-y-arte-dramatico", "Proyectos Artísticos de Música, Danza y Arte Dramático", 5, ((2, None, 12, 14),)),
    ("proyectos-artisticos", "Proyectos Artísticos", 5, ((1, None, 15, 8),)),
    ("psicologia", "Psicología", 6, ((1, None, 12, 17),)),
    ("quimica", "Química", 6, ((2, None, 19, 41),)),
    ("tecnicas-de-expresion-grafico-plastica", "Técnicas de Expresión Gráfico-plástica", 5, ((2, None, 12, 30),)),
    ("tecnologia-e-ingenieria", "Tecnología e Ingeniería", 6, ((1, "Tecnología e Ingeniería I", 17, 22), (2, "Tecnología e Ingeniería II", 14, 16))),
    ("volumen", "Volumen", 4, ((1, None, 12, 25),)),
    ("union-europea", "Unión Europea", 4, ((1, None, 14, 16),)),
)
PROFILE = re.compile(
    r"(?:CCL[1-5]|CP[1-3]|STEM[1-5]|CD[1-5]|CC[1-4]|CE[1-3]|"
    r"CPSAA(?:1\.[12]|2|3\.[12]|[45])|CCEC(?:[12]|[34]\.[12]))"
)
pdf_tools = runpy.run_path(str(ROOT / "scripts/audit-es-cm-eso.py"))
Source = pdf_tools["Source"]
raw_pages = pdf_tools["raw_pages"]
compact = pdf_tools["compact"]
REVERSED_OFFICIAL_REFS = {
    ("DTAAPD", 1): (("CCEC1", "CCEC2"), ("CCE1", "CCE2")),
    ("DTAAPD", 2): (("CCEC3.1", "CCEC3.2", "CCEC4.1", "CCEC4.2"), ("CCE3", "CCE4", "CCE5", "CCE6")),
    ("DTAAPD", 3): (("CCEC3.1", "CCEC3.2", "CCEC4.1", "CCEC4.2"), ("CCE3", "CCE4", "CCE5", "CCE6")),
    ("DTAAPD", 4): (("CCEC3.2", "CCEC4.1", "CCEC4.2"), ("CCE4", "CCE5", "CCE6")),
    ("DTAAPD", 5): (("CCEC3.1", "CCEC4.1", "CCEC4.2"), ("CCE3", "CCE5", "CCE6")),
    ("FIS", 6): (("STEM2", "STEM5", "CPSAA5", "CE1"), ("stem2", "stem5", "CPSAA5", "ce1")),
    ("GEO", 3): (("CCEC1",), ("CEC1",)),
    ("HE", 6): (("CCEC1", "CCEC2"), ("CEC1", "CEC2")),
    ("HE", 7): (("CCEC1", "CCEC2"), ("CEC1", "CEC2")),
}
EDITORIAL_REVERSES = {
    ("CAU", 1): ("CCEC3.1", "CCEC3"),
    ("CAU", 4): ("CCEC4.1", "CCE5"),
    ("DD", 3): ("CCL3", "CCL3.1"),
    ("DT", 3): ("STEM3", "STEAM3"),
    ("HMD", 4): ("CCL3", "CCEL3"),
    ("TEGP", 4): ("CCEC3.1", "CCE3"),
}
SUPPRESSED_REFS = {("CCAA", 2): 6, ("CCAA", 4): 3, ("FAG", 5): 6, ("PSI", 1): 3}


def verify(source: Source, document: dict, config: tuple, profile: str, errata: str, amendment: str) -> tuple[int, int]:
    _, name, count, courses = config
    source_id = AMENDMENT if name == "Unión Europea" else BASE
    start_area = source.position
    if source_id == AMENDMENT:
        source.take("«")
    source.heading(name)
    for paragraph in document["introduccion"]["es"]:
        source.take(paragraph)
    code = document["materia"]["codigo"]
    source.heading("Competencias Específicas" if code == "TI" else "Competencias específicas")
    ce = document["competenciasEspecificas"]
    assert [item["codigoOficial"] for item in ce] == [str(i) for i in range(1, count + 1)]
    ids = [item["id"] for item in ce]
    descriptor_count = 0
    for item in ce:
        start = source.position
        n = int(item["codigoOficial"])
        statement = item["enunciado"]["es"]
        if (code, n) == ("CG", 2):
            assert "los procesos del entorno," in statement
            statement = statement.replace("los procesos del entorno,", "los procesos del entorno y explicarlos,")
        description = item["descripcion"]["es"]
        if (code, n) == ("DIS", 3):
            assert compact(f"3. {statement} {description[0]}") in amendment
            source.prefix(r"3\.Analizardemaneracríticayrigurosa.*?delapropaganda\.")
            description = [text.replace("como aplicarlos en", "como aplicaros en") for text in description[1:]]
        else:
            source.take(f"{n}. {statement}")
        if (code, n) == ("HE", 5):
            assert compact("avance y el golpe de Estado que supuso su fin") in errata
            description = [text.replace("el golpe de Estado que supuso su fin", "el golpe de estado que supuso su fin")
                           for text in description]
        if (code, n) == ("LAT", 1):
            assert compact(f"«{description[2]}»") in amendment
            description = [*description[:2], description[2].replace("vocabulario latino", "vocabulario griego")
                           .replace("textos latinos", "textos griegos"), *description[3:]]
        if (code, n) == ("ECO", 5):
            assert sum(text.count("sectores económicos de Castilla-La Mancha") for text in description) == 1
            description = [text.replace("sectores económicos de Castilla-La Mancha", "sectores económicos de Castilla La Mancha")
                           for text in description]
        for paragraph in description:
            source.take(paragraph)
        source.prefix(r"Estacompetenciaespecíficase(?:conecta|relaciona)conlossiguientesdescriptores:")
        refs = item["descriptoresOperativosRefs"].copy()
        assert all(PROFILE.fullmatch(ref) and re.search(rf"\b{re.escape(ref)}\b", profile) for ref in refs)
        descriptor_count += len(refs)
        if (code, n) == ("BIO", 1):
            assert refs[-1] == "CCEC3.2" and "CEC4." in errata and "CCEC3.2." in errata
            refs[-1] = "CEC4"
        elif code == "CG" and n in (3, 5):
            assert refs[-1] == "CCEC1" and "CEC1." in errata and "CCEC1." in errata
            refs[-1] = "CEC1"
        elif (code, n) == ("AE", 3):
            assert refs[-1] == "CCEC3.2"
            refs[-1] = "CCE3"
        elif (code, n) == ("AE", 4):
            assert refs[2] == "CPSAA3.1" and "CPAAA6" not in refs
            refs.insert(3, "CPAAA6")
        elif corrected := REVERSED_OFFICIAL_REFS.get((code, n)):
            new, old = corrected
            assert tuple(refs[-len(new):]) == new
            variants = (",".join(new), ",".join(new[:-1]) + "y" + new[-1])
            assert any(text in errata for text in variants)
            refs[-len(new):] = old
        elif (code, n) == ("DT", 5):
            assert refs == "STEM2 STEM3 STEM4 CD1 CD2 CD3 CE3 CCEC3.2".split()
            assert "STEM2,STEM3,STEM4,DC1,CD2,CD3,CE3,CCECC3.2" in errata
            refs = "STEM2 STEM3 STEM4 CD1 CD2 CD3 CPSAA1 CE3 CCEC4".split()
        elif editorial := EDITORIAL_REVERSES.get((code, n)):
            new, old = editorial
            assert refs.count(new) == 1
            refs[refs.index(new)] = old
        elif (code, n) in SUPPRESSED_REFS:
            assert "CPSAA1" not in refs
            refs.insert(SUPPRESSED_REFS[code, n], "CPSAA1")
        for ref in refs:
            source.prefix(r"[,;]?y?")
            source.take(ref)
        source.prefix(r"[.]?")
        source.check_origin(item, start, source_id)
    assert [item["curso"] for item in document["materia"]["cursos"]] == [course[0] for course in courses]
    for development, (course, label, criterion_count, saber_count) in zip(document["desarrollos"], courses, strict=True):
        assert development["curso"] == course
        if label:
            source.heading(label)
        source.heading("Criterios de evaluación")
        criteria = development["criteriosEvaluacion"]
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
            if code == "ECO" and number in {"1.2", "3.2", "5.1"}:
                assert "Castilla-La Mancha" in text
                text = text.replace("Castilla-La Mancha", "Castilla La Mancha")
            source.take(text)
            source.check_origin(criterion, start, source_id)
            assert criterion["competenciaEspecificaRef"] == f"ce-{active}" and not criterion["saberesBasicosRefs"]
            ids.append(criterion["id"])
        if code == "AE" and course == 2:
            assert [item["id"] for item in criteria if item["codigoOficial"] == "4.3"] == ["cri-2-4-3", "cri-2-4-3-b"]
        source.heading("Saberes básicos")
        def verify_node(node: dict) -> int:
            heading_start = source.position
            label = node["codigo"]
            name = node["nombre"]["es"]
            source.heading(label)
            source.heading(name)
            for paragraph in node.get("descripcion", {}).get("es", []):
                source.take(paragraph)
            if "apartados" in node:
                return sum(verify_node(child) for child in node["apartados"])
            for saber in node["saberes"]:
                start = source.position
                text = saber["texto"]["es"]
                if code in {"LD", "LU"} and text.rstrip(".") == name:
                    # El rótulo de un subapartado sin viñetas ya se consumió arriba.
                    assert len(node["saberes"]) == 1
                    start = heading_start
                else:
                    original_region = {
                        "CTV.1.A.04": "Castilla- La Mancha", "CTV.2.A.04": "Castilla La Mancha",
                        "GR.2.E.11": "Castilla La-Mancha", "LD.2.A.18": "Castilla- La Mancha",
                    }.get(saber["id"])
                    if original_region:
                        assert "Castilla-La Mancha" in text
                        text = text.replace("Castilla-La Mancha", original_region)
                    if code == "HE" and text.startswith("El golpe de Estado de 1936"):
                        assert compact("El golpe de Estado de 1936") in errata
                        text = text.replace("El golpe de Estado de 1936", "El golpe de estado de 1936", 1)
                    source.take("-" + text)
                source.check_origin(saber, start, source_id)
                assert saber["codigoOficial"] is None
                ids.append(saber["id"])
            return len(node["saberes"])

        count_sabers = sum(verify_node(block) for block in development["bloquesSaberes"])
        assert count_sabers == saber_count
    assert len(ids) == len(set(ids))
    if source_id == AMENDMENT:
        source.take("»")
    pages = source.pages_since(start_area)
    assert document["fuentes"][0]["paginasMateria"] == {"desde": pages[0], "hasta": pages[-1]}
    return len(ids), descriptor_count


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
    source = Source(raw_pages(files[BASE], 30, 342), 30)
    source.take("Anexo II")
    source.heading("Materias de Bachillerato")
    profile = "\n".join(raw_pages(files[BASE], 20, 29))
    errata = compact(raw_pages(files[ERRATA], 1, 1)[0])
    amendment = compact(raw_pages(files[AMENDMENT], 6, 6)[0])
    elements = descriptors = 0
    for config in AREAS:
        source_id = BASE
        if config[0] == "union-europea":
            assert source.text.startswith("AnexoIII", source.position)
            source = Source(raw_pages(files[AMENDMENT], 6, 10), 6)
            source.position = source.text.index("«UniónEuropea.")
            source_id = AMENDMENT
        document = json.loads((DATA / f"{config[0]}.json").read_text(encoding="utf-8"))
        validator.validate(document)
        assert document["fuentes"][0]["id"] == source_id
        try:
            origins, refs = verify(source, document, config, profile, errata, amendment)
        except AssertionError as error:
            raise AssertionError(f"{config[0]}: {error}") from error
        elements += origins
        descriptors += refs
    assert source.position == len(source.text)
    print(json.dumps({"materias": len(AREAS), "elementosCotejados": elements,
                      "referenciasDeDescriptor": descriptors, "erroresDeEsquema": 0}))


if __name__ == "__main__":
    main()
