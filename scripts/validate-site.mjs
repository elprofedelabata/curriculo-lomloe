import { createHash } from "node:crypto";
import { access, readFile } from "node:fs/promises";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const dist = resolve(root, "dist");
const catalog = JSON.parse(await readFile(resolve(dist, "catalogo.json"), "utf8"));
const failures = [];

check(catalog.version === "1.10.0", "Versión inesperada del catálogo.");
check(catalog.territorios.length === 17, `Se esperaban 17 territorios y hay ${catalog.territorios.length}.`);
check(catalog.progreso.length === 17, `Se esperaban 17 comunidades y hay ${catalog.progreso.length}.`);
check(catalog.etapas.length === 45, `Se esperaban 45 etapas territoriales y hay ${catalog.etapas.length}.`);
const cataloniaStages = catalog.etapas.filter((item) => item.territorio === "es-ct");
const cataloniaProgress = {
  infantil: ["completo", 4], primaria: ["completo", 10],
  eso: ["completo", 27], bachillerato: ["completo", 62], cfgb: ["completo", 2],
};
check(cataloniaStages.length === 5 && cataloniaStages.every((item) => {
  const [status, count] = cataloniaProgress[item.codigo] ?? [];
  return item.fuentes > 0 && item.estado === status && item.materias === count;
}), "Cataluña debe mostrar las cinco etapas completas.");
const cataloniaInfant = catalog.materias.filter((item) => item.territorio === "es-ct" && item.etapa === "infantil");
check(cataloniaInfant.length === 4 && cataloniaInfant.every((item) => item.schemaVersion === "0.11.0" && item.revision.estado === "revisado" && item.revision.fuenteComprobada && item.ciclos.map(({ ciclo }) => ciclo).join(",") === "1,2"), "Infantil de Cataluña debe conservar sus cuatro ejes cotejados y revisados.");
check(Object.entries({ competencias: 11, criterios: 46, saberes: 196, desarrollos: 12 }).every(([key, total]) => cataloniaInfant.reduce((sum, item) => sum + item.estadisticas[key], 0) === total), "Los recuentos de Infantil de Cataluña deben coincidir con el cotejo, sin duplicar criterios de final de etapa.");
const cataloniaInfantIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CT-INF-"));
check(cataloniaInfantIncidents.length === 5 && cataloniaInfantIncidents.every((item) => item.revisada), "Las cinco decisiones de Infantil de Cataluña deben figurar confirmadas.");
const cataloniaPrimary = catalog.materias.filter((item) => item.territorio === "es-ct" && item.etapa === "primaria");
check(cataloniaPrimary.length === 10 && cataloniaPrimary.every((item) => item.revision.estado === "revisado" && item.revision.fuenteComprobada && item.fuentes[0]?.id === "es-ct-educacion-basica-decreto-175-2022"), "Las diez áreas de Primaria de Cataluña deben conservar su fuente y el estado de revisión.");
check(Object.entries({ competencias: 81, criterios: 556, saberes: 1215, desarrollos: 26 }).every(([key, total]) => cataloniaPrimary.reduce((sum, item) => sum + item.estadisticas[key], 0) === total), "Los recuentos de Primaria de Cataluña deben coincidir con el cotejo.");
const cataloniaPrimaryIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CT-PRIM-"));
check(cataloniaPrimaryIncidents.length === 8 && cataloniaPrimaryIncidents.every((item) => item.revisada), "Las ocho decisiones de Primaria de Cataluña deben figurar confirmadas.");
const cataloniaEso = catalog.materias.filter((item) => item.territorio === "es-ct" && item.etapa === "eso");
check(cataloniaEso.length === 27 && cataloniaEso.every((item) => item.revision.estado === "revisado" && item.revision.fuenteComprobada), "Los 27 currículos de ESO de Cataluña deben figurar cotejados y revisados.");
check(Object.entries({ competencias: 173, criterios: 1503, saberes: 2467, desarrollos: 72 }).every(([key, total]) => cataloniaEso.reduce((sum, item) => sum + item.estadisticas[key], 0) === total), "Los recuentos de ESO de Cataluña deben coincidir con el cotejo.");
const cataloniaEsoIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CT-ESO-"));
check(cataloniaEsoIncidents.length === 12 && cataloniaEsoIncidents.every((item) => item.revisada), "Las doce decisiones de ESO de Cataluña deben figurar confirmadas.");
const cataloniaScopes = catalog.ambitosPorRemision.filter((item) => item.territorio === "es-ct" && item.etapa === "eso");
check(cataloniaScopes.length === 3 && cataloniaScopes.filter((item) => item.estado === "remision-a-materias").length === 2 && cataloniaScopes.some((item) => item.estado === "concrecion-centro" && item.descripcion && item.materiasBaseRefs.length === 0), "Diversificación de Cataluña debe incluir dos remisiones a materias y una concreción de centro.");
const cataloniaBach = catalog.materias.filter((item) => item.territorio === "es-ct" && item.etapa === "bachillerato");
check(cataloniaBach.length === 62 && cataloniaBach.every((item) => item.revision.estado === "revisado" && item.revision.fuenteComprobada && item.vigencia.estado === "vigente"), "El catálogo de Bachillerato de Cataluña debe incluir los 62 documentos aplicables en 2026/2027.");
check(Object.entries({ competencias: 377, criterios: 1168, saberes: 1907, desarrollos: 76 }).every(([key, total]) => cataloniaBach.reduce((sum, item) => sum + item.estadisticas[key], 0) === total), "Los recuentos de Bachillerato de Cataluña deben coincidir con el cotejo.");
const culturalMovements = JSON.parse(await readFile(resolve(dist, "data/es-ct/bachillerato/materias/moviments-culturals-i-artistics.json"), "utf8"));
const restoredCriterion = culturalMovements.desarrollos.find((item) => item.curso === 2)?.criteriosEvaluacion.find((item) => item.codigoOficial === "1.1");
check(restoredCriterion?.competenciaEspecificaRef === "ce-1" && restoredCriterion.procedencia.paginas.includes(454), "Moviments Culturals i Artístics debe incluir el criterio 1.1 con su procedencia.");
check(cataloniaBach.filter((item) => !item.estadisticas.criterios && !item.estadisticas.saberes).length === 9, "Las nueve optativas anuales con concreción docente deben conservar las competencias publicadas.");
const cataloniaBachIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CT-BACH-"));
check(cataloniaBachIncidents.length === 9 && cataloniaBachIncidents.every((item) => item.revisada), "Las decisiones de Bachillerato de Cataluña deben figurar revisadas.");
const cataloniaBachStage = cataloniaStages.find((item) => item.codigo === "bachillerato");
check(cataloniaBachStage?.optativasAbiertas === 15 && cataloniaBachStage?.implantacion?.aplicableDesdeCurso === "2027/2028" && cataloniaBachStage.implantacion.versiones.length === 7, "Bachillerato de Cataluña debe mostrar las 15 optativas trimestrales y las siete sustituciones aprobadas para 2027/2028.");
const cataloniaBasic = catalog.materias.filter((item) => item.territorio === "es-ct" && item.etapa === "cfgb");
check(cataloniaBasic.length === 2 && cataloniaBasic.every((item) => item.revision.estado === "revisado" && item.revision.fuenteComprobada &&
  item.cursos.map(({ curso, caracter }) => `${curso}-${caracter}`).join(",") === "1-ambito,2-ambito" &&
  item.fuentes[0]?.id === "es-ct-educacion-basica-decreto-175-2022" &&
  item.fuentes.some(({ id }) => id === "es-ct-cfgb-doigc-2026")), "Grado Básico de Cataluña debe incluir los dos ámbitos comunes y sus fuentes.");
check(Object.entries({ competencias: 20, criterios: 122, saberes: 348, desarrollos: 4 }).every(([key, total]) => cataloniaBasic.reduce((sum, item) => sum + item.estadisticas[key], 0) === total), "Los recuentos de Grado Básico de Cataluña deben coincidir con el cotejo.");
const cataloniaApplied = JSON.parse(await readFile(resolve(dist, "data/es-ct/cfgb/materias/ciencies-aplicades.json"), "utf8"));
const cataloniaPhysical = cataloniaApplied.competenciasEspecificas.filter((item) => item.componente?.ca === "Educació Física");
check(cataloniaPhysical.map((item) => item.codigoOficial).join(",") === "1,2,3,4" &&
  cataloniaApplied.desarrollos.every((item) => item.bloquesSaberes.filter((block) => block.componente?.ca === "Educació Física").length === 4), "Educación Física debe conservar su numeración y sus cuatro bloques dentro de Ciencias Aplicadas.");
const cataloniaBasicIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CT-CFGB-"));
check(cataloniaBasicIncidents.length === 5 && cataloniaBasicIncidents.every((item) => item.revisada), "Las cinco decisiones de Grado Básico de Cataluña deben figurar revisadas.");
check(catalog.documentosNormativos.filter((item) => item.territorio === "es-ct").length === 10, "Deben figurar los siete PDF del DOGC y los tres documentos complementarios del Departament.");
const castillaYLeonStages = catalog.etapas.filter((item) => item.territorio === "es-cl");
check(castillaYLeonStages.length === 5 && castillaYLeonStages.every((item) => item.fuentes > 0 && item.estado === "completo" && (item.codigo === "infantil" ? item.materias === 3 : item.codigo === "primaria" ? item.materias === 10 : item.codigo === "eso" ? item.materias === 39 && item.optativasAbiertas === 1 : item.codigo === "bachillerato" ? item.materias === 48 : item.materias === 2)), "Castilla y León debe mostrar sus cinco etapas completas, con los 102 currículos revisados y la ficha de Lengua y Cultura Gallega separada.");
check(catalog.documentosNormativos.filter((item) => item.territorio === "es-cl").length === 9, "Faltan fuentes oficiales de Castilla y León en el catálogo.");
const castillaYLeonInfant = catalog.materias.filter((item) => item.territorio === "es-cl" && item.etapa === "infantil");
check(castillaYLeonInfant.length === 3 && castillaYLeonInfant.every((item) => item.schemaVersion === "0.10.0" && item.revision.estado === "revisado" && item.revision.fuenteComprobada && item.ciclos.map(({ ciclo }) => ciclo).join(",") === "1,2"), "Infantil de Castilla y León debe conservar sus tres áreas cotejadas y revisadas en formato 0.10.0.");
check(Object.entries({ competencias: 12, desarrollos: 12, criterios: 230, saberes: 531 }).every(([key, count]) => castillaYLeonInfant.reduce((sum, item) => sum + item.estadisticas[key], 0) === count), "Los recuentos de Infantil de Castilla y León no coinciden con el cotejo.");
const castillaYLeonInfantIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CL-INF-"));
check(castillaYLeonInfantIncidents.length === 19 && castillaYLeonInfantIncidents.every((item) => item.revisada), "Las 19 decisiones de Infantil de Castilla y León deben figurar confirmadas.");
const castillaYLeonPrimary = catalog.materias.filter((item) => item.territorio === "es-cl" && item.etapa === "primaria");
check(castillaYLeonPrimary.length === 10 && castillaYLeonPrimary.every((item) => item.schemaVersion === "0.10.0" && item.revision.estado === "revisado" && item.revision.fuenteComprobada && item.fuentes[0]?.id === "es-cl-primaria-decreto-38-2022"), "Las diez áreas de Primaria de Castilla y León deben conservarse cotejadas y revisadas.");
check(Object.entries({ competencias: 62, desarrollos: 51, criterios: 920, saberes: 2153 }).every(([key, count]) => castillaYLeonPrimary.reduce((sum, item) => sum + item.estadisticas[key], 0) === count), "Los recuentos de Primaria de Castilla y León no coinciden con el cotejo.");
check(castillaYLeonPrimary.every((item) => item.cursos.map(({ curso }) => curso).join(",") === (item.codigo === "EVCE" ? "6" : item.codigo === "SLE" ? "5,6" : "1,2,3,4,5,6") && item.ciclos.length === 0), "Primaria de Castilla y León debe conservar sus desarrollos por curso, incluidos Valores en sexto y Segunda Lengua Extranjera en quinto y sexto.");
const castillaYLeonPrimaryIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CL-PRIM-"));
check(castillaYLeonPrimaryIncidents.length === 27 && castillaYLeonPrimaryIncidents.every((item) => item.revisada), "Las 27 decisiones de Primaria de Castilla y León deben estar confirmadas.");
const castillaYLeonSecondary = catalog.materias.filter((item) => item.territorio === "es-cl" && item.etapa === "eso");
const castillaYLeonSecondaryCourses = { BYG: "1,3,4", CM: "1,2,3,4", CL: "1,2,3,4", CR: "3", CC: "4", CCL: "2,4", DIG: "4", EE: "4" };
check(castillaYLeonSecondary.length === 39 && castillaYLeonSecondary.every((item) => item.schemaVersion === "0.10.0" && item.revision.estado === "revisado" && item.revision.fuenteComprobada && ["es-cl-eso-decreto-39-2022", "es-cl-eso-orden-edu-1332-2023"].includes(item.fuentes[0]?.id)), "Los 39 currículos de ESO y Diversificación de Castilla y León deben conservarse cotejados y revisados.");
check(Object.entries({ competencias: 228, desarrollos: 79, criterios: 1469, saberes: 3082 }).every(([key, count]) => castillaYLeonSecondary.reduce((sum, item) => sum + item.estadisticas[key], 0) === count), "Los recuentos completos de ESO de Castilla y León no coinciden con el cotejo.");
check(castillaYLeonSecondary.filter((item) => Object.hasOwn(castillaYLeonSecondaryCourses, item.codigo)).every((item) => item.cursos.map(({ curso }) => curso).join(",") === castillaYLeonSecondaryCourses[item.codigo] && item.ciclos.length === 0), "ESO de Castilla y León debe conservar los cursos de las ocho materias ya revisadas.");
const castillaYLeonScopes = castillaYLeonSecondary.filter((item) => ["ACT", "ALS", "AP"].includes(item.codigo));
check(castillaYLeonScopes.length === 3 && castillaYLeonScopes.every((item) => item.cursos.map(({ curso }) => curso).join(",") === "3,4" && item.fuentes[0]?.id === "es-cl-eso-orden-edu-1332-2023"), "Diversificación de Castilla y León debe conservar sus tres ámbitos y los dos cursos del programa.");
const castillaYLeonMath = JSON.parse(await readFile(resolve(dist, "data/es-cl/eso/materias/matematicas.json"), "utf8"));
check(castillaYLeonMath.desarrollos.length === 5 && castillaYLeonMath.desarrollos.filter((item) => item.curso === 4).map((item) => item.variante?.codigo).join(",") === "a,b", "Matemáticas de Castilla y León debe distinguir las opciones A y B de cuarto.");
const castillaYLeonSecondaryIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CL-ESO-"));
check(castillaYLeonSecondaryIncidents.length === 86 && castillaYLeonSecondaryIncidents.every((item) => item.revisada), "Las 86 decisiones de ESO y Diversificación de Castilla y León deben figurar confirmadas.");
const castillaYLeonHighSchool = catalog.materias.filter((item) => item.territorio === "es-cl" && item.etapa === "bachillerato");
const castillaYLeonHighSchoolCourses = { AM: "1,2", AA: "1", AE: "1,2", BIO: "2", BGCA: "1", CG: "2", CTV: "1,2", CAU: "1", CC: "1", DA: "1,2", DT: "1,2", DTAAPD: "1,2", DIS: "2", ECO: "1", EEAE: "1", EF: "1", EDMN: "2", FIL: "1", FIS: "2", FYQ: "1", FA: "2", FAG: "2", GEO: "2", GCA: "2", GR: "1,2", HE: "2", HF: "2", HMD: "2", HA: "2", HMC: "1", LAT: "1,2", LCL: "1,2", LPM: "1", LD: "2", LU: "1", MAT: "1,2", MACS: "1,2", MG: "1", MCA: "2", LE: "1,2", PA: "1", PSI: "2", QUI: "2", SLE: "1,2", TEGP: "2", TIC: "1,2", TI: "1,2", VOL: "1" };
check(castillaYLeonHighSchool.length === 48 && castillaYLeonHighSchool.every((item) => item.schemaVersion === "0.10.0" && item.revision.estado === "revisado" && item.revision.fuenteComprobada && item.fuentes[0]?.id === "es-cl-bachillerato-decreto-40-2022" && item.cursos.map(({ curso }) => curso).join(",") === castillaYLeonHighSchoolCourses[item.codigo]), "Los 48 capítulos de Bachillerato de Castilla y León deben conservarse revisados con sus cursos y cotejo.");
check(Object.entries({ competencias: 292, desarrollos: 63, criterios: 1109, saberes: 2339 }).every(([key, count]) => castillaYLeonHighSchool.reduce((sum, item) => sum + item.estadisticas[key], 0) === count), "Los recuentos completos de Bachillerato de Castilla y León no coinciden con el cotejo.");
const castillaYLeonHighSchoolIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CL-BACH-"));
check(castillaYLeonHighSchoolIncidents.length === 127 && castillaYLeonHighSchoolIncidents.every((item) => item.revisada), "Las 127 decisiones de Bachillerato de Castilla y León deben figurar confirmadas.");
const castillaYLeonBasic = catalog.materias.filter((item) => item.territorio === "es-cl" && item.etapa === "cfgb");
check(castillaYLeonBasic.length === 2 && castillaYLeonBasic.every((item) => item.schemaVersion === "0.10.0" && item.revision.estado === "revisado" && item.revision.fuenteComprobada && item.fuentes[0]?.id === "es-cl-cfgb-orden-edu-1285-2024"), "Los dos ámbitos de CFGB de Castilla y León deben conservarse extraídos, cotejados y revisados.");
check(Object.entries({ competencias: 18, desarrollos: 4, criterios: 90, saberes: 219 }).every(([key, count]) => castillaYLeonBasic.reduce((sum, item) => sum + item.estadisticas[key], 0) === count), "Los recuentos de CFGB de Castilla y León no coinciden con el cotejo.");
check(castillaYLeonBasic.every((item) => item.cursos.map(({ curso, codigoOficial }) => `${curso}:${codigoOficial}`).join(",") === (item.codigo === "CCS" ? "1:3161,2:3162" : "1:3163,2:3164")), "CFGB de Castilla y León debe conservar sus cursos y códigos publicados en el anexo II.");
const castillaYLeonApplied = JSON.parse(await readFile(resolve(dist, "data/es-cl/cfgb/materias/ciencias-aplicadas.json"), "utf8"));
check(castillaYLeonApplied.competenciasEspecificas.map((item) => item.codigoOficial).join(",") === "1,2,3,4,5,6,7,8,9,10" && castillaYLeonApplied.competenciasEspecificas.slice(8).every((item) => item.componente?.es === "Formación física") && castillaYLeonApplied.desarrollos.every((item) => item.bloquesSaberes.map((block) => block.codigo).join(",") === "A,B,C,D,E,F,G,H,I,J,K,L,M,N" && item.bloquesSaberes.slice(11).every((block) => block.componente?.es === "Formación física")), "Ciencias Aplicadas debe conservar la numeración oficial continua y los bloques físicos L a N de cada curso.");
const castillaYLeonBasicIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CL-CFGB-"));
check(castillaYLeonBasicIncidents.length === 22 && castillaYLeonBasicIncidents.every((item) => item.revisada), "Las 22 decisiones de CFGB de Castilla y León deben figurar confirmadas.");
const castillaLaManchaStages = catalog.etapas.filter((item) => item.territorio === "es-cm");
const castillaLaManchaProgress = {
  infantil: ["completo", 3],
  primaria: ["completo", 7],
  eso: ["completo", 31],
  bachillerato: ["completo", 50],
  cfgb: ["completo", 2],
};
check(castillaLaManchaStages.length === 5 && castillaLaManchaStages.every((item) => {
  const [estado, materias] = castillaLaManchaProgress[item.codigo] ?? [];
  return item.fuentes > 0 && item.estado === estado && item.materias === materias;
}), "Castilla-La Mancha debe mostrar las cinco etapas completas y revisadas.");
check(catalog.documentosNormativos.filter((item) => item.territorio === "es-cm").length === 13, "Faltan publicaciones del DOCM de Castilla-La Mancha.");
const cantabriaStages = catalog.etapas.filter((item) => item.territorio === "es-cb");
check(cantabriaStages.length === 5 && cantabriaStages.every((item) => item.fuentes > 0), "Cantabria debe conservar las fuentes recopiladas de sus cinco etapas.");
check(cantabriaStages.find((item) => item.codigo === "infantil")?.estado === "completo" && cantabriaStages.find((item) => item.codigo === "infantil")?.materias === 3, "Infantil de Cantabria debe mostrar sus tres áreas completadas.");
check(cantabriaStages.find((item) => item.codigo === "primaria")?.estado === "completo" && cantabriaStages.find((item) => item.codigo === "primaria")?.materias === 7, "Primaria de Cantabria debe mostrar sus siete áreas completadas.");
check(cantabriaStages.find((item) => item.codigo === "eso")?.estado === "completo" && cantabriaStages.find((item) => item.codigo === "eso")?.materias === 37 && cantabriaStages.find((item) => item.codigo === "eso")?.ambitosPorRemision === 2, "ESO de Cantabria debe mostrar 37 documentos revisados y dos ámbitos por remisión.");
check(cantabriaStages.find((item) => item.codigo === "bachillerato")?.estado === "completo" && cantabriaStages.find((item) => item.codigo === "bachillerato")?.materias === 53, "Bachillerato de Cantabria debe mostrar sus 53 documentos revisados.");
check(cantabriaStages.find((item) => item.codigo === "cfgb")?.estado === "completo" && cantabriaStages.find((item) => item.codigo === "cfgb")?.materias === 2, "CFGB de Cantabria debe mostrar sus dos ámbitos revisados.");
check(catalog.documentosNormativos.filter((item) => item.territorio === "es-cb").length === 14, "Faltan fuentes oficiales de Cantabria en el catálogo.");
check(catalog.materias.length === 909, `Se esperaban 909 materias y hay ${catalog.materias.length}.`);
check(catalog.materias.every((item) => item.revision?.estado === "revisado"), "Los 909 currículos del catálogo deben figurar revisados.");
check(catalog.materias.filter((item) => item.etapa === "infantil").length === 28, "El catálogo de Infantil debe contener 24 áreas y los cuatro ejes de Cataluña.");
const castillaLaManchaInfant = catalog.materias.filter((item) => item.territorio === "es-cm" && item.etapa === "infantil");
check(castillaLaManchaInfant.length === 3 && castillaLaManchaInfant.every((item) => item.revision?.estado === "revisado" && item.ciclos.map((cycle) => cycle.ciclo).join(",") === "1,2" && item.fuentes[0]?.id === "es-cm-infantil-decreto-80-2022"), "Infantil de Castilla-La Mancha debe conservar las tres áreas revisadas, ambos ciclos y su fuente.");
check(castillaLaManchaInfant.reduce((sum, item) => sum + item.estadisticas.competencias, 0) === 12 && castillaLaManchaInfant.reduce((sum, item) => sum + item.estadisticas.criterios, 0) === 90 && castillaLaManchaInfant.reduce((sum, item) => sum + item.estadisticas.saberes, 0) === 174, "Los recuentos de Infantil de Castilla-La Mancha deben coincidir con el cotejo.");
const castillaLaManchaInfantIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CM-INF-"));
check(castillaLaManchaInfantIncidents.length === 13 && castillaLaManchaInfantIncidents.every((item) => item.revisada), "Las 13 decisiones de Infantil de Castilla-La Mancha deben estar confirmadas.");
const castillaLaManchaPrimary = catalog.materias.filter((item) => item.territorio === "es-cm" && item.etapa === "primaria");
check(castillaLaManchaPrimary.length === 7 && castillaLaManchaPrimary.every((item) => item.revision?.estado === "revisado" && item.fuentes[0]?.id === "es-cm-primaria-decreto-81-2022"), "Las siete áreas de Primaria de Castilla-La Mancha deben figurar como revisadas con su fuente.");
const castillaLaManchaPrimaryCounts = { competencias: 46, criterios: 305, saberes: 634, desarrollos: 19 };
check(Object.entries(castillaLaManchaPrimaryCounts).every(([key, total]) => castillaLaManchaPrimary.reduce((sum, item) => sum + item.estadisticas[key], 0) === total), "Los recuentos de Primaria de Castilla-La Mancha deben coincidir con el cotejo.");
const castillaLaManchaValues = castillaLaManchaPrimary.find((item) => item.codigo === "EVCE");
check(castillaLaManchaValues?.cursos.length === 1 && castillaLaManchaValues.cursos[0].curso === 5 && castillaLaManchaValues.ciclos.length === 0, "Valores de Castilla-La Mancha debe representarse únicamente en 5.º de Primaria.");
check(castillaLaManchaPrimary.filter((item) => item.codigo !== "EVCE").every((item) => item.ciclos.map(({ ciclo }) => ciclo).join(",") === "1,2,3" && item.cursos.length === 0), "Las otras seis áreas de Castilla-La Mancha deben conservar los tres ciclos de Primaria.");
const castillaLaManchaLanguage = castillaLaManchaPrimary.find((item) => item.codigo === "LE");
check(castillaLaManchaLanguage?.fuentes.map(({ id }) => id).join(",") === "es-cm-primaria-decreto-81-2022,es-cm-infantil-primaria-orden-75-2023,es-cm-infantil-primaria-correccion-orden-75-2023", "Lengua Extranjera debe enlazar el currículo común y las dos publicaciones sobre la segunda lengua.");
const castillaLaManchaPrimaryIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CM-PRIM-"));
check(castillaLaManchaPrimaryIncidents.length === 11 && castillaLaManchaPrimaryIncidents.every((item) => item.revisada), "Las once decisiones de Primaria de Castilla-La Mancha deben estar confirmadas.");
const castillaLaManchaSecondary = catalog.materias.filter((item) => item.territorio === "es-cm" && item.etapa === "eso");
check(castillaLaManchaSecondary.length === 31 && castillaLaManchaSecondary.every((item) => item.revision?.estado === "revisado"), "ESO de Castilla-La Mancha debe contener 31 currículos revisados.");
const castillaLaManchaSecondaryCounts = { competencias: 182, criterios: 1050, saberes: 1996, desarrollos: 61 };
check(Object.entries(castillaLaManchaSecondaryCounts).every(([key, total]) => castillaLaManchaSecondary.reduce((sum, item) => sum + item.estadisticas[key], 0) === total), "Los recuentos de ESO de Castilla-La Mancha deben coincidir con el cotejo.");
check(catalog.documentosNormativos.some((item) => item.id === "es-cm-eso-orden-166-2022" && item.etapas.includes("eso")), "Debe figurar la orden de Diversificación de Castilla-La Mancha.");
const castillaLaManchaDiversification = castillaLaManchaSecondary.filter((item) => item.fuentes[0]?.id === "es-cm-eso-orden-166-2022");
check(castillaLaManchaDiversification.length === 2 && castillaLaManchaDiversification.every((item) => item.cursos.map(({ curso, caracter }) => `${curso}-${caracter}`).join(",") === "3-ambito,4-ambito"), "Deben figurar los dos ámbitos de Diversificación con desarrollo en 3.º y 4.º.");
const castillaLaManchaSecondaryIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CM-ESO-"));
check(castillaLaManchaSecondaryIncidents.length === 15 && castillaLaManchaSecondaryIncidents.every((item) => item.revisada), "Las 15 decisiones de ESO de Castilla-La Mancha deben figurar como revisadas.");
const castillaLaManchaBachillerato = catalog.materias.filter((item) => item.territorio === "es-cm" && item.etapa === "bachillerato");
check(castillaLaManchaBachillerato.length === 50 && castillaLaManchaBachillerato.every((item) => item.revision?.estado === "revisado"), "Bachillerato de Castilla-La Mancha debe contener 50 currículos revisados.");
check(castillaLaManchaBachillerato.filter((item) => item.fuentes[0]?.id === "es-cm-bachillerato-decreto-83-2022").length === 49, "El Decreto 83/2022 contiene 49 currículos propios.");
const castillaLaManchaEurope = castillaLaManchaBachillerato.find((item) => item.codigo === "UE");
check(castillaLaManchaEurope?.fuentes[0]?.id === "es-cm-bachillerato-decreto-19-2024" && castillaLaManchaEurope.cursos.length === 1 && castillaLaManchaEurope.cursos[0].curso === 1 && castillaLaManchaEurope.cursos[0].caracter === "optativa", "Unión Europea debe figurar como optativa de 1.º con su fuente curricular de 2024.");
const castillaLaManchaBachCounts = { competencias: 302, criterios: 944, saberes: 1788, desarrollos: 63 };
check(Object.entries(castillaLaManchaBachCounts).every(([key, total]) => castillaLaManchaBachillerato.reduce((sum, item) => sum + item.estadisticas[key], 0) === total), "Los recuentos de Bachillerato de Castilla-La Mancha deben coincidir con el cotejo.");
const castillaLaManchaBachIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CM-BACH-"));
check(castillaLaManchaBachIncidents.length === 20 && castillaLaManchaBachIncidents.every((item) => item.revisada), "Las 20 decisiones de Bachillerato de Castilla-La Mancha deben figurar como confirmadas.");
const castillaLaManchaBasic = catalog.materias.filter((item) => item.territorio === "es-cm" && item.etapa === "cfgb");
check(castillaLaManchaBasic.length === 2 && castillaLaManchaBasic.every((item) => item.revision?.estado === "revisado" && item.fuentes[0]?.id === "es-cm-eso-cfgb-decreto-82-2022"), "Grado Básico de Castilla-La Mancha debe contener los dos ámbitos revisados con su fuente curricular.");
check(castillaLaManchaBasic.every((item) => item.cursos.map(({ curso, caracter }) => `${curso}-${caracter}`).join(",") === "1-ambito,2-ambito" && item.fuentes.some((source) => source.id === "es-cm-cfgb-decreto-78-2024")), "Los dos ámbitos comunes deben conservar ambos cursos y la remisión de 2024.");
check(castillaLaManchaBasic.every((item) => item.cursos.map((course) => course.codigoOficial).join(",") === (item.codigo === "CA" ? "3163,3164" : "3161,3162")), "Los ámbitos de CFGB de Castilla-La Mancha deben conservar sus códigos oficiales por curso.");
const castillaLaManchaBasicCounts = { competencias: 16, criterios: 88, saberes: 236, desarrollos: 4 };
check(Object.entries(castillaLaManchaBasicCounts).every(([key, total]) => castillaLaManchaBasic.reduce((sum, item) => sum + item.estadisticas[key], 0) === total), "Los recuentos de CFGB de Castilla-La Mancha deben coincidir con el cotejo.");
const castillaLaManchaBasicIncidents = catalog.incidencias.filter((item) => item.id.startsWith("CM-CFGB-"));
check(castillaLaManchaBasicIncidents.length === 6 && castillaLaManchaBasicIncidents.every((item) => item.revisada), "Las seis decisiones de CFGB de Castilla-La Mancha deben figurar como confirmadas.");
const cantabriaInfant = catalog.materias.filter((item) => item.territorio === "es-cb" && item.etapa === "infantil");
check(cantabriaInfant.length === 3 && cantabriaInfant.every((item) => item.revision?.estado === "revisado"), "Las tres áreas de Infantil de Cantabria deben estar revisadas.");
check(cantabriaInfant.every((item) => item.ciclos.map((cycle) => cycle.ciclo).join(",") === "1,2" && item.vigencia.entradaEnVigor === null && item.vigencia.aplicableDesdeCurso === "2022/2023"), "Infantil de Cantabria debe conservar ambos ciclos y la vigencia expresada por curso académico.");
check(cantabriaInfant.reduce((sum, item) => sum + item.estadisticas.criterios, 0) === 82 && cantabriaInfant.reduce((sum, item) => sum + item.estadisticas.saberes, 0) === 184, "Faltan criterios o saberes en Infantil de Cantabria.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CB-INF-")).length === 7 && catalog.incidencias.filter((item) => item.id.startsWith("CB-INF-")).every((item) => item.revisada), "Las siete decisiones de Infantil de Cantabria deben estar confirmadas.");
const cantabriaPrimary = catalog.materias.filter((item) => item.territorio === "es-cb" && item.etapa === "primaria");
check(cantabriaPrimary.length === 7 && cantabriaPrimary.every((item) => item.revision?.estado === "revisado"), "Las siete áreas de Primaria de Cantabria deben estar revisadas.");
check(cantabriaPrimary.reduce((sum, item) => sum + item.estadisticas.competencias, 0) === 46 && cantabriaPrimary.reduce((sum, item) => sum + item.estadisticas.criterios, 0) === 302 && cantabriaPrimary.reduce((sum, item) => sum + item.estadisticas.saberes, 0) === 641, "Falta contenido en Primaria de Cantabria.");
check(cantabriaPrimary.reduce((sum, item) => sum + item.estadisticas.desarrollos, 0) === 19, "Primaria de Cantabria debe conservar sus 19 desarrollos.");
const cantabriaEarlyYearsDecree = catalog.documentosNormativos.find((item) => item.territorio === "es-cb" && item.codigoBoc === "CVE-2022-5545");
check(cantabriaEarlyYearsDecree?.id === "es-cb-infantil-primaria-decreto-66-2022" && cantabriaEarlyYearsDecree.idsAnteriores?.includes("boc-2022-135-decreto-66-2022"), "El Decreto 66/2022 debe publicar su identificador común y el anterior.");
check([...cantabriaInfant, ...cantabriaPrimary].every((item) => item.fuentes[0]?.id === cantabriaEarlyYearsDecree?.id), "Infantil y Primaria de Cantabria deben enlazar por ID con el Decreto 66/2022 del catálogo.");
const cantabriaValues = cantabriaPrimary.find((item) => item.codigo === "EVCE");
check(cantabriaValues?.cursos.length === 1 && cantabriaValues.cursos[0].curso === 5 && cantabriaValues.ciclos.length === 0, "Valores de Cantabria debe representarse únicamente en 5.º de Primaria.");
check(cantabriaPrimary.filter((item) => item.codigo !== "EVCE").every((item) => item.ciclos.map((cycle) => cycle.ciclo).join(",") === "1,2,3" && item.cursos.length === 0), "Las otras seis áreas deben conservar los tres ciclos de Primaria.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CB-PRIM-")).length === 15 && catalog.incidencias.filter((item) => item.id.startsWith("CB-PRIM-")).every((item) => item.revisada), "Las quince decisiones de Primaria de Cantabria deben estar confirmadas.");
const cantabriaSecondary = catalog.materias.filter((item) => item.territorio === "es-cb" && item.etapa === "eso");
check(cantabriaSecondary.length === 37 && cantabriaSecondary.every((item) => item.revision?.estado === "revisado" && item.schemaVersion === "0.8.0"), "Los 37 JSON de ESO de Cantabria deben estar revisados con el esquema 0.8.0.");
check(cantabriaSecondary.reduce((sum, item) => sum + item.estadisticas.competencias, 0) === 223 && cantabriaSecondary.reduce((sum, item) => sum + item.estadisticas.criterios, 0) === 1295 && cantabriaSecondary.reduce((sum, item) => sum + item.estadisticas.saberes, 0) === 2334 && cantabriaSecondary.reduce((sum, item) => sum + item.estadisticas.desarrollos, 0) === 71, "Los recuentos de ESO de Cantabria no coinciden con el cotejo.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CB-ESO-")).length === 41 && catalog.incidencias.filter((item) => item.id.startsWith("CB-ESO-")).every((item) => item.revisada), "Las 41 decisiones de ESO de Cantabria deben estar revisadas.");
const cantabriaOrientation = JSON.parse(await readFile(resolve(dist, "data/es-cb/eso/materias/formacion-y-orientacion-personal-y-profesional.json"), "utf8"));
const psychology = cantabriaOrientation.desarrollos[0].bloquesSaberes[0].apartados.find((part) => part.codigo === "2");
check(psychology?.apartados.map((part) => part.codigo).join(",") === "2.1,2.2,2.3,2.4", "Se han perdido los subapartados de Psicología de Orientación.");
const cantabriaLanguage = cantabriaSecondary.find((item) => item.codigo === "SLE");
check(cantabriaLanguage?.fuentes[0].id === "es-cb-eso-bachillerato-decreto-73-2022" && cantabriaLanguage.fuentes.some((item) => item.id === "es-cb-eso-correccion-orden-edu-40-2022"), "Segunda Lengua Extranjera debe conservar el decreto como base confirmada y enlazar la publicación alternativa.");
const cantabriaScopes = catalog.ambitosPorRemision.filter((item) => item.territorio === "es-cb");
check(cantabriaScopes.length === 2 && cantabriaScopes.every((item) => item.etapa === "eso" && item.estado === "remision-a-materias"), "Faltan las dos fichas de Diversificación de Cantabria.");
const cantabriaBaccalaureate = catalog.materias.filter((item) => item.territorio === "es-cb" && item.etapa === "bachillerato");
check(cantabriaBaccalaureate.length === 53 && cantabriaBaccalaureate.every((item) => item.revision?.estado === "revisado" && item.schemaVersion === "0.8.0"), "Los 53 JSON de Bachillerato de Cantabria deben estar revisados.");
check(cantabriaBaccalaureate.reduce((sum, item) => sum + item.estadisticas.competencias, 0) === 321 && cantabriaBaccalaureate.reduce((sum, item) => sum + item.estadisticas.desarrollos, 0) === 67 && cantabriaBaccalaureate.reduce((sum, item) => sum + item.estadisticas.criterios, 0) === 1037 && cantabriaBaccalaureate.reduce((sum, item) => sum + item.estadisticas.saberes, 0) === 2016, "Los recuentos de Bachillerato de Cantabria no coinciden con el cotejo.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CB-BACH-")).length === 34 && catalog.incidencias.filter((item) => item.id.startsWith("CB-BACH-")).every((item) => item.revisada), "Las 34 decisiones de Bachillerato de Cantabria deben estar confirmadas.");
check(cantabriaBaccalaureate.find((item) => item.codigo === "SLEI")?.cursos[0].curso === 1 && cantabriaBaccalaureate.find((item) => item.codigo === "SLEII")?.cursos[0].curso === 2, "Segunda Lengua Extranjera debe conservar sus dos currículos publicados de Bachillerato.");
const cantabriaDevas = cantabriaBaccalaureate.find((item) => item.codigo === "DEVAS");
check(cantabriaDevas?.vigencia.entradaEnVigor === "2024-06-20" && cantabriaDevas.fuentes[0]?.id === "es-cb-bachillerato-orden-edu-30-2024", "DEVAS debe conservar la fuente curricular y su fecha de entrada en vigor.");
check(cantabriaDevas?.fuentes.some((item) => item.id === "es-cb-eso-bachillerato-orden-edu-21-2025" && item.paginasMateria?.desde === 16 && item.paginasMateria?.hasta === 16), "DEVAS debe enlazar la disposición que regula la exención.");
check(cantabriaBaccalaureate.find((item) => item.codigo === "TDA")?.fuentes[0].id === "es-cb-eso-bachillerato-orden-edu-21-2025", "Tecnificación Deportiva Avanzada debe conservar la fuente curricular de ESPADE.");
check(catalog.materias.filter((item) => item.territorio === "es-ar" && item.etapa === "infantil").length === 3, "El catálogo de Aragón no contiene sus 3 áreas de Infantil.");
check(catalog.materias.filter((item) => item.territorio === "es-as" && item.etapa === "infantil").length === 3, "El catálogo de Asturias no contiene sus 3 áreas de Infantil.");
check(catalog.materias.filter((item) => item.territorio === "es-ib" && item.etapa === "infantil" && item.revision?.estado === "revisado").length === 3, "El catálogo de Illes Balears no contiene sus 3 áreas de Infantil revisadas.");
check(catalog.materias.filter((item) => item.territorio === "es-cn" && item.etapa === "infantil" && item.revision?.estado === "revisado").length === 3, "El catálogo de Canarias no contiene sus 3 áreas de Infantil revisadas.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CN-INF-") && !item.revisada).length === 0, "Las incidencias de Infantil de Canarias deben estar revisadas.");
check(catalog.incidencias.filter((item) => /^CN-PRIM-00[1-4]$/.test(item.id) && item.revisada).length === 4, "Las cuatro decisiones anteriores de Primaria de Canarias deben seguir revisadas.");
check(catalog.incidencias.some((item) => item.id === "CN-PRIM-005"), "Falta la nueva discrepancia de Primaria detectada en el cotejo final.");
check(catalog.incidencias.filter((item) => item.territorio === "es-cn" && !item.revisada).length === 0, "Las 21 decisiones de Canarias deben estar revisadas.");
check(catalog.materias.filter((item) => item.territorio === "es-cn" && item.revision?.estado === "revisado").length === 109, "Los 109 JSON de Canarias deben estar revisados.");
const canaryConcretions = catalog.materias.filter((item) => item.territorio === "es-cn" && item.concrecionCurricular);
check(canaryConcretions.length === 2 && canaryConcretions.every((item) => item.revision?.estado === "revisado"), "Las dos concreciones del silbo deben estar revisadas.");
for (const matter of canaryConcretions) {
  const metadata = matter.concrecionCurricular;
  check(catalog.materias.some((base) => base.id === metadata.materiaBaseRef && base.etapa === matter.etapa), "La concreción debe remitir a Lengua de su propia etapa.");
  check(metadata.aplicacion.preceptivaEn.join(",") === "La Gomera" && metadata.aplicacion.facultativaEn.join(",") === "Resto de las islas de Canarias" && metadata.aplicacion.facultativaRequiereAutorizacion, "Se ha perdido el ámbito de aplicación del silbo.");
  const document = JSON.parse(await readFile(resolve(dist, matter.jsonPath), "utf8"));
  check(document.competenciasEspecificas.length === 5 && document.desarrollos.every((item) => item.criteriosEvaluacion.length === 7), "Faltan competencias o criterios de las concreciones del silbo.");
  check(document.desarrollos.every((item) => item.bloquesSaberes.flatMap((block) => block.saberes || block.apartados.flatMap((part) => part.saberes)).length === 20), "Faltan saberes comunes del silbo.");
}
const canaryPrimaryMath = JSON.parse(await readFile(resolve(dist, "data/es-cn/primaria/materias/matematicas.json"), "utf8"));
const canaryMathSabers = canaryPrimaryMath.desarrollos.flatMap((dev) => dev.bloquesSaberes.flatMap((block) => block.saberes || block.apartados.flatMap((part) => part.saberes)));
check(canaryMathSabers.length === 250 && canaryMathSabers.find((item) => item.id === "MAT.2.A.32")?.numeracionFuente === "2.2" && canaryMathSabers.find((item) => item.id === "MAT.2.A.9")?.numeracionFuente === "2.2.1", "La reparación de la jerarquía de Matemáticas no está completa.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CN-ESO-") && !item.revisada).length === 0, "Las incidencias de ESO de Canarias deben estar revisadas.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CN-BACH-") && !item.revisada).length === 0, "Las incidencias de Bachillerato de Canarias deben estar revisadas.");
const canaryGrowth = JSON.parse(await readFile(resolve(dist, "data/es-cn/infantil/materias/crecimiento-en-armonia.json"), "utf8"));
const canaryAffectiveSabers = canaryGrowth.desarrollos.find((item) => item.ciclo === 1)?.bloquesSaberes.find((item) => item.codigo === "B")?.saberes;
check(canaryAffectiveSabers?.map((item) => item.numeracionFuente).join(",") === "1,2,3", "La numeración del bloque afectivo canario debe estar normalizada como 1, 2, 3.");
const canaryExploration = JSON.parse(await readFile(resolve(dist, "data/es-cn/infantil/materias/descubrimiento-y-exploracion-del-entorno.json"), "utf8"));
const canaryScientificBlock = canaryExploration.desarrollos.find((item) => item.ciclo === 1)?.bloquesCompetenciales.find((item) => item.competenciaEspecificaRef === "ce-2");
check(canaryScientificBlock?.competenciasClaveRefs.includes("CPSAA") && !canaryScientificBlock.competenciasClaveRefs.includes("CPSSAA"), "La vinculación de DEE C2 debe usar CPSAA.");
check(catalog.incidencias.filter((item) => item.territorio === "es-ib" && !item.revisada).length === 0, "No deben quedar incidencias baleares pendientes de revisión.");
check(catalog.materias.filter((item) => item.etapa === "primaria").length === 83, "El catálogo de Primaria debe contener 83 documentos curriculares territoriales.");
check(catalog.materias.filter((item) => item.territorio === "es-cn" && item.etapa === "primaria").length === 10, "El catálogo de Canarias no contiene sus 9 áreas de Primaria y la concreción del silbo.");
check(catalog.materias.filter((item) => item.territorio === "es-ib" && item.etapa === "primaria" && item.revision?.estado === "revisado").length === 8, "El catálogo de Illes Balears no contiene sus 8 áreas de Primaria revisadas.");
const balearValues = catalog.materias.find((item) => item.id === "es-ib.primaria.educacio-en-valors-civics-i-etics");
check(balearValues?.ciclos.length === 1 && balearValues.ciclos[0].ciclo === 3 && balearValues.cursos.length === 0, "Educación en Valores debe figurar como área del tercer ciclo, no como obligatoria en ambos cursos.");
const balearValuesDocument = JSON.parse(await readFile(resolve(dist, "data/es-ib/primaria/materias/educacio-en-valors-civics-i-etics.json"), "utf8"));
const balearValuesDevelopments = balearValuesDocument.desarrollos;
check(balearValuesDevelopments.length === 1 && balearValuesDevelopments[0].ciclo === 3 && !("curso" in balearValuesDevelopments[0]), "Valores debe tener un solo desarrollo canónico del tercer ciclo.");
check(balearValuesDevelopments[0].criteriosEvaluacion.length === 11, "Faltan criterios de Valores del tercer ciclo.");
const balearValuesKnowledge = balearValuesDevelopments[0].bloquesSaberes.flatMap((block) => [
  ...(block.saberes || []),
  ...(block.apartados || []).flatMap((part) => part.saberes || []),
]);
check(balearValuesKnowledge.length === 42 && new Set(balearValuesKnowledge.map((item) => item.id)).size === 42, "Los 42 saberes de Valores deben conservarse sin duplicados.");
check(balearValuesKnowledge.filter((item) => item.cursoOrientativo?.includes(5)).length === 18 && balearValuesKnowledge.filter((item) => item.cursoOrientativo?.includes(6)).length === 24, "Las marcas orientativas de 5.º y 6.º no coinciden con la tabla.");
check(catalog.materias.filter((item) => item.territorio === "es-ar" && item.etapa === "primaria").length === 14, "El catálogo de Aragón no contiene sus 14 currículos de Primaria.");
check(catalog.materias.filter((item) => item.territorio === "es-as" && item.etapa === "primaria").length === 10, "El catálogo de Asturias no contiene sus 10 currículos de Primaria.");
check(catalog.materias.filter((item) => item.territorio === "es-as" && item.etapa === "eso").length === 24, "El catálogo de Asturias no contiene sus 24 currículos de ESO.");
check(catalog.materias.filter((item) => item.etapa === "eso").length === 282, "El catálogo de ESO no contiene 282 documentos curriculares territoriales.");
check(catalog.materias.filter((item) => item.territorio === "es-cn" && item.etapa === "eso" && item.revision?.estado === "revisado").length === 27, "El catálogo de Canarias no contiene sus 23 materias, 3 ámbitos de ESO y concreción del silbo revisados.");
check(catalog.materias.filter((item) => item.territorio === "es-ib" && item.etapa === "eso" && item.revision?.estado === "revisado").length === 27, "El catálogo de Illes Balears no contiene sus 27 materias de ESO revisadas.");
check(catalog.materias.filter((item) => item.territorio === "es-ar" && item.etapa === "eso").length === 38, "El catálogo de Aragón no contiene sus 38 currículos de ESO.");
check(catalog.materias.filter((item) => item.etapa === "bachillerato").length === 498, "El catálogo de Bachillerato no contiene 498 materias territoriales.");
check(catalog.materias.filter((item) => item.territorio === "es-cn" && item.etapa === "bachillerato" && item.revision?.estado === "revisado").length === 67, "El catálogo de Canarias no contiene sus 67 materias de Bachillerato revisadas.");
check(catalog.materias.filter((item) => item.territorio === "es-ib" && item.etapa === "bachillerato" && item.revision?.estado === "revisado").length === 53, "El catálogo de Illes Balears no contiene sus 53 materias de Bachillerato revisadas.");
const activitatFisica = JSON.parse(await readFile(resolve(dist, "data/es-ib/bachillerato/materias/activitat-fisica-oci-i-salut.json"), "utf8"));
check(
  activitatFisica.introduccion.ca[0].includes("de la matèria d’Activitat Física, Oci i Salut") &&
    !activitatFisica.introduccion.ca[0].includes("de la matèria d’Educació Física"),
  "La introducción de Activitat Física, Oci i Salut conserva una referencia residual a Educació Física.",
);
for (const [slug, course, blockCode, prefix] of [
  ["cor-i-tecnica-vocal", 2, "C", "Gestió de l'ansietat escènica."],
  ["dibuix-tecnic", 2, "C", "Projectes en col·laboració."],
  ["dibuix-tecnic", 2, "C", "Plans de muntatge senzills."],
  ["dibuix-tecnic", 2, "D", "Aplicacions CAD."],
  ["historia-de-l-art", 2, "C", "La dona com a artista."],
  ["tecniques-d-expressio-graficoplastica", 2, "A", "Estratègies d’investigació,"],
]) {
  const document = JSON.parse(await readFile(resolve(dist, "data/es-ib/bachillerato/materias", slug + ".json"), "utf8"));
  const development = document.desarrollos.find((item) => item.curso === course);
  const block = development?.bloquesSaberes.find((item) => item.codigo === blockCode);
  const parts = block?.apartados?.filter((item) => item.nombre.ca.startsWith(prefix));
  check(
    parts?.length === 1 && parts[0].saberes.length === 1 &&
      parts[0].nombre.ca === parts[0].saberes[0].texto.ca,
    "La fila " + prefix + " debe tener apartado propio con un único saber idéntico.",
  );
}
for (const slug of ["projecte-empresarial", "treball-d-investigacio-analisi-i-creativitat"]) {
  const document = JSON.parse(await readFile(resolve(dist, "data/es-ib/bachillerato/materias", slug + ".json"), "utf8"));
  check(
    document.competenciasEspecificas.length > 0 &&
      document.competenciasEspecificas.every((item) => !("descripcion" in item) && item.descriptoresOperativosRefs.length > 0),
    "Las CE de " + slug + " deben conservar sus descriptores sin inventar una descripción narrativa.",
  );
}
const tecniquesExperimentals = JSON.parse(await readFile(resolve(dist, "data/es-ib/bachillerato/materias/tecniques-experimentals.json"), "utf8"));
check(
  tecniquesExperimentals.desarrollos[0].bloquesSaberes.length === 1 &&
    tecniquesExperimentals.desarrollos[0].bloquesSaberes[0].apartados.length === 10,
  "Tècniques Experimentals debe conservar sus diez epígrafes bajo un bloque interno.",
);
check(catalog.materias.filter((item) => item.territorio === "es-ar" && item.etapa === "bachillerato").length === 59, "El catálogo de Aragón no contiene sus 59 currículos de Bachillerato.");
check(catalog.materias.filter((item) => item.territorio === "es-as" && item.etapa === "bachillerato").length === 48, "El catálogo de Asturias no contiene sus 48 currículos desarrollados de Bachillerato.");
check(catalog.materias.filter((item) => item.etapa === "cfgb").length === 18, "El catálogo de CFGB no contiene 18 ámbitos territoriales.");
const cantabriaBasic = catalog.materias.filter((item) => item.territorio === "es-cb" && item.etapa === "cfgb");
check(cantabriaBasic.length === 2 && cantabriaBasic.every((item) => item.revision?.estado === "revisado" && item.schemaVersion === "0.9.0"), "Los dos ámbitos de Cantabria deben estar revisados en el formato 0.9.0.");
check(cantabriaBasic.reduce((sum, item) => sum + item.estadisticas.competencias, 0) === 29 && cantabriaBasic.reduce((sum, item) => sum + item.estadisticas.desarrollos, 0) === 6 && cantabriaBasic.reduce((sum, item) => sum + item.estadisticas.criterios, 0) === 200 && cantabriaBasic.reduce((sum, item) => sum + item.estadisticas.saberes, 0) === 636, "Los recuentos de las configuraciones de CFGB de Cantabria no coinciden con el cotejo.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CB-CFGB-")).length === 12 && catalog.incidencias.filter((item) => item.id.startsWith("CB-CFGB-")).every((item) => item.revisada), "Las doce decisiones de CFGB de Cantabria deben estar confirmadas.");
for (const matter of cantabriaBasic) {
  const expectedCodes = matter.codigo === "CA" ? "3163,3164" : "3161,3162";
  check(matter.cursos.map((item) => item.codigoOficial).join(",") === expectedCodes, "Falta la codificación vigente por curso de CFGB de Cantabria.");
}
const cantabriaScience = JSON.parse(await readFile(resolve(dist, "data/es-cb/cfgb/materias/ciencias-aplicadas.json"), "utf8"));
check(cantabriaScience.desarrollos.length === 4, "Ciencias Aplicadas debe conservar dos cursos para cada configuración publicada.");
for (const development of cantabriaScience.desarrollos) {
  const adapted = development.variante?.codigo === "devas";
  check(["ordinaria", "devas"].includes(development.variante?.codigo) && development.variante.requiereAutorizacion === adapted && development.variante.condicionesAplicacion.es.length > 0 && development.variante.procedencia.fuenteRef === "es-cb-cfgb-orden-edu-47-2024", "No se conservan las condiciones de la variante de Ciencias Aplicadas.");
  const active = new Set(development.criteriosEvaluacion.map((criterion) => criterion.competenciaEspecificaRef));
  check(active.size === (adapted ? 16 : 13) && [...active].every((id) => {
    const number = Number(id.replace("ce-", ""));
    return number <= 8 || (adapted ? number >= 14 : number >= 9 && number <= 13);
  }), "Se han mezclado los componentes alternativos de actividad física.");
}
check(catalog.materias.filter((item) => item.territorio === "es-cn" && item.etapa === "cfgb" && item.revision?.estado === "revisado").length === 2, "Faltan los dos ámbitos comunes revisados de CFGB de Canarias.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CN-CFGB-")).length === 10, "Faltan las diez incidencias de CFGB de Canarias.");
check(catalog.incidencias.filter((item) => item.id.startsWith("CN-CFGB-") && !item.revisada).length === 0, "Las incidencias de CFGB de Canarias deben estar revisadas.");
const canaryAppliedSciences = JSON.parse(await readFile(resolve(dist, "data/es-cn/cfgb/materias/ciencias-aplicadas.json"), "utf8"));
const canaryAppliedFirst = canaryAppliedSciences.desarrollos.find((item) => item.curso === 1);
const canaryAppliedSecond = canaryAppliedSciences.desarrollos.find((item) => item.curso === 2);
check(canaryAppliedFirst?.criteriosEvaluacion.length === 34 && canaryAppliedSecond?.criteriosEvaluacion.length === 20, "La distribución de criterios de Ciencias Aplicadas de Canarias no coincide con el anexo.");
check(canaryAppliedFirst?.bloquesSaberes.filter((item) => ["L", "M", "N", "O"].includes(item.codigo)).length === 4 && canaryAppliedSecond?.bloquesSaberes.every((item) => !["L", "M", "N", "O"].includes(item.codigo)), "Actividad Física y Bienestar Emocional debe estar únicamente en primero de CFGB.");
check(catalog.materias.filter((item) => item.territorio === "es-ar" && item.etapa === "cfgb").length === 2, "El catálogo de Aragón no contiene sus 2 ámbitos de CFGB.");
check(catalog.materias.filter((item) => item.territorio === "es-as" && item.etapa === "cfgb").length === 2, "El catálogo de Asturias no contiene sus 2 ámbitos de CFGB.");
check(catalog.materias.filter((item) => item.territorio === "es-ib" && item.etapa === "cfgb" && item.revision?.estado === "revisado").length === 2, "Faltan los dos ámbitos de CFGB revisados de Illes Balears.");
check(catalog.materias.filter((item) => item.territorio === "es-ar" && item.revision?.estado === "revisado").length === 116, "Los 116 JSON de Aragón deben constar como revisados.");
check(catalog.materias.filter((item) => item.territorio === "es-ib" && item.revision?.estado === "revisado").length === 93, "Los 93 JSON de Illes Balears deben constar como revisados.");
for (const [slug, criteria, sabers, blocks] of [
  ["ciencies-aplicades", 18, 55, 11],
  ["comunicacio-i-ciencies-socials", 23, 89, 4],
]) {
  const document = JSON.parse(await readFile(resolve(dist, "data/es-ib/cfgb/materias", slug + ".json"), "utf8"));
  check(document.competenciasEspecificas.length === 8, "CFGB balear debe contener ocho competencias específicas en " + slug + ".");
  check(document.vigencia.entradaEnVigor === null && document.vigencia.aplicableDesdeCurso === null, "No se deben inventar fechas de vigencia del PDF institucional.");
  check(document.fuentes[0].tipo === "otro" && !("numero" in document.fuentes[0]) && !("fechaPublicacion" in document.fuentes[0]), "El PDF institucional de CFGB no debe presentarse como publicación del BOIB.");
  check(document.desarrollos.length === 2 && document.desarrollos.every((item) => item.criteriosEvaluacion.length === criteria && item.bloquesSaberes.length === blocks), "Faltan criterios o bloques de CFGB en " + slug + ".");
  check(document.desarrollos.every((item) => item.bloquesSaberes.flatMap((block) => block.saberes || block.apartados.flatMap((part) => part.saberes)).length === sabers), "Faltan saberes de CFGB en " + slug + ".");
}
const balearSocial = JSON.parse(await readFile(resolve(dist, "data/es-ib/cfgb/materias/comunicacio-i-ciencies-socials.json"), "utf8"));
check(balearSocial.competenciasEspecificas[7].descriptoresOperativosRefs.includes("CCL5") && balearSocial.competenciasEspecificas[3].descriptoresOperativosRefs.includes("CCL3") && !balearSocial.competenciasEspecificas[3].descriptoresOperativosRefs.includes("CL3"), "Las dos incidencias de descriptores de CFGB no se reflejan como se documentó.");
check(catalog.incidencias.filter((item) => item.territorio === "es-ib" && item.etapa === "cfgb").length === 2, "Faltan las dos incidencias de CFGB de Illes Balears.");
check(catalog.materias.filter((item) => item.territorio === "es-as" && item.revision?.estado === "revisado").length === 87, "Los 87 JSON publicados de Asturias deben constar como revisados.");
check(catalog.optativasAbiertas.length === 19, "El catálogo debe contener 19 fichas informativas de optativas abiertas.");
const asturiasOpenOptions = catalog.optativasAbiertas.filter((item) => item.territorio === "es-as");
check(asturiasOpenOptions.length === 3 && asturiasOpenOptions.every((item) => item.etapa === "bachillerato" && item.estado === "concrecion-docente" && item.fuente.id === "es-as-bachillerato-decreto-60-2022"), "Las tres optativas abiertas de Asturias deben conservar su clasificación y su fuente.");
const castillaYLeonOpenOptions = catalog.optativasAbiertas.filter((item) => item.territorio === "es-cl");
check(castillaYLeonOpenOptions.length === 1 && castillaYLeonOpenOptions[0].nombre === "Lengua y Cultura Gallega" && castillaYLeonOpenOptions[0].etapa === "eso" && castillaYLeonOpenOptions[0].cursos.join(",") === "4" && castillaYLeonOpenOptions[0].estado === "concrecion-docente" && castillaYLeonOpenOptions[0].fuente.id === "es-cl-autonomia-orden-edu-418-2023", "Lengua y Cultura Gallega debe mostrarse como ficha de concreción de centro de cuarto de ESO.");
check(catalog.optativasAbiertas.every((item) => item.fuente.urlOficial && item.fuente.archivo), "Las fichas abiertas deben enlazar sus fuentes oficiales.");
check(catalog.optativasAbiertas.every((item) => !catalog.materias.some((matter) => matter.id === item.id)), "Una optativa abierta se presenta indebidamente como currículo cerrado.");
check(catalog.etapas.find((item) => item.territorio === "es-as" && item.codigo === "bachillerato")?.optativasAbiertas === 3, "La etapa de Bachillerato de Asturias no refleja sus tres optativas abiertas.");
const asturiasProgress = catalog.progreso.find((item) => item.territorio === "es-as");
check(asturiasProgress?.etapas.bachillerato.estado === "completo" && asturiasProgress.etapas.bachillerato.etiqueta === "48/48", "Los 48 currículos estructurables de Bachillerato de Asturias deben figurar como completos.");
check(catalog.incidencias.length === 733 && catalog.incidencias.every((item) => item.revisada), "Las 733 incidencias del catálogo deben figurar revisadas.");
check(catalog.incidencias.every((item) => typeof item.revisada === "boolean"), "Hay incidencias sin estado de revisión válido.");
check(new Set(catalog.materias.map((item) => item.id)).size === catalog.materias.length, "Hay ID de materia duplicados.");
check(new Set(catalog.incidencias.map((item) => item.id)).size === catalog.incidencias.length, "Hay ID de incidencia duplicados.");

