# Extracción de ESO de Cataluña

Se han extraído y cotejado 27 JSON curriculares en catalán y tres fichas informativas de Diversificación. Las doce decisiones editoriales quedaron confirmadas el 13 de diciembre de 2026. Valores de cuarto se clasifica como materia común y conserva los tres bloques sobre actividad física que figuran en el decreto. [Inventario](inventario.json). [Registro de incidencias](../../incidencias/es-ct.md#eso--incidencias-revisadas).

| Documentos curriculares | Desarrollos | Competencias | Criterios | Saberes |
| ---: | ---: | ---: | ---: | ---: |
| 27 | 72 | 173 | 1.503 | 2.467 |

El recuento refleja los JSON. Incluye las repeticiones cuando el mismo tramo se representa en varios cursos y cuenta una vez por materia y curso cada identificador de saber compartido por Matemáticas A y B.

## Alcance y fuentes

- El anexo 3 del Decreto 175/2022 aporta la introducción compartida de las materias lingüísticas y el currículo base. Aranés, castellano y catalán comparten capítulo. Educación Plástica, Visual y Audiovisual y Expresión Artística comparten competencias y tienen criterios y saberes propios. Emprendimiento tiene dos capítulos, con repertorios distintos para primero a tercero y para cuarto. [Anexo 3, pp. 194–452](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=194).
- El Decreto 480/2024 añade Cultura Científica, sustituye el currículo de Educación en Valores Cívicos y Éticos y modifica el criterio 5.3 de Física y Química de cuarto. El criterio enlaza al artículo que lo modifica. [Decreto 480/2024](normativa/educacion-basica/2024-12-17-decreto-480-2024-modificacion-educacion-basica.pdf).
- El inventario contabiliza los currículos de materia del anexo 3, con sus modificaciones. La normativa también recoge la oferta de optativas propias de cada centro y las competencias transversales de la etapa. [Artículos 9 y 10](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=11). [Anexo 4](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=453).
- El proyecto de segunda modificación del Decreto 175/2022 seguía en tramitación el 13 de diciembre de 2026. [Expediente](https://governobert.gencat.cat/ca/transparencia/normativa-i-informacio-interes-juridic/normativa/normativa-en-tramit/edu/en-tramit/dmod175-2).

## Representación por curso

Cuando el anexo agrupa cursos, el JSON replica el desarrollo común y conserva la procedencia. La oferta de optativas de primero a tercero y la distribución de determinadas materias entre esos cursos se rigen por el artículo 9. Segunda Lengua Extranjera se ofrece en los cuatro cursos y es optativa para el alumnado. Los números de criterios son los publicados. Las abreviaturas de materias y los identificadores de saber son referencias internas del proyecto. Las listas de vínculos a descriptores y saberes se dejan vacías cuando la norma carece de conexiones individuales.

Matemáticas de cuarto se representa con las opciones A y B en el mismo archivo. Desde 2026/2027 los centros ofrecen ambas y el alumnado cursa una. Comparten competencias y criterios. En B hay dos saberes completos adicionales y se amplía con geometría analítica otro saber que comparten ambas opciones. [Anexo 3, pp. 418–419](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=418). [Orientaciones del Departament, pp. 10–11](normativa/eso/2026-04-15-orientaciones-cuarto-eso.pdf#page=10). [Matemàtiques en JSON](../../data/es-ct/eso/materias/matematiques.json).

Los saberes exclusivos de B son `MAT.4.B.1.2` y `MAT.4.C.2.3`. El saber `MAT.4.C.3.1` mantiene su ID en A y B, con un texto propio en cada variante. Para conservar ambas redacciones al indexar los datos, utiliza el ID del documento, el curso, `variante.codigo` y el `id` del saber.

## Diversificación

El artículo 20.7 establece los ámbitos lingüístico y social, científico-tecnológico y práctico. Las dos primeras fichas remiten a las materias de base y documentan las incorporaciones previstas. El ámbito práctico queda como concreción de centro mediante actividades estructuradas. Educación Física se cursa como materia. [Artículo 20, pp. 19–20](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=19). [Fichas en JSON](../../data/es-ct/eso/ambitos-por-remision.json).

## Cotejo reproducible

`python scripts/extract-es-ct-eso.py --write` regenera los ficheros desde los PDF archivados. `python scripts/audit-es-ct-eso.py` coteja con Poppler la introducción compartida y los 24 capítulos, comprueba los recuentos de criterios, apartados y saberes, verifica el texto actualizado de Física y Química de cuarto y compara los JSON con la extracción regenerada.
