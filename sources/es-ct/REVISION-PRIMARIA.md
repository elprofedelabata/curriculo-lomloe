# Cotejo de Primaria de Cataluña

Las diez áreas del anexo 2 del Decreto 175/2022 están extraídas, cotejadas y revisadas en catalán. Los JSON conservan las introducciones, competencias específicas, criterios de evaluación y saberes. Las ocho decisiones de normalización se confirmaron el 13 de diciembre de 2026 y están aplicadas en los diez JSON revisados. [Registro de incidencias](../../incidencias/es-ct.md#primaria--incidencias-revisadas).

| Área | Páginas del PDF | Competencias | Criterios por ciclo | Saberes por ciclo |
| --- | ---: | ---: | ---: | ---: |
| [Aranès i Literatura a l’Aran](../../data/es-ct/primaria/materias/aranes-i-literatura.json) | 48–67 | 10 | 23 / 23 / 23 | 37 / 46 / 46 |
| [Llengua Castellana i Literatura](../../data/es-ct/primaria/materias/llengua-castellana-i-literatura.json) | 48–67 | 10 | 23 / 23 / 23 | 37 / 46 / 46 |
| [Llengua Catalana i Literatura](../../data/es-ct/primaria/materias/llengua-catalana-i-literatura.json) | 48–67 | 10 | 23 / 23 / 23 | 37 / 46 / 46 |
| [Llengua Estrangera](../../data/es-ct/primaria/materias/llengua-estrangera.json) | 68–89 | 10 | 23 / 25 / 25 | 43 / 52 / 53 |
| [Segona Llengua Estrangera](../../data/es-ct/primaria/materias/segona-llengua-estrangera.json) | 90–101 | 10 | — / — / 24 | — / — / 39 |
| [Coneixement del Medi Natural, Social i Cultural](../../data/es-ct/primaria/materias/coneixement-del-medi-natural-social-i-cultural.json) | 102–124 | 10 | 32 / 32 / 33 | 39 / 46 / 50 |
| [Educació Artística](../../data/es-ct/primaria/materias/educacio-artistica.json) | 125–141 | 4 | 11 / 11 / 11 | 41 / 46 / 47 |
| [Educació en Valors Cívics i Ètics](../../data/es-ct/primaria/materias/educacio-en-valors-civics-i-etics.json) | 142–150 | 4 | — / — / 17 | — / — / 28 |
| [Educació Física](../../data/es-ct/primaria/materias/educacio-fisica.json) | 151–172 | 5 | 15 / 15 / 15 | 58 / 58 / 58 |
| [Matemàtiques](../../data/es-ct/primaria/materias/matematiques.json) | 173–193 | 8 | 19 / 20 / 21 | 48 / 59 / 63 |

El resultado reúne **81 competencias, 556 criterios, 1.215 saberes y 26 desarrollos**, contando los elementos tal como se entregan en los diez archivos. Hay ocho capítulos curriculares. Las cinco áreas lingüísticas comparten la introducción de las páginas 45–47. Aranés, castellano y catalán también comparten el currículo de las páginas 48–67. Aranés mantiene su aplicación en Aran. [Anexo 2 del DOGC](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=45).

## Aplicación

- **Educación en Valores Cívicos y Éticos** se representa una sola vez en el tercer ciclo. El artículo 8.2 exige cursarla en quinto o sexto y permite añadirla en otros cursos con criterios formulados por el centro. [Artículo 8](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=10).
- **Segunda Lengua Extranjera** tiene un desarrollo único. El artículo 8.9 permite que el centro la ofrezca en su proyecto lingüístico. El anexo 2 deja el desarrollo sin etiqueta de ciclo. El JSON lo sitúa en el ciclo superior, siguiendo la referencia de XTEC, y conserva la oferta como optativa. [Artículo 8.9](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=11). [Referencia de XTEC](https://xtec.gencat.cat/ca/projectes/plurilinguisme/sobre/marc-normatiu/).
- **Educación Artística** conserva un mismo currículo con cuatro bloques publicados para cada ciclo. Los apartados Percepció i anàlisi y Creació i interpretació quedan bajo su bloque correspondiente.
- La implantación empezó en 1.º, 3.º y 5.º en 2022/2023 y continuó en 2.º, 4.º y 6.º en 2023/2024. [Disposición final primera](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=31).

El Decreto 480/2024 actualiza el indicador **CPSAA3 de Primaria** en el anexo 1 y sustituye los horarios. Las áreas del anexo 2 conservan sus propios textos. La resolución judicial de 2025 afecta a la organización en ámbitos y no cambia los elementos de estos currículos. A 13 de diciembre de 2026 la segunda modificación continúa en tramitación. [Decreto 480/2024](normativa/educacion-basica/2024-12-17-decreto-480-2024-modificacion-educacion-basica.pdf#page=2). [Publicación del fallo](normativa/educacion-basica/2025-10-23-resolucion-edf-3921-2025-sentencia-educacion-basica.pdf). [Expediente en tramitación](https://governobert.gencat.cat/ca/transparencia/normativa-i-informacio-interes-juridic/normativa/normativa-en-tramit/edu/en-tramit/dmod175-2).

## Verificación

Las abreviaturas de área, letras de bloque e ID de saberes pertenecen al proyecto. Los criterios conservan la numeración impresa. Cada competencia, criterio y saber lleva sus páginas de procedencia. El anexo explica que las relaciones entre criterios y saberes son flexibles. Las listas de referencias individuales se guardan vacías.

El extractor lee las coordenadas del PDF y recupera la correspondencia Unicode de los glifos que faltan en la capa de texto. Conserva todas las viñetas y la jerarquía de bloques y apartados, incluidos los cambios de página. El original archivado mantiene su SHA-256. El cotejo con Poppler comprueba las 149 páginas del anexo, el texto de cada elemento, sus páginas, la posición de los criterios por ciclo y la cobertura textual. Comprueba también que el extractor reproduce los JSON con las correcciones editoriales aplicadas.

```powershell
python scripts/extract-es-ct-primaria.py --write
python scripts/audit-es-ct-primaria.py
node scripts/build-site.mjs
node scripts/validate-site.mjs
```
