# Revisión de Infantil de Cataluña

Los **cuatro ejes** del anexo 2 del Decreto 21/2023 están extraídos, cotejados y revisados el **13 de diciembre de 2026**. Se conservan en catalán. Los JSON quedan en estado `revisado`, con la fuente comprobada y las [cinco decisiones de normalización](../../incidencias/es-ct.md#infantil--incidencias-revisadas) confirmadas por el usuario y aplicadas.

## Cobertura

| Eje | Páginas del PDF | Competencias | Criterios de final de etapa | Saberes del primer ciclo | Saberes del segundo ciclo |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Eix 1. Un infant que creix amb autonomia i confiança](../../data/es-ct/infantil/materias/eix-1-autonomia-i-confianca.json) | 18–23 | 4 | 13 | 16 | 37 |
| [Eix 2. Un infant que es comunica amb diferents llenguatges](../../data/es-ct/infantil/materias/eix-2-comunicacio-i-llenguatges.json) | 23–30 | 2 | 11 | 24 | 48 |
| [Eix 3. Un infant que descobreix l'entorn amb curiositat](../../data/es-ct/infantil/materias/eix-3-descoberta-de-lentorn.json) | 30–35 | 3 | 13 | 10 | 28 |
| [Eix 4. Un infant que forma part de la diversitat del món que l'envolta](../../data/es-ct/infantil/materias/eix-4-diversitat-del-mon.json) | 35–38 | 2 | 9 | 12 | 21 |
| Total | 18–38 | 11 | 46 | 62 | 134 |

El resultado contiene **11 competencias específicas, 46 criterios, 196 saberes y 253 procedencias** de competencias, criterios y saberes. Los cuatro archivos incluyen las introducciones propias de los ejes y los enunciados y desarrollos narrativos completos de las competencias. Las páginas 23, 30 y 35 se comparten entre ejes. El anexo 2 comienza en la página 16 y termina en la **38**, donde también empieza el anexo 3; su introducción general, las competencias clave del anexo 1 y las situaciones de aprendizaje del anexo 3 se conservan en el PDF, fuera de los cuatro JSON de ejes.

## Representación en el esquema 0.11.0

El [artículo 6, página 7](normativa/infantil/2023-02-07-decreto-21-2023-curriculo-infantil.pdf#page=7), distingue las competencias comunes a ambos ciclos, los criterios de final de etapa y los saberes por ciclos. Su apartado 7 declara orientativos los elementos del primer ciclo. Cada archivo mantiene tres desarrollos, con esta organización:

```json
[
  { "ciclo": 1, "orientativo": true },
  { "ciclo": 2, "orientativo": false },
  { "ambito": "final-etapa" }
]
```

El ejemplo omite las listas de contenido. En los archivos reales, los dos ciclos contienen sus bloques de saberes y `criteriosEvaluacion: []`; el tercer desarrollo contiene todos los criterios publicados y `bloquesSaberes: []`. Los criterios no se duplican ni se atribuyen al primer ciclo. El esquema permite listas de criterios vacías en ciclos únicamente si existe el desarrollo de final de etapa con criterios, y exige saberes en los desarrollos por curso o ciclo. Los archivos anteriores siguen admitidos.

Cada bloque incluye `competenciaEspecificaRef`, porque el decreto publica los saberes bajo la competencia correspondiente. Esto conserva esa relación sin deducir una asociación individual entre cada criterio y cada saber; `saberesBasicosRefs` queda vacío. Tampoco se inventan vínculos individuales con descriptores operativos ni competencias clave.

La unidad curricular es un **eje de desarrollo y aprendizaje**, representado mediante la estructura común de `materia`. Las abreviaturas **EAC, ECL, EEC y EDM** son internas del proyecto. Las competencias conservan los números impresos 1–4, 1–2, 1–3 y 1–2. Los criterios y saberes se publican con viñetas sin número: `codigoOficial` es `null`. Los ID `cri-etapa-N-M`, las letras de bloque y los ID de saberes son referencias internas, no nomenclatura oficial. En estos últimos el número 1 o 2 indica el ciclo.

Se respeta la existencia de bloques solo en segundo ciclo: **Aproximació al llenguatge escrit** y **Relació amb les tecnologies digitals**. No se crean sus equivalentes en primero. Se mantienen los saberes parecidos o parcialmente redundantes que aparecen como viñetas separadas, incluidos los de lateralidad y los de reconocimiento de situaciones de medida. No son errores de extracción ni se fusionan.

La entrada en vigor es el **10 de febrero de 2023**, al día siguiente de su publicación; la disposición final primera establece la implantación en **2022/2023** para toda la etapa (página 13).

## Cotejo y control

- El extractor obtiene líneas, estilos y coordenadas con PyMuPDF, y comprueba el SHA-256 del original antes de generar los archivos.
- El auditor lee el PDF completo con **Poppler**, sin importar el extractor. Reconstruye el orden de las introducciones, competencias, descripciones, criterios y saberes de los cuatro ejes y lo compara íntegramente con el contenido canónico, revirtiendo únicamente las cuatro normalizaciones textuales documentadas.
- Se contrastan por separado los criterios bajo cada competencia, los dos ciclos, los bloques, la ausencia de códigos oficiales inventados y las 253 procedencias, incluido el contenido que cruza páginas.
- Se inspeccionaron visualmente el artículo 6, los límites entre ejes, los bloques exclusivos de segundo ciclo y las páginas de las cinco propuestas de normalización. La página 38 se incluye completa hasta el inicio del anexo 3.

El cotejo detectó y corrigió la pérdida de espacios aislados entre tramos tipográficos en cursiva y puntuación. También se corrigió el localizador inicial del catálogo, que terminaba el anexo 2 en la página 37: contiene saberes hasta la 38. Ambos son ajustes de extracción o documentación, no incidencias del decreto.

Reproducción:

```powershell
python scripts/extract-es-ct-infantil.py
python scripts/audit-es-ct-infantil.py
node scripts/build-site.mjs
node scripts/validate-site.mjs
```

La opción `--write` del extractor regenera los cuatro JSON. Las cinco decisiones editoriales están localizadas en el registro de Cataluña, confirmadas por el usuario y aplicadas. Infantil queda completado dentro del alcance del proyecto, sin incidencias pendientes.

## Validación del esquema y compatibilidad

Los cuatro JSON validan el esquema 0.11.0 y sus formatos de fecha y URL. Se comprueba que rechaza cinco representaciones inválidas de ciclos, etapa y códigos. La comparación de los 804 documentos anteriores con el esquema de Git y el ampliado no añade errores. Se detectaron 386 fallos de validación que ya existían en 18 documentos de Aragón y Baleares; están documentados en la [nota técnica de compatibilidad](../REVISION-ESQUEMA-0.11.0.md), sin modificar esos currículos ni confundirlos con incidencias del decreto catalán. La validación global del repositorio no está libre de errores, aunque el cotejo y la validación de los cuatro ejes sí pasan.
