# Auditoría final de Castilla-La Mancha

Auditoría realizada el 1 de diciembre de 2026 sobre los 93 JSON de las cinco etapas y los 13 PDF archivados. Se han completado los códigos oficiales por curso de CFGB. Los cuatro grupos de ajustes editoriales se confirmaron y aplicaron el 1 de diciembre de 2026. Se registran como once decisiones adicionales en el [registro de Castilla-La Mancha](../../incidencias/es-cm.md).

## Cobertura y comprobaciones

| Etapa | JSON | Competencias | Desarrollos | Criterios | Saberes | Referencias a descriptores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Infantil | 3 | 12 | 6 | 90 | 174 | 77 |
| Primaria | 7 | 46 | 19 | 305 | 634 | 331 |
| ESO | 31 | 182 | 61 | 1050 | 1996 | 1258 |
| Bachillerato | 50 | 302 | 63 | 944 | 1788 | 2211 |
| CFGB | 2 | 16 | 4 | 88 | 236 | 119 |
| Total | 93 | 558 | 153 | 2477 | 4828 | 3996 |

Los recuentos incluyen las representaciones por curso de los desarrollos comunes. El inventario y los archivos coinciden uno a uno. Los cinco auditores pasan el cotejo con Poppler y la validación del esquema, con 6826 comprobaciones de procedencia, además de las verificaciones de igualdad entre desarrollos compartidos. Las 3996 referencias a descriptores se han contrastado con los anexos correspondientes.

Se han comprobado los identificadores únicos dentro de cada JSON, las referencias de los criterios a sus competencias, la correspondencia entre cursos o ciclos y desarrollos, las páginas de procedencia y los metadatos de las fuentes. Los 13 PDF conservan la huella SHA-256 y el número de páginas del catálogo. Los cinco extractores reproducen los 93 archivos canónicos.

La generación y validación del sitio local pasan con 702 currículos, 35 etapas territoriales y 413 incidencias. Las 65 decisiones de Castilla-La Mancha están confirmadas y sus transformaciones se verifican en los auditores de etapa.

## Metadatos de CFGB completados