for (const file of [
  "index.html",
  "styles.css",
  "site.js",
  "catalogo.json",
  "schemas/materia.schema.json",
  "schemas/optativas-abiertas.schema.json",
  "schemas/ambitos-por-remision.schema.json",
  "sitemap.xml",
  "robots.txt",
  ".nojekyll",
]) {
  await exists(file);
}

const html = await readFile(resolve(dist, "index.html"), "utf8");
const publishedTerritories = new Set([...catalog.materias, ...catalog.optativasAbiertas].map((item) => item.territorio));
check(html.includes('id="contenido"'), "La portada no contiene el área principal.");
check(html.includes('class="folder-grid"'), "La portada no contiene la cuadrícula de comunidades.");
check(/<script src="\.\/site\.js\?v=[a-f0-9]{12}" defer><\/script>/.test(html), "Falta una versión explícita del script del desplegable.");
check((html.match(/aria-controls="community-stages"/g) || []).length === publishedTerritories.size, "Las comunidades con datos deben tener un control desplegable accesible.");
check(html.includes('<li class="community-expansion" id="community-stages" hidden>'), "Falta el panel desplegable compartido.");
check(html.includes('class="preview-note" hidden'), "Las maquetas deben avisar de que aún no tienen datos.");
check(!html.includes('folder-toggle-icon'), "La carpeta no debe mostrar una flecha de desplegable.");
check(!html.includes('id="community-view"'), "La vista separada de Andalucía debe haberse retirado.");
check(html.indexOf('data-community="es-cn"') < html.indexOf('id="community-stages"') && html.indexOf('id="community-stages"') < html.indexOf('data-community="es-cb"'), "El panel de prueba debe partir de la primera fila.");
const stageCards = [...html.matchAll(/<li class="stage-card" data-stage="([a-z]+)"><button class="stage-card-button" type="button" aria-haspopup="dialog"><span>([^<]+)<\/span><\/button><\/li>/g)];
check(stageCards.length === 5, "El interior de Andalucía debe mostrar cinco etapas.");
check(html.includes('<dialog class="stage-modal" id="stage-modal" aria-labelledby="stage-modal-title">'), "Falta el modal de las etapas.");
check(html.includes('<div class="stage-modal-content"></div>'), "Falta el contenedor dinámico del modal.");
check(new Set(stageCards.map((match) => match[1])).size === 5, "Hay etapas duplicadas en el interior.");
for (const stage of catalog.etapas) {
  const label = { eso: "ESO", cfgb: "CFGB" }[stage.codigo] || stage.nombre;
  check(stageCards.some((match) => match[1] === stage.codigo && match[2] === label), `Falta la etapa ${label} en el interior.`);
}
const siteJs = await readFile(resolve(dist, "site.js"), "utf8");
const scriptHash = createHash("sha256").update(siteJs).digest("hex").slice(0, 12);
check(html.includes('src="./site.js?v=' + scriptHash + '"'), "El HTML no apunta a la versión actual del script.");
check(siteJs.includes('lastInRow.after(expansion)') && siteJs.includes('aria-expanded'), "El panel no sigue la fila de la carpeta seleccionada.");
check(siteJs.includes('stageModal.showModal()') && siteJs.includes('stageModal.close()'), "Las subcarpetas no abren y cierran el modal.");
check(siteJs.includes('button.disabled = preview'), "Las subcarpetas de maqueta deben permanecer inactivas.");
check(siteJs.includes('fetch("./catalogo.json")') && siteJs.includes('renderMatterCard') && siteJs.includes('renderDocuments'), "El modal debe obtener y listar los datos del catálogo.");
check(siteJs.includes("renderOpenOptions(openOptions, territoryCode)") && siteJs.includes('"Optativas de desarrollo abierto"'), "El modal de Bachillerato debe mostrar las fichas informativas separadas.");
check(siteJs.includes("renderReferredScopes(catalog, referredScopes, territoryCode)") && siteJs.includes('"Diversificación"'), "El modal de ESO debe mostrar las fichas de ámbitos por remisión.");
check(siteJs.includes('writeStageRoute') && siteJs.includes('syncFromLocation'), "Faltan las rutas compartibles de las etapas.");
check(siteJs.includes('create("span", "matter-code", matter.codigo)') && siteJs.includes('jsonLink.prepend(createJsonIcon())'), "Cada materia debe mostrar su abreviatura y el icono SVG del JSON.");
check(siteJs.includes('makeActionLink("Publicación oficial"') && siteJs.includes('makeActionLink("PDF archivado"') && siteJs.includes('makeActionLink("Consultar incidencias"'), "Normativa e incidencias deben enlazarse como botones con iconos.");
check(siteJs.includes('"/blob/main/incidencias/" + territoryCode + ".md"'), "El modal debe enlazar el registro de incidencias de la comunidad seleccionada.");
check(siteJs.includes('actions.append(makeActionLink("Publicación oficial"') && siteJs.includes('actions.append(makeActionLink("PDF archivado"'), "Las fuentes desplegables deben usar los mismos botones con iconos.");
const css = await readFile(resolve(dist, "styles.css"), "utf8");
const styleHash = createHash("sha256").update(css).digest("hex").slice(0, 12);
check(html.includes('href="./styles.css?v=' + styleHash + '"'), "El HTML no apunta a la versión actual del CSS.");
for (const stage of catalog.etapas) {
  check(css.includes('.stage-card[data-stage="' + stage.codigo + '"]'), "Falta el icono de la etapa " + stage.codigo + ".");
  await exists("assets/stages/" + stage.codigo + ".svg");
}
check(css.includes(".community-expansion:not(.community-expansion--preview) .stage-card:hover") && css.includes(".stage-card:hover::after"), "Falta el hover de las subcarpetas reales.");
check(css.includes(".stage-card-button:focus-visible") && css.includes(".stage-modal::backdrop"), "Faltan los estilos accesibles del modal.");
check(css.includes(".matter-list") && css.includes(".matter-detail-columns") && !css.includes(".matter-search"), "La lista de materias debe ser compacta y sin buscador.");
check(css.includes(".open-option-list") && css.includes(".open-option-status"), "Faltan los estilos de las optativas con desarrollo abierto.");
check(css.includes(".matter-details[open] {") && css.includes("background: #f5f9f5;") && css.includes("margin: 5px 0 13px 14px;"), "El desplegable de cada materia debe tener fondo y sangría.");
check(css.includes(".matter-code {") && css.includes(".matter-json-link svg {"), "Faltan los estilos de la abreviatura o del icono JSON.");
const badgeCss = css.match(/\.matter-code \{([^}]+)\}/)?.[1] || "";
const jsonButtonCss = css.match(/\.matter-json-link \{([^}]+)\}/)?.[1] || "";
check(badgeCss.includes("color: #fff;") && jsonButtonCss.includes("color: #fff;"), "La abreviatura y el botón JSON deben conservar texto blanco.");
const secondaryButtonCss = css.match(/\.modal-action-link \{([^}]+)\}/)?.[1] || "";
check(css.includes(".modal-action-link svg {") && css.includes(".matter-source-actions {") && secondaryButtonCss.includes("background: #4e7659;") && secondaryButtonCss.includes("color: #fff;"), "Falta el estilo secundario con SVG y texto blanco.");
check(css.includes(":is(.folder-card--available, .folder-card--preview):not(.folder-card--open):hover"), "Falta el efecto hover de las carpetas interactivas.");
check(css.includes(".folder-card--preview.folder-card--open") && css.includes(".folder-card--preview.folder-card--open::after"), "La carpeta abierta debe mantener el estado hover.");
check(css.includes(".community-expansion {") && css.includes("grid-column: 1 / -1;"), "El panel de etapas no ocupa una fila propia de la cuadrícula.");
check(css.includes("--shadow-left") && css.includes("--shadow-right"), "La sombra no sigue la carpeta seleccionada.");
check(css.includes(".folder-card--open .folder-card-toggle::before") && !css.includes(".folder-card--open .folder-card-toggle::after"), "La carpeta abierta debe mostrar una hoja sin la solapa anterior.");
check(css.includes("transform: translateY(45px) rotate(-2deg) scale(.95)") && css.includes("transition: opacity .22s ease, transform .34s") && css.includes("@media (prefers-reduced-motion: reduce)"), "Falta la animación accesible de apertura del folio.");
check(css.includes(".folder-card--disabled::after") && css.includes("grayscale(1)"), "Falta la escala de grises de las carpetas vacías.");
const folderCards = [...html.matchAll(/<li class="folder-card folder-card--(available|preview|disabled)" data-community="(es-[a-z]{2})">([\s\S]*?)<\/li>/g)];
const folderCodes = folderCards.map((match) => match[2]);
check(folderCodes.length === catalog.territorios.length, "La portada no muestra las 17 carpetas.");
check(new Set(folderCodes).size === catalog.territorios.length, "Hay carpetas de comunidad duplicadas.");
for (const code of publishedTerritories) {
  const folder = folderCards.find((match) => match[2] === code);
  check(folder?.[1] === "available", `La comunidad ${code} tiene datos publicados pero su carpeta no está habilitada.`);
  check(folder && /<button\b/.test(folder[3]) && !/<button\b[^>]*\bdisabled\b/.test(folder[3]), `La carpeta de ${code} debe tener un botón habilitado.`);
}
check(folderCards.filter((match) => match[1] === "available").length === publishedTerritories.size, "Las carpetas disponibles no coinciden con las comunidades con datos.");
check(folderCards.filter((match) => match[1] === "disabled").length === catalog.territorios.length - publishedTerritories.size, "Las comunidades sin datos deben permanecer deshabilitadas.");
check(!html.includes('es-an ·'), "La carpeta de Andalucía debe mostrar solo su código.");
for (const territory of catalog.territorios) {
  check(folderCodes.includes(territory.codigo), `Falta la carpeta de ${territory.nombre}.`);
  check(html.includes(`<span class="folder-name">${territory.nombre}</span>`), `Falta el nombre de ${territory.nombre}.`);
  check(css.includes(`data-community="${territory.codigo}"`), `Falta el estilo de bandera de ${territory.nombre}.`);
  await exists(`assets/flags/${territory.codigo}.png`);
}
await exists("assets/flags/README.md");

