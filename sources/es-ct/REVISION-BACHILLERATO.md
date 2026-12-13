# Bachillerato de Cataluña

Extracción cotejada y revisada el 13 de diciembre de 2026. Se incluyen 62 documentos aplicables en 2026/2027, siete versiones de segundo con aplicación desde 2027/2028 y 15 optativas trimestrales documentadas por separado. [Inventario](inventario.json). [Calendario en JSON](../../data/es-ct/bachillerato/implantacion.json). [Registro de incidencias](../../incidencias/es-ct.md#bachillerato--incidencias-revisadas).

| Aplicación | JSON | Desarrollos | Competencias | Criterios | Saberes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2026/2027 | 62 | 76 | 377 | 1.168 | 1.907 |
| Sustituciones de segundo desde 2027/2028 | 7 | 7 | 39 | 112 | 245 |

El recuento refleja los desarrollos por curso. Castellano y catalán comparten capítulo. Segunda Lengua Extranjera y Estada a l’Empresa tienen un desarrollo común que se representa en ambos cursos.

## Calendario y alcance

- En 2026/2027 se incorporan a primero Biologia, Geologia i Ciències Ambientals, Física i Química, Grec I, Llatí I y las cuatro ampliaciones de ciencias. Las versiones de segundo de Biologia, Física, Geologia i Ciències Ambientals, Química, Empresa i Disseny de Models de Negoci, Grec y Llatí se aplican desde 2027/2028. [Decreto 103/2026, artículo 10 y disposición final primera](normativa/bachillerato/2026-07-07-decreto-103-2026-modificacion-bachillerato.pdf#page=7).
- La introducción de los saberes se identifica por curso y fuente. En primero se aplica la nueva redacción del artículo 10.2. En los capítulos de segundo que continúan vigentes en 2026/2027 se conserva la introducción original para ese curso. El [calendario en JSON](../../data/es-ct/bachillerato/implantacion.json) recoge el texto introductorio que entra en aplicación para segundo en 2027/2028, también en las materias cuyos criterios y saberes permanecen vigentes.
- Nueve optativas anuales publican competencias y encomiendan al profesorado la concreción de criterios y saberes. El campo `concrecionDocente` expresa esa condición. Las 15 optativas trimestrales de los artículos 16 y 17 tienen una [ficha de desarrollo abierto](../../data/es-ct/bachillerato/optativas-abiertas.json). La [Estada a l’Empresa](../../data/es-ct/bachillerato/materias/estada-a-lempresa.json) usa el repertorio institucional de XTEC y conserva los asteriscos de los saberes que deben priorizarse según la duración de la parte teórica. [Orientaciones de XTEC](normativa/bachillerato/estada-a-lempresa-orientaciones-xtec.pdf).
- El Treball de Recerca se regula en el artículo 18. El Decreto 103/2026 le da el mismo peso que al resto de materias en la media final desde 2026/2027. El artículo 6.6 del decreto base remite la concreción del aranés al Conselh Generau d’Aran y al Departament. Batxibac y Religión se rigen por sus publicaciones específicas. El recuento cubre las materias del anexo autonómico y la concreción curricular publicada para Estada a l’Empresa. [Decreto 171/2022](normativa/bachillerato/2022-09-20-decreto-171-2022-curriculo-bachillerato.pdf). [Artículos 7 a 9 del Decreto 103/2026](normativa/bachillerato/2026-07-07-decreto-103-2026-modificacion-bachillerato.pdf#page=6).

## Cotejo

`python scripts/extract-es-ct-bachillerato.py --write` reconstruye los JSON a partir de las fuentes archivadas. `python scripts/audit-es-ct-bachillerato.py` contrasta enunciados, descripciones, criterios y saberes con Poppler y comprueba la cobertura de las 638 páginas de los anexos curriculares. Se conservaron las columnas por curso y las jerarquías de saberes, incluidos los tres niveles de Matemáticas. Las siglas de materias y los identificadores de saber son referencias internas.

La auditoría final recuperó el criterio 1.1 de Moviments Culturals i Artístics restaurando su mapa de caracteres durante la extracción. El PDF archivado conserva su huella original. El cotejo comprueba también si quedan secuencias de caracteres sin descodificar en el cuerpo curricular. [Decreto 171/2022, p. 454](normativa/bachillerato/2022-09-20-decreto-171-2022-curriculo-bachillerato.pdf#page=454). [XTEC, p. 4](https://xtec.gencat.cat/web/.content/curriculum/batxillerat/curriculum-171-2022/materies-de-modalitat/modalitat-general/Moviments-Culturals-i-Artistics.pdf#page=4).

Ampliació de Física conserva los saberes `AFIS.1.D.6` y `AFIS.1.D.9`, que la norma publica con la misma redacción después del estudio de la conservación de la energía mecánica y del de la energía en termodinámica, respectivamente. [Decreto 103/2026, p. 121](normativa/bachillerato/2026-07-07-decreto-103-2026-modificacion-bachillerato.pdf#page=121).