Los dos JSON tenían las abreviaturas internas de ámbito y la oferta en los dos cursos. La auditoría ha añadido el campo `materia.cursos[].codigoOficial`, que el [anexo I del Decreto 78/2024](normativa/cfgb/2024-11-05-decreto-78-2024-modificacion-grado-basico.pdf#page=10) publica expresamente.

| Ámbito | 1.º | 2.º |
| --- | --- | --- |
| [Ciencias Aplicadas](../../data/es-cm/cfgb/materias/ciencias-aplicadas.json) | 3163 | 3164 |
| [Comunicación y Ciencias Sociales](../../data/es-cm/cfgb/materias/comunicacion-y-ciencias-sociales.json) | 3161 | 3162 |

El extractor conserva estos códigos y el auditor los contrasta con la tabla oficial. El catálogo del sitio comprueba también su publicación por curso.

## Ajustes editoriales confirmados y aplicados

Las siguientes observaciones proceden del texto publicado. Los JSON incorporan las correcciones aprobadas por el usuario. Los extractores las reproducen y los auditores reconstruyen la redacción publicada para mantener el cotejo completo y la comprobación de las páginas de procedencia.

| Hallazgo | Localización | Texto publicado | Decisión aplicada |
| --- | --- | --- | --- |
| Fragmento añadido a un saber de Primaria | [Conocimiento del Medio](../../data/es-cm/primaria/materias/conocimiento-del-medio-natural-social-y-cultural.json), primer ciclo, `CM.1.B.06`. [PDF, página 33](normativa/primaria/2022-07-12-decreto-81-2022-curriculo-primaria.pdf#page=33). | «Estrategias básicas de trabajo en equipo.educac» | Se retira el fragmento «educac» y se deja «Estrategias básicas de trabajo en equipo.». |
| Coma al final de un saber de Infantil | [Descubrimiento y Exploración del Entorno](../../data/es-cm/infantil/materias/descubrimiento-y-exploracion-del-entorno.json), segundo ciclo, `DEE.2.B.01`. [PDF, página 31](normativa/infantil/2022-07-12-decreto-80-2022-curriculo-infantil.pdf#page=31). | El saber de pautas para la indagación termina en «deseos de conocimiento,». | Se cambia esa coma final por un punto. |
| Preposición sobrante en las introducciones de las lenguas extranjeras de ESO | [Lengua Extranjera](../../data/es-cm/eso/materias/lengua-extranjera.json) y [Segunda Lengua Extranjera](../../data/es-cm/eso/materias/segunda-lengua-extranjera.json), párrafo 10 de la introducción. [PDF, página 165](normativa/eso/2022-07-12-decreto-82-2022-curriculo-eso-cfgb.pdf#page=165) y [página 218](normativa/eso/2022-07-12-decreto-82-2022-curriculo-eso-cfgb.pdf#page=218). | «es ejemplo de implementación de tanto de estos compromisos» | Se retira la preposición anterior a «tanto» y se escribe «es ejemplo de implementación tanto de estos compromisos». |
| Grafías distintas del nombre de la comunidad | Veinte elementos de nueve JSON, enumerados en la tabla siguiente. | «Castilla la Mancha», «Castilla La Mancha», «Castilla- La Mancha» y «Castilla La-Mancha». | Se usa «Castilla-La Mancha» en esas veinte menciones, siguiendo el criterio de normalización ya aplicado en otras decisiones del registro. |

Los códigos de saber de este informe son identificadores internos del proyecto. Las páginas son posiciones dentro de los PDF, a partir de 1.

### Localización de las veinte menciones normalizadas del topónimo

| JSON | Elementos | Páginas del PDF | Menciones |
| --- | --- | --- | ---: |
| [Crecimiento en Armonía](../../data/es-cm/infantil/materias/crecimiento-en-armonia.json) | `CA.2.D.12` | Decreto 80/2022, 26 | 1 |
| [Lengua Castellana y Literatura de ESO](../../data/es-cm/eso/materias/lengua-castellana-y-literatura.json) | Criterio 1.1 y saber `A.03`, en 1.º y 2.º | Decreto 82/2022, 154–155 y 157 | 4 |
| [Lengua Extranjera de ESO](../../data/es-cm/eso/materias/lengua-extranjera.json) | Introducción, párrafo 10 | Decreto 82/2022, 165 | 1 |
| [Música de ESO](../../data/es-cm/eso/materias/musica.json) | `MUS.1.B.04`, `MUS.1.C.03`, `MUS.2.B.04`, `MUS.2.C.03` y `MUS.4.B.03` | Decreto 82/2022, 206–207 | 5 |
| [Segunda Lengua Extranjera de ESO](../../data/es-cm/eso/materias/segunda-lengua-extranjera.json) | Introducción, párrafo 10 | Decreto 82/2022, 218 | 1 |
| [Coro y Técnica Vocal](../../data/es-cm/bachillerato/materias/coro-y-tecnica-vocal.json) | `CTV.1.A.04` y `CTV.2.A.04` | Decreto 83/2022, 67 y 69 | 2 |
| [Economía](../../data/es-cm/bachillerato/materias/economia.json) | Explicación de la CE 5 y criterios 1.2, 3.2 y 5.1 | Decreto 83/2022, 117–119 | 4 |
| [Griego](../../data/es-cm/bachillerato/materias/griego.json) | `GR.2.E.11` | Decreto 83/2022, 183 | 1 |
| [Literatura Dramática](../../data/es-cm/bachillerato/materias/literatura-dramatica.json) | `LD.2.A.18` | Decreto 83/2022, 265 | 1 |
| Total | | | 20 |

## Alcance normativo y oferta

Se han revisado los decretos de las cinco etapas, las correcciones y modificaciones del catálogo y los horarios. Las asignaciones de cursos de ESO coinciden con el anexo IV en la redacción del Decreto 31/2024. Las materias de Bachillerato incluyen las optativas autonómicas y Unión Europea. Los dos ámbitos de Diversificación tienen currículo propio en la Orden 166/2022.

Las fichas de [Infantil](REVISION-INFANTIL.md), [Primaria](REVISION-PRIMARIA.md), [ESO](REVISION-ESO.md), [Bachillerato](REVISION-BACHILLERATO.md) y [CFGB](REVISION-CFGB.md) documentan la cobertura y las reglas de representación. Las introducciones de Lengua Extranjera de Primaria y Bachillerato presentan el marco compartido para primera y segunda lengua. El ámbito práctico de Diversificación se ofrece por remisión a Tecnología y Digitalización. Las optativas definidas por los centros se autorizan conforme a la Orden 179/2025.

La consulta de la biblioteca normativa oficial y del DOCM se realizó el 1 de diciembre de 2026. La [biblioteca de Infantil](https://educacion.castillalamancha.es/biblioteca-normativa/educacion-infantil) relaciona el Decreto 80/2022 y la Orden 75/2023 con su corrección. La [biblioteca de Bachillerato](https://educacion.castillalamancha.es/biblioteca-normativa/bachillerato) relaciona el Decreto 83/2022, su corrección, el Decreto 19/2024 y la Orden 179/2025. El [Decreto 31/2024](https://educacion.castillalamancha.es/biblioteca-normativa/educacion-secundaria-obligatoria/educacion-secundaria-obligatoria/normativa/decreto-312024-de-25-de-junio) y la [remisión de CFGB del Decreto 78/2024](https://docm.jccm.es/docm/verArchivoHtml.do?ruta=2024%2F11%2F11%2Fhtml%2F2024_8889.html&tipo=rutaDocm) están representados en las fuentes archivadas.

## Reproducción

```powershell
python scripts/audit-es-cm-infantil.py
python scripts/audit-es-cm-primaria.py
python scripts/audit-es-cm-eso.py
python scripts/audit-es-cm-bachillerato.py
python scripts/audit-es-cm-cfgb.py
node scripts/build-site.mjs
node scripts/validate-site.mjs
```

Los auditores requieren Poppler y `jsonschema`, que puede cargarse desde una carpeta local mediante `--packages`.
