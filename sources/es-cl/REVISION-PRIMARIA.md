# Revisión de Primaria de Castilla y León

Las diez áreas del anexo III están extraídas, cotejadas y revisadas a fecha de **2 de diciembre de 2026**. Los JSON quedan en estado `revisado`, con la fuente comprobada y las [26 decisiones de revisión](../../incidencias/es-cl.md#primaria--decisiones-revisadas) confirmadas por el usuario y aplicadas.

## Cobertura

La fuente es el [Decreto 38/2022, de 29 de septiembre](normativa/primaria/2022-09-29-decreto-38-2022-curriculo-primaria.pdf#page=71), publicado en el BOCYL 190 de 30 de septiembre de 2022. El PDF original conserva sus 534 páginas y su SHA-256, registrado en el [catálogo normativo](normativa/catalogo.json). Los localizadores siguientes son posiciones del PDF completo, empezando en 1.

| Área | Páginas del anexo III | Competencias | Cursos | Criterios por curso | Contenidos por curso |
| --- | ---: | ---: | --- | --- | --- |
| Ciencias de la Naturaleza | 71–115 | 6 | 1.º a 6.º | 15 / 15 / 18 / 18 / 20 / 20 | 20 / 24 / 25 / 25 / 26 / 24 |
| Ciencias Sociales | 115–163 | 7 | 1.º a 6.º | 18 / 18 / 21 / 21 / 22 / 22 | 16 / 22 / 24 / 25 / 27 / 26 |
| Educación Plástica y Visual | 164–196 | 4 | 1.º a 6.º | 12 / 12 / 12 / 12 / 12 / 12 | 12 / 15 / 22 / 23 / 24 / 24 |
| Música y Danza | 196–243 | 5 | 1.º a 6.º | 17 / 17 / 17 / 17 / 17 / 17 | 26 / 27 / 30 / 29 / 34 / 34 |
| Educación Física | 243–304 | 6 | 1.º a 6.º | 20 / 20 / 20 / 20 / 21 / 21 | 42 / 41 / 47 / 47 / 53 / 53 |
| Lengua Castellana y Literatura | 304–359 | 10 | 1.º a 6.º | 25 / 25 / 26 / 26 / 27 / 27 | 28 / 30 / 31 / 31 / 33 / 33 |
| Lengua Extranjera | 360–412 | 6 | 1.º a 6.º | 12 / 13 / 15 / 15 / 15 / 15 | 73 / 73 / 83 / 83 / 84 / 84 |
| Matemáticas | 413–476 | 8 | 1.º a 6.º | 18 / 18 / 18 / 18 / 18 / 18 | 53 / 58 / 69 / 75 / 80 / 90 |
| Educación en Valores Cívicos y Éticos | 476–495 | 4 | 6.º | 17 | 29 |
| Segunda Lengua Extranjera | 495–523 | 6 | 5.º y 6.º | 15 / 15 | 83 / 83 |

El resultado contiene **62 competencias específicas, 51 desarrollos por curso, 920 criterios y 2.153 contenidos**, con **3.135 procedencias** de competencias, criterios y contenidos. Algunas páginas son compartidas por dos áreas. Los contenidos de las tablas de idiomas se incluyen en estos recuentos, sin duplicar los contenidos comunes de cada área por idioma.

Cada JSON conserva la presentación, las contribuciones a objetivos y competencias clave, las explicaciones de los elementos curriculares y las orientaciones metodológicas en `introduccion`. Incluye los enunciados y desarrollos narrativos de las competencias y todas las viñetas de contenidos, incluidos sus ejemplos.

## Organización y alcance

El artículo 9.4 establece competencias específicas comunes a toda la etapa y criterios y contenidos secuenciados por curso. Por ello, cada desarrollo utiliza `curso`, sin convertir los seis cursos en tres desarrollos por ciclo.

El artículo 15 prevé ocho áreas en todos los cursos y Educación en Valores Cívicos y Éticos en sexto. Permite a los centros impartir Segunda Lengua Extranjera en quinto y sexto; se representa como área optativa de la oferta del centro, con ambos desarrollos publicados. No se presupone que se curse en todos los centros.

Las áreas de profundización o refuerzo que pueden diseñar los centros, previstas también en el artículo 15.3, carecen de un currículo autónomo cerrado en el anexo III. No se inventan competencias, criterios ni contenidos para ellas. La enseñanza de Religión y los proyectos de atención al alumnado que no la curse tampoco añaden un capítulo curricular autonómico a este anexo. Este inventario comprende los diez capítulos efectivamente publicados.

La disposición final primera implanta el currículo en 2022/2023 para primero, tercero y quinto y en 2023/2024 para segundo, cuarto y sexto. `aplicableDesdeCurso` señala el inicio de aplicación del archivo: 2022/2023, excepto Valores, que solo contiene sexto y comienza en 2023/2024. Las notas conservan el calendario de implantación. La entrada en vigor es el **1 de octubre de 2022**.

## Identificadores y tablas de idiomas

Las abreviaturas de área y los identificadores individuales de contenidos son internos del proyecto. Los criterios conservan sus códigos oficiales y los bloques sus letras y títulos publicados. Las viñetas de contenidos tienen `codigoOficial: null`; por ejemplo, `MAT.2.A.2.03` identifica el tercer contenido del segundo apartado del bloque A en segundo.

Lengua Extranjera y Segunda Lengua Extranjera incluyen tablas tituladas «Estructuras sintáctico-discursivas», publicadas **sin letra de bloque**, con columnas para alemán, francés, inglés, italiano y portugués. Para conservarlas en el esquema común se usa una agrupación interna `D`, con apartados `de`, `fr`, `en`, `it` y `pt`. **No es un cuarto bloque oficial**: las letras oficiales A, B y C permanecen intactas. Esta convención figura también en las notas de cada JSON de lenguas.

Las ocho tablas por curso contienen **40 grupos de idioma y 470 contenidos**. Sus identificadores siguen `LE.curso.D.ordinalIdioma.ordinalContenido` o `SLE.curso.D.ordinalIdioma.ordinalContenido`. El ordinal de idioma va de 1 a 5 según el orden de las columnas. Las celdas que continúan en la página siguiente se reúnen dentro del mismo idioma, manteniendo las páginas de procedencia de cada contenido. La representación aprovecha `apartados` del esquema 0.10.0 y no requiere ampliarlo.

La fuente no asigna contenidos directamente a criterios. Por ello, `saberesBasicosRefs` permanece vacío en todos ellos.

## Descriptores y decisiones editoriales

Se conservan los descriptores operativos publicados tanto para cada competencia como para cada criterio: **630 referencias en las competencias y 4.980 en los criterios**, un total de **5.610**. Los códigos pegados sin coma y `CAPSAA3` se normalizan mediante propuestas explícitas en el registro.

El [anexo IV, páginas 524–533](normativa/primaria/2022-09-29-decreto-38-2022-curriculo-primaria.pdf#page=524), contiene 62 filas de competencias y **626 marcas**. Su cotejo con las listas narrativas detecta tres discrepancias, todas en Lengua Castellana y Literatura:

- CE 7: el mapa usa `CPSAA3` donde la lista usa `CPSAA4`, y omite `CE3`.
- CE 8: el mapa omite `STEM3` y `CD1` respecto de la lista.
- CE 10: el mapa omite `CC4` respecto de la lista.

Se toman las enumeraciones narrativas explícitas como base. Es una elección editorial confirmada por el usuario el 2 de diciembre de 2026, documentada en `CL-PRIM-006` a `008` con las dos listas completas. Las diferencias de orden entre listas equivalentes no generan incidencias ni cambian los vínculos.

El registro documenta también erratas de redacción y signos de paréntesis. Las correcciones sobre alemán, francés e italiano se contrastaron con ejemplos de los otros cursos y con [Duden, oder](https://www.duden.de/rechtschreibung/oder), [Duden, Hilfe](https://www.duden.de/rechtschreibung/Hilfe), [Le Robert, peu](https://dictionnaire.lerobert.com/definition/peu) y [Treccani, ma](https://www.treccani.it/vocabolario/ma1/). El fragmento italiano de sexto incorpora una reconstrucción explícita de los ejemplos de disyunción y oposición, confirmada por el usuario y señalada como tal en `CL-PRIM-015`.

## Cotejo y reproducción

El extractor utiliza PyMuPDF para leer texto, coordenadas, párrafos y celdas. El auditor utiliza Poppler de forma independiente, sin importar funciones del extractor. Compara el texto completo de los diez capítulos en el orden de publicación y verifica las páginas exactas de las 3.135 procedencias. Reconstruye expresamente los pasajes originales afectados por las correcciones editoriales confirmadas para que estas no oculten diferencias de extracción.

Las tablas de idiomas se cotejan por columnas mediante las coordenadas de palabras de `pdftotext -bbox`; se verifican su título, los cinco idiomas y todos los contenidos de cada celda. Las páginas 411 y 412 tienen texto girado sin la rotación correspondiente en sus metadatos: se ajustan las coordenadas en memoria, conservando el PDF original. Las viñetas vacías, la viñeta añadida ante un título de apartado de Matemáticas y las diferencias tipográficas se resuelven en la extracción y no se registran como erratas normativas.

El auditor comprueba además las 62 filas y 626 marcas de los mapas, permitiendo únicamente las tres discrepancias documentadas, así como el esquema, los identificadores únicos y las referencias entre criterios y competencias.

```powershell
python scripts/extract-es-cl-primaria.py --write
python scripts/audit-es-cl-primaria.py
node scripts/build-site.mjs
node scripts/validate-site.mjs
```

El extractor requiere PyMuPDF. El auditor requiere Poppler (`pdftotext`) y `jsonschema`; puede recibir la ubicación de este último mediante `--packages`. Ambos verifican el SHA-256 de la fuente antes del cotejo. Los diez JSON superan el esquema 0.10.0, y el cotejo completo termina sin diferencias de cobertura. El esquema no se ha modificado en esta extracción.

Al cerrar Primaria el 2 de diciembre de 2026, la construcción y validación del sitio incluían **715 documentos curriculares revisados**. El registro contiene **458 decisiones confirmadas y ninguna pendiente**; Castilla y León reúne 45 decisiones revisadas entre Infantil y Primaria.

La [auditoría final del 11 de diciembre de 2026](REVISION-FINAL.md) recoge las correcciones posteriores y el estado actual: 102 currículos y 281 decisiones territoriales confirmadas. Los recuentos globales del cierre de esta etapa son históricos.
