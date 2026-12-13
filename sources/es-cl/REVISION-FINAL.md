# Auditoría final de Castilla y León

**Correcciones aprobadas y aplicadas el 11 de diciembre de 2026.** La auditoría inicial se realizó sobre el commit 76d5eb58d3b5d6461c43b43e8d9b20098395acb1. Se han regenerado **37 JSON**; los otros 65 conservan sus archivos. Los nueve PDF originales permanecen intactos.

Castilla y León queda con **102 currículos revisados y 281 decisiones confirmadas y aplicadas**, sin decisiones pendientes. La ficha de Lengua y Cultura Gallega sigue separada de los currículos autonómicos cerrados. Los fallos de extracción se documentan aquí; las erratas del original se reúnen en el [registro territorial](../../incidencias/es-cl.md).

El [detalle de auditoría](AUDITORIA-DETALLE.json) conserva el diagnóstico anterior, las transformaciones aprobadas y los controles antes y después. Los nombres textoActual y textoPropuesto de ese contrato editorial se refieren al diagnóstico, no a cambios pendientes.

## Resultado comprobado

| Etapa | JSON | Competencias | Desarrollos | Criterios | Contenidos | Referencias a descriptores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Infantil | 3 | 12 | 12 | 230 | 531 | 0 |
| Primaria | 10 | 62 | 51 | 920 | 2153 | 5610 |
| ESO y Diversificación | 39 | 228 | 79 | 1469 | 3082 | 10742 |
| Bachillerato | 48 | 292 | 63 | 1109 | 2339 | 9664 |
| CFGB, incluida Formación física | 2 | 18 | 4 | 90 | 219 | 520 |
| Total | 102 | 612 | 209 | 3818 | 8324 | 26536 |

Infantil tiene además 64 vínculos con competencias clave, sin descriptores numerados. Se comprueban **12.756 objetos de procedencia**: 12.754 de competencias, criterios y contenidos, más las dos procedencias de las variantes A y B de Matemáticas de cuarto de ESO.

Los nueve auditores de texto y mapas pasan el cotejo completo con Poppler y la validación del esquema. Las decisiones editoriales se comparan reconstruyendo la redacción publicada. Los siete extractores reproducen los 102 JSON; se verifican identificadores únicos, referencias internas, cursos y ciclos, inventario, metadatos y páginas de procedencia. Los nueve PDF mantienen sus SHA-256 y su número de páginas.

La construcción local y la validación del sitio incluyen **804 currículos, 40 etapas territoriales y 694 decisiones confirmadas**. Los totales de competencias, criterios y referencias no cambian con esta corrección; el total de contenidos disminuye en tres por la representación fiel de los párrafos de Chino.

## Estructura y extracción corregidas

### Bloques de Literatura Universal y Taller de Artes Plásticas