const sitemap = await readFile(resolve(dist, "sitemap.xml"), "utf8");
check((sitemap.match(/<url>/g) || []).length === 1, "El sitemap debe contener solo la aplicación principal.");

for (const stage of catalog.etapas) {
  check(
    stage.appPath === `?territorio=${stage.territorio}&etapa=${stage.codigo}#${stage.territorio}`,
    `Ruta de aplicación incorrecta para ${stage.territorio}.${stage.codigo}.`,
  );
  check(!("pagePath" in stage), `La etapa ${stage.codigo} conserva una ruta multipágina obsoleta.`);
  if (stage.implantacion) {
    await exists(stage.implantacion.fichaPath);
    for (const version of stage.implantacion.versiones) {
      const current = catalog.materias.find((matter) => matter.id === version.materiaActualRef);
      check(current?.vigencia.aplicableHastaCurso === "2026/2027", "Falta la versión aplicable en 2026/2027 de " + version.nombre);
      await exists(version.jsonPath);
      const future = JSON.parse(await readFile(resolve(dist, version.jsonPath), "utf8"));
      check(future.vigencia.estado === "programada" && future.vigencia.aplicableDesdeCurso === stage.implantacion.aplicableDesdeCurso &&
        future.territorio === stage.territorio && future.etapa === stage.codigo && future.desarrollos.every((item) => item.curso === 2),
      "Versión de segundo sin calendario o etapa compatibles: " + version.nombre);
    }
  }
}

