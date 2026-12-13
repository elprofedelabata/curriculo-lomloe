# Revisión de Infantil de Castilla y León

Las tres áreas están extraídas, cotejadas y revisadas a fecha de **2 de diciembre de 2026**. Los JSON quedan en estado `revisado`, con la fuente comprobada y las [19 decisiones de revisión](../../incidencias/es-cl.md#infantil--decisiones-revisadas) confirmadas por el usuario y aplicadas.

## Cobertura

El [anexo III del Decreto 37/2022](normativa/infantil/2022-09-29-decreto-37-2022-curriculo-infantil.pdf#page=39) publica las tres áreas. Los cuatro números de las columnas siguientes corresponden al primer ciclo conjunto y a los cursos primero, segundo y tercero del segundo ciclo, en ese orden.

| Área | Páginas del PDF | Competencias | Criterios por desarrollo | Contenidos por desarrollo |
| --- | ---: | ---: | ---: | ---: |
| Crecimiento en Armonía | 39–66 | 4 | 16 / 22 / 22 / 22 | 37 / 49 / 49 / 49 |
| Descubrimiento y Exploración del Entorno | 67–88 | 3 | 8 / 14 / 14 / 14 | 19 / 28 / 28 / 28 |
| Comunicación y Representación de la Realidad | 88–124 | 5 | 20 / 26 / 26 / 26 | 44 / 66 / 67 / 67 |
| Total | 39–124 | 12 | 44 / 62 / 62 / 62 | 100 / 143 / 144 / 144 |

El resultado contiene **12 competencias específicas, 12 desarrollos, 230 criterios y 531 contenidos**, con **773 procedencias** de competencias, criterios y contenidos. La página 88 es compartida por dos áreas. Los localizadores son posiciones del archivo PDF, no su numeración impresa.

Cada JSON conserva la presentación del área, sus contribuciones a objetivos y competencias clave, la explicación de los elementos curriculares y las orientaciones metodológicas en `introduccion`. Incluye los enunciados y desarrollos narrativos de las competencias, además de todos los criterios y viñetas de contenidos publicados.

## Representación

El artículo 8.4 establece competencias específicas comunes a toda la etapa, criterios y contenidos comunes para el primer ciclo y secuenciados por cursos en el segundo. Cada archivo mantiene cuatro desarrollos:

```json
[
  { "ciclo": 1 },
  { "ciclo": 2, "cursoEnCiclo": 1 },
  { "ciclo": 2, "cursoEnCiclo": 2 },
  { "ciclo": 2, "cursoEnCiclo": 3 }
]
```

El ejemplo muestra únicamente los campos de organización; los desarrollos reales contienen también criterios y bloques. `cursoEnCiclo` indica el curso dentro del ciclo y no el curso de toda la etapa. Esta ampliación del esquema, junto con `competenciasClaveRefs` en las competencias específicas, corresponde a `schemaVersion` **0.10.0** y mantiene la compatibilidad con los documentos anteriores.

El decreto vincula las competencias específicas con competencias clave, sin descriptores operativos numerados. Las listas se guardan en `competenciasClaveRefs`; `descriptoresOperativosRefs` queda vacío. Hay **64 referencias en las listas narrativas**. El [mapa del anexo IV, página 125](normativa/infantil/2022-09-29-decreto-37-2022-curriculo-infantil.pdf#page=125), contiene **63 marcas**. La diferencia es `CPSAA` en la CE 3 de Descubrimiento y Exploración del Entorno; `CL-INF-010` documenta la decisión confirmada de priorizar la lista narrativa. La errata `CCEE` de la CE 2 de Comunicación se normaliza como `CCEC`, apoyándose en el artículo 7 y en ese mapa.

Las abreviaturas de área y los identificadores de contenidos son internos del proyecto. Se conserva la numeración oficial de los criterios, y las letras oficiales de los bloques. Los contenidos individuales, publicados con viñetas, tienen `codigoOficial: null`. Por ejemplo, `CA.2.A.1.02` identifica el segundo contenido del bloque A en el primer curso del segundo ciclo. Los criterios de ese desarrollo usan identificadores como `cri-2-c1-1-1`.

La fuente explica que no presenta los contenidos vinculados directamente a cada criterio. Por ello, `saberesBasicosRefs` queda vacío en todos los criterios.

La disposición final primera fija la implantación en 2022/2023 y la tercera, la entrada en vigor al día siguiente de la publicación: **1 de octubre de 2022**.

## Cotejo y reproducción

El extractor usa PyMuPDF para leer texto, coordenadas y separación de párrafos. El auditor utiliza Poppler de forma independiente para comparar el texto íntegro de los tres capítulos en el orden publicado y comprobar las páginas exactas de las 773 procedencias. Reconstruye expresamente los pasajes originales afectados por las correcciones editoriales confirmadas para que estas no oculten diferencias de extracción.

El auditor lee además las coordenadas del mapa con `pdftotext -bbox` y comprueba sus 12 filas y 63 marcas. Solo admite la discrepancia narrativa/mapa documentada. Valida también el esquema, los identificadores únicos y las referencias entre criterios y competencias.

Los saltos de línea en compuestos como «lógico-matemáticas» o «ensayo-error» se normalizan conservando el guion. Se distingue la viñeta del guion que continúa «ensayo-error» en la página 78 por su posición horizontal. Estas operaciones de extracción no se registran como errores normativos.

```powershell
python scripts/extract-es-cl-infantil.py --write
python scripts/audit-es-cl-infantil.py
node scripts/build-site.mjs
node scripts/validate-site.mjs
```

El extractor requiere PyMuPDF. El auditor requiere Poppler (`pdftotext`) y `jsonschema`; puede recibir la ubicación de este último mediante `--packages`.

## Compatibilidad del esquema

Los tres documentos nuevos cumplen el esquema actualizado. También se compararon los resultados de validación de los 702 documentos anteriores con el esquema de la revisión `fcba534` y con el esquema ampliado: los resultados son idénticos y no aparece ningún rechazo nuevo.

Esta comprobación detectó **386 rechazos previos en 18 JSON anteriores**, por restricciones de formato de `codigoOficial`, de `id` y por un valor de tipo de fuente. Por ejemplo, el esquema anterior no admite algunos códigos locales publicados como `A.5` que ya utilizan documentos de Aragón. Este hallazgo corresponde a la compatibilidad técnica de esos formatos y se deja separado del cotejo curricular de Castilla y León. No se han alterado esos documentos ni se han convertido estos rechazos en incidencias de la normativa de Infantil.

Al cerrar Infantil el 2 de diciembre de 2026, la construcción y validación del sitio estaban superadas con **705 materias, 40 etapas territoriales y 432 incidencias**. Los 19 registros de Infantil de Castilla y León están confirmados; las 432 decisiones del catálogo constan revisadas.

La [auditoría final del 11 de diciembre de 2026](REVISION-FINAL.md) recoge las correcciones posteriores y el estado actual: 102 currículos y 281 decisiones territoriales confirmadas. Los recuentos globales del cierre de esta etapa son históricos.