| Materia de ESO | Error corregido | Representación final | PDF |
| --- | --- | --- | --- |
| [Literatura Universal](../../data/es-cl/eso/materias/literatura-universal.json), 4.º | El título y los seis contenidos de B estaban incorporados a A. | A: 8 contenidos; B: 6; C: 9. Se mantienen los 23 contenidos. LU.4.A.08 termina en «Montesquieu.». | [488](normativa/eso/2022-09-29-decreto-39-2022-curriculo-eso.pdf#page=488) |
| [Taller de Artes Plásticas](../../data/es-cl/eso/materias/taller-de-artes-plasticas.json), 3.º | Los títulos y contenidos de B y D estaban incorporados a A y C. | A: 5; B: 15; C: 17; D: 9. Se mantienen los 46 contenidos. Los títulos se separan de TAP.3.A.05 y TAP.3.C.17. | [625–626](normativa/eso/2022-09-29-decreto-39-2022-curriculo-eso.pdf#page=625) |

El extractor reconoce las letras y títulos aunque la capa de texto no incluya un espacio después del punto. Estos tres bloques recuperados no se registran como omisiones del documento original.

### Párrafos gramaticales de Chino

En [Lengua y Cultura China](../../data/es-cl/eso/materias/lengua-y-cultura-china.json) el agrupador interno D conserva ahora cada párrafo completo. Los cambios de fuente o de página no lo fragmentan ni unen al siguiente.

| Curso | Unidades anteriores | Unidades finales | Corrección | Páginas |
| --- | ---: | ---: | --- | --- |
| 1.º | 14 | 14 | Se mantiene la separación y se restituye la continuidad de caracteres partidos por línea, como «星期 二». | 463 |
| 2.º | 16 | 16 | Se reúne «Orden básico», se separa «Expresión de la entidad» y se distinguen interés y gustos, afirmación y negación. | 467–468 |
| 3.º | 21 | 24 | Se separan lugar e inclusión, y modalidad, afirmación y negación. | 473–474 |
| 4.º | 34 | 28 | Se reúnen orden básico, modalidad, interrogación y exclamación; se separan inclusión de exclusión y adición. | 478–480 |
| Total | 85 | 82 | Se conserva el texto de origen, además de las correcciones editoriales aprobadas. | |

D sigue siendo un agrupador interno: la sección gramatical se publica sin letra de bloque. La revisión ha comprobado las páginas completas y los cambios de página, incluidos los caracteres que antes quedaban repartidos entre dos identificadores.

### Espacios y cierre de puntuación

Se han aplicado **128 restituciones de espacios en 112 elementos de 32 archivos**: las 113 del diagnóstico y otras 15 recuperadas al corregir la misma causa en el lector. No cambian letras ni cifras. El lector conserva los fragmentos que solo contienen espacios; las restituciones puntuales cubren también separaciones visibles que no representa la capa de texto. Se mantienen unidas las palabras «la» y «adverbios», que un lector secundario dividía artificialmente, y los caracteres de los ejemplos chinos.

Entre los casos comprobados figuran «clave CCL», «materias Lengua», «el Bloque D», «materia Lengua», «immer wenn», «conectores temporales» y «movilidad en las aulas». El detalle contiene las rutas, páginas y versiones anterior y corregida de los 112 elementos.

Tecnología conserva «Productos y materiales:» y «Fabricación:», sin añadir un punto después de los dos puntos. En Chino, cri-1-2-4 termina en «digitales.»: se sustituye la coma terminal del PDF por un punto, en lugar de producir «,.».

Las decisiones de puntuación existentes **CL-ESO-053, CL-ESO-054, CL-ESO-059 y CL-ESO-060** se han actualizado: se distingue la sustitución de coma de una adición de punto; se retiran los títulos de bloque y las viñetas con dos puntos de las supuestas omisiones; se trasladan los identificadores de los contenidos de Taller de Artes Plásticas al bloque B.

### Correspondencia de identificadores

La [correspondencia publicada](CORRESPONDENCIA-IDENTIFICADORES.json) contiene **93 entradas de contenidos** y la renumeración de las incidencias de ESO. Admite correspondencias de uno a varios y de varios a uno para los párrafos de Chino. Se ha comprobado que todos los destinos existen y que la resegmentación conserva la secuencia completa de caracteres del texto original.

Los identificadores individuales de contenidos son internos del proyecto. Los criterios no contienen relaciones inventadas con esos saberes, por lo que no había referencias internas que trasladar. La correspondencia permite migrar las referencias guardadas por consumidores externos.

## Registro normativo actualizado

Se incorporan **33 decisiones confirmadas**: una de Primaria, quince de ESO y diecisiete de Bachillerato. Se retiran dos registros antiguos —CL-ESO-013 y CL-ESO-044 en el commit auditado— porque «alumnadouna» e «intencióny» eran pérdidas de espacios de la extracción: las páginas 140 y 457 del PDF muestran correctamente «alumnado una» e «intención y». Se renumera ESO sin huecos y se conserva la correspondencia con los identificadores anteriores.

El balance es **250 − 2 + 33 = 281 decisiones**: 19 de Infantil, 27 de Primaria, 86 de ESO y Diversificación, 127 de Bachillerato y 22 de CFGB. Todas están marcadas como revisadas. Los casos que afectan a ambas lenguas extranjeras se registran por materia para que aparezcan en sus respectivas fichas.

| Corrección del original | Localización | Decisión aplicada |
| --- | --- | --- |
| Doble coma en Ciencias de la Naturaleza | Primaria, introducción, párrafo 67; PDF 80. CL-PRIM-027. | Se conserva una sola coma. |
| «conexión de objetivos (IoT)» | Digitalización de ESO, descripción de CE 1; PDF 166. CL-ESO-072. | Se normaliza como «objetos». |
| «Interpretar y analizar de textos» | Chino de 2.º, criterio 1.1; PDF 464. CL-ESO-073. | Se retira «de». |
| Final incompleto «los cuatro tonos del chino, tanto en.» | Chino de 2.º, criterio 2.2; PDF 464. CL-ESO-074. | Se retira «, tanto en» y se cierra con punto. El criterio ya especifica textos monológicos y dialógicos; no se inventa una continuación. |
| Paréntesis sobrante tras «muelles» | Laboratorio de Ciencias, LC.4.B.08; PDF 347. CL-ESO-075. | Se retira el cierre sin apertura. |
| Paréntesis sin cerrar en compañía | Chino de 4.º, LCC.4.D.18; PDF 480. CL-ESO-076. | Se cierra al final de ese párrafo, sin incorporar el siguiente. |
| Paréntesis sin pareja en 23 unidades funcionales | Nueve unidades de ESO y catorce de Bachillerato. CL-ESO-077 a CL-ESO-085 y CL-BACH-111 a CL-BACH-124. | Se cierran las enumeraciones abiertas o se retiran los cierres sin apertura, manteniendo todos los ejemplos y la agrupación de cada unidad. Las 23 redacciones completas se conservan en el detalle. |
| «sesenta» en ejemplos portugueses | LE.1.D.5.08, LE.2.D.5.08, SLE.1.D.5.05 y SLE.1.D.5.08 de Bachillerato; PDF 618, 631 y 688. CL-BACH-125 y CL-BACH-126. | Se normalizan las cuatro apariciones como «sessenta», que ya utiliza correctamente SLE.2.D.5.08. |
| Dos puntos consecutivos en «in cima a..» | LE.3.D.4.05 de ESO; PDF 435. CL-ESO-086. | Se normaliza el cierre como puntos suspensivos. |
| Repetición de «duración» | LE.1.D.5.04 y LE.1.D.5.05 de Bachillerato; PDF 618. CL-BACH-127. | Se retira la segunda aparición dentro de la misma enumeración. |

Son normalizaciones editoriales aprobadas, no rectificaciones oficiales. Se conserva la notación legítima de los ejemplos, incluidos los paréntesis internos de «ein(e)» y «(não)», los finales franceses en «y» o «de» y el nombre «De Broglie».

## Documentación y controles de regresión

README, checklist, inventario e informes de etapa reflejan las cifras finales. Los recuentos globales de los cierres parciales de Infantil, Primaria, Bachillerato y CFGB se identifican como históricos y remiten a esta revisión.

El auditor transversal comprueba específicamente los tres bloques recuperados, los 82 párrafos de Chino, la presencia de las 128 separaciones de palabras, el equilibrio de los paréntesis de las 23 unidades, los destinos de las 93 correspondencias y las 281 decisiones. Los cotejos de etapa continúan contrastando el texto completo y todas las procedencias con Poppler, sin importar código de los extractores.

La cobertura normativa archivada conserva las cinco etapas, los tres ámbitos de Diversificación y la regla de currículo de centro para Lengua y Cultura Gallega. La corrección del Decreto 40/2022 afecta a disposiciones, no al anexo curricular; la modificación de CFGB de 2026 añade un título al anexo II y no sustituye los contenidos de los ámbitos comunes. Los PDF se conservan íntegros.

## Reproducción

```powershell
python scripts/audit-es-cl-final.py --report tmp/audit-es-cl-final.json
python scripts/audit-es-cl-infantil.py
python scripts/audit-es-cl-primaria.py
python scripts/audit-es-cl-eso.py
python scripts/audit-es-cl-eso-resto.py
python scripts/audit-es-cl-eso-mapas.py
python scripts/audit-es-cl-bachillerato.py
python scripts/audit-es-cl-bachillerato-20.py
python scripts/audit-es-cl-bachillerato-resto.py
python scripts/audit-es-cl-cfgb.py
node scripts/build-site.mjs
node scripts/validate-site.mjs
```

Se necesitan PyMuPDF, Poppler y jsonschema. Los auditores de esquema admiten una carpeta adicional mediante --packages. Estas comprobaciones corresponden a la construcción local del sitio.