for (const matter of catalog.materias) {
  await exists(matter.jsonPath);
  const data = JSON.parse(await readFile(resolve(dist, matter.jsonPath), "utf8"));
  check(data.id === matter.id, `El ID de ${matter.jsonPath} no coincide con el catálogo.`);
  check(
    matter.appPath === `?territorio=${matter.territorio}&etapa=${matter.etapa}&materia=${matter.slug}#${matter.territorio}`,
    `Ruta de aplicación incorrecta para ${matter.id}.`,
  );
  check(!("pagePath" in matter), `La materia ${matter.id} conserva una ruta multipágina obsoleta.`);

  for (const incidentId of matter.incidencias) {
    check(
      catalog.incidencias.some((incident) => incident.id === incidentId),
      `Incidencia inexistente ${incidentId} en ${matter.id}.`,
    );
  }
}

const mattersByPath = new Map(catalog.materias.map((matter) => [matter.jsonPath, matter]));
for (const incident of catalog.incidencias.filter((item) => item.jsonPaths)) {
  for (const path of incident.jsonPaths) {
    check(mattersByPath.get(path)?.incidencias.includes(incident.id),
      `La incidencia compartida ${incident.id} debe figurar en ${path}.`);
  }
}
check(mattersByPath.get("data/es-ct/primaria/materias/aranes-i-literatura.json")?.incidencias.includes("CT-PRIM-001") &&
  mattersByPath.get("data/es-ct/eso/materias/segona-llengua-estrangera.json")?.incidencias.includes("CT-ESO-010") &&
  mattersByPath.get("data/es-ct/bachillerato/materias/literatura-catalana.json")?.incidencias.includes("CT-BACH-002"),
  "Las incidencias compartidas de Cataluña deben aparecer en las materias adicionales.");

for (const option of catalog.optativasAbiertas) {
  await exists(option.fichaPath);
  const ficha = JSON.parse(await readFile(resolve(dist, option.fichaPath), "utf8"));
  check(ficha.$schema === "../../../schemas/optativas-abiertas.schema.json" && ficha.fuenteId === option.fuente.id, "La ficha informativa no remite a su esquema y fuente correctos.");
  check(ficha.optativas.some((item) => item.id === option.id), "La ficha informativa no contiene " + option.id + ".");
}

for (const scope of catalog.ambitosPorRemision || []) {
  await exists(scope.fichaPath);
  const document = JSON.parse(await readFile(resolve(dist, scope.fichaPath), "utf8"));
  check(document.$schema === "../../../schemas/ambitos-por-remision.schema.json" && document.fuenteId === scope.fuente.id && document.ambitos.some((item) => item.id === scope.id), "La ficha del ámbito no coincide con su esquema o fuente.");
  check(!catalog.materias.some((item) => item.id === scope.id), "Un ámbito por remisión se presenta como currículo autónomo.");
  for (const reference of [...scope.materiasBaseRefs, ...scope.incorporacionesOpcionales.map((item) => item.materiaRef)]) {
    check(catalog.materias.some((item) => item.id === reference && item.territorio === scope.territorio && item.etapa === scope.etapa), "Materia base inexistente en un ámbito por remisión: " + reference);
  }
}

if (failures.length) {
  console.error(`Validación fallida con ${failures.length} problema(s):`);
  failures.forEach((failure) => console.error(`- ${failure}`));
  process.exit(1);
}

console.log(`Sitio estático válido: ${catalog.materias.length} materias, ${catalog.etapas.length} etapas en el catálogo, ${catalog.incidencias.length} incidencias y ${catalog.progreso.length} comunidades.`);

function check(condition, message) {
  if (!condition) failures.push(message);
}

async function exists(relativePath) {
  try {
    await access(resolve(dist, relativePath));
  } catch {
    failures.push(`Falta ${relativePath}.`);
  }
}
