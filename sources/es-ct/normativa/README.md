# Normativa de Cataluña

Fuentes oficiales consultadas y archivadas el **13 de diciembre de 2026**. Se conservan **siete PDF originales del DOGC** para las cinco etapas y tres documentos del Departament sobre cuarto de ESO, la Estada a l’Empresa de Bachillerato y la organización de Grado Básico. El [catálogo](catalogo.json) recoge sus fechas, identificadores, enlaces oficiales, páginas y SHA-256. Los textos están en catalán, salvo el cuerpo del edicto judicial de Bachillerato, publicado en castellano.

El Decreto 175/2022 regula conjuntamente Primaria, ESO y los ámbitos comunes de CFGB: se guarda una sola copia en `educacion-basica/` y se vincula a las tres etapas.

## Documentos archivados

| Etapa | Publicación | PDF local | Publicación oficial |
| --- | --- | --- | --- |
| Infantil | Decret 21/2023 | [PDF · 39 páginas](infantil/2023-02-07-decreto-21-2023-curriculo-infantil.pdf) | [DOGC 8851, 2023-02-09](https://portaldogc.gencat.cat/utilsEADOP/PDF/8851/1955221.pdf) |
| Primaria · ESO · CFGB | Decret 175/2022 | [PDF · 491 páginas](educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf) | [DOGC 8762, 2022-09-29](https://portaldogc.gencat.cat/utilsEADOP/PDF/8762/1928585.pdf) |
| Primaria · ESO · CFGB | Decret 480/2024 — modificación | [PDF · 33 páginas](educacion-basica/2024-12-17-decreto-480-2024-modificacion-educacion-basica.pdf) | [DOGC 9314, 2024-12-19](https://portaldogc.gencat.cat/utilsEADOP/AppJava/PdfProviderServlet?versionId=2063112&type=01) |
| Primaria · ESO | Resolució EDF/3921/2025 — fallo judicial | [PDF · 1 página](educacion-basica/2025-10-23-resolucion-edf-3921-2025-sentencia-educacion-basica.pdf) | [DOGC 9530, 2025-10-29](https://portaldogc.gencat.cat/utilsEADOP/AppJava/PdfProviderServlet?versionId=2116645&type=01) |
| ESO | Canvis en el 4t curs de l’educació secundària obligatòria per al curs 2026-2027 | [PDF · 18 páginas](eso/2026-04-15-orientaciones-cuarto-eso.pdf) | [Departament d’Educació i Formació Professional](https://documents.espai.educacio.gencat.cat/documents_publics/20260415_presentacio_canvis_4_eso.pdf) |
| Bachillerato | Decret 171/2022 | [PDF · 553 páginas](bachillerato/2022-09-20-decreto-171-2022-curriculo-bachillerato.pdf) | [DOGC 8758, 2022-09-22](https://portaldogc.gencat.cat/utilsEADOP/AppJava/PdfProviderServlet?versionId=1927851&type=01) |
| Bachillerato | Edicto — Sentencia 253/2025 | [PDF · 2 páginas](bachillerato/2025-04-15-edicto-sentencia-253-2025-bachillerato.pdf) | [DOGC 9399, 2025-04-24](https://portaldogc.gencat.cat/utilsEADOP/AppJava/PdfProviderServlet?versionId=2084782&type=01) |
| Bachillerato | Decret 103/2026 — modificación | [PDF · 145 páginas](bachillerato/2026-07-07-decreto-103-2026-modificacion-bachillerato.pdf) | [DOGC 9704, 2026-07-09](https://portaldogc.gencat.cat/utilsEADOP/AppJava/PdfProviderServlet?versionId=2160545&type=01) |
| Bachillerato | Estada a l’Empresa | [PDF · 5 páginas](bachillerato/estada-a-lempresa-orientaciones-xtec.pdf) | [Orientaciones de XTEC](https://xtec.gencat.cat/ca/curriculum/batxillerat/estadaempresa/) |
| CFGB | Cicles formatius de formació professional de grau bàsic — instrucciones del Departament, 10.06.2026 | [PDF · 27 páginas](cfgb/2026-06-10-doigc-grado-basico.pdf) | [DOIGC de Grado Básico](https://documents.espai.educacio.gencat.cat/IPCNormativa/DOIGC/CUR_FPGB.pdf) |

## Localizadores para la extracción

Las páginas son posiciones dentro del archivo PDF, empezando por 1; no corresponden a la paginación interna de los anexos.

- **Infantil:** Decreto 21/2023. Anexo 1, páginas 14–15: competencias clave. Anexo 2, páginas 16–38: **cuatro ejes de desarrollo y aprendizaje**, con competencias, criterios y saberes de los dos ciclos. Se conservará esta organización, sin sustituirla por las tres áreas de otras comunidades. Anexo 3, páginas 38–39: situaciones de aprendizaje.
- **Primaria:** anexo 2 del Decreto 175/2022, páginas 45–193. La modificación de 2024 cambia también el descriptor CPSAA3 de Primaria; no afecta solo a ESO.
- **ESO:** anexo 3 del Decreto 175/2022, páginas 194–452. El Decreto 480/2024 añade Cultura Científica en su anexo 1, páginas 5–17, sustituye Educació en Valors Cívics i Ètics en su anexo 2, páginas 18–28, y cambia el criterio 5.3 de Física i Química de cuarto en el artículo 4.c, página 3.
- **Bachillerato:** anexo 2 del Decreto 171/2022, páginas 39–547. El anexo 1 del Decreto 103/2026, páginas 10–138, contiene descripciones añadidas o modificadas. Su artículo 10.2, página 8, cambia además la introducción de los saberes de **todas** las materias del anexo 2 original.
- **CFGB** — El anexo 6 del Decreto 175/2022, páginas 458–487, publica los dos ámbitos comunes y Educación Física. El apartado 2.2 de las instrucciones del Departament organiza los dos ámbitos por curso e integra Educación Física en Ciencias Aplicadas. El Decreto 480/2024 modifica la permanencia hasta los 21 años. El texto curricular procede del anexo 6 original. [Informe de CFGB](../REVISION-CFGB.md).

El Decreto 175/2022 contiene además el perfil de salida en el anexo 1, páginas 33–44; las competencias transversales en el anexo 4, páginas 453–455; y las situaciones de aprendizaje en el anexo 5, páginas 456–457. Sus horarios originales del anexo 7 se sustituyen por el anexo 3 del Decreto 480/2024, páginas 29–33, implantado desde 2025/2026.

## Diversificación

El **artículo 20 del Decreto 175/2022, páginas 19–20**, regula los programas de Diversificación. Las fichas documentan la remisión a materias de los ámbitos lingüístico y social y científico-tecnológico, y la concreción de centro del práctico. [Fichas JSON](../../../data/es-ct/eso/ambitos-por-remision.json). [Orientaciones de XTEC](https://xtec.gencat.cat/ca/curriculum/diversitat-i-inclusio/mesures-i-suports/addicionals/programes-de-diversificacio-curricular/).

## Modificaciones y aplicación por cursos

La **disposición final primera del Decreto 103/2026, página 8**, establece la aplicación de lo relativo a primero de Bachillerato y de los artículos 7, 8 y 9 en **2026/2027**, y del resto de artículos referentes a segundo en **2027/2028**. El calendario enlaza cada versión de sustitución con la materia que se imparte en 2026/2027. [Calendario en JSON](../../../data/es-ct/bachillerato/implantacion.json).

Se archivan las publicaciones originales por separado. Los enlaces del [Portal Jurídic](https://portaljuridic.gencat.cat/ca/inici/) sirven para comprobar sus afectaciones, sin confundir el texto consolidado informativo con el PDF publicado en el DOGC.

## Anulaciones judiciales que deben tenerse en cuenta

- **Educación Básica:** la Resolución EDF/3921/2025 publica el fallo sobre los artículos 10.1.h, 10.3 y un inciso de 10.9, así como una frase del anexo 7. El PDF fecha la sentencia en 2025 en el preámbulo y en 2015 en el apartado «Resolc». Desde 2026/2027 los centros ofrecen Matemáticas A y B en cuarto, según las instrucciones del Departament. [Instrucciones del Departament](https://documents.espai.educacio.gencat.cat/IPCNormativa/DOIGC/DOIGC_Curriculum.pdf#page=202). [Informe de ESO](../REVISION-ESO.md).
- **Bachillerato:** el edicto publica el fallo firme de la Sentencia 253/2025 sobre el Decreto 171/2022. Afecta a preceptos de organización en ámbitos, al peso del Treball de Recerca en la nota final y a un inciso de la oferta de segunda lengua extranjera. Se archiva el fallo publicado, no la sentencia íntegra. Debe leerse junto con la modificación de 2026.

## Seguimiento y siguiente paso

En la comprobación para CFGB del 13 de diciembre de 2026, Gobierno Abierto mantenía **en fase de inicio e información pública** el proyecto de segunda modificación del Decreto 175/2022. El expediente se recoge en `seguimientoNormativo`. [Proyecto de segunda modificación](https://governobert.gencat.cat/ca/transparencia/normativa-i-informacio-interes-juridic/normativa/normativa-en-tramit/edu/en-tramit/dmod175-2).

Las fichas consultadas del DOGC no enlazan correcciones de erratas de las siete publicaciones. Se han contrastado las afectaciones de los tres decretos base en el Portal Jurídic y se han archivado las modificaciones y publicaciones judiciales localizadas.

Las cinco etapas están extraídas y revisadas. [Informe de Infantil](../REVISION-INFANTIL.md). [Informe de Primaria](../REVISION-PRIMARIA.md). [Informe de ESO](../REVISION-ESO.md). [Informe de Bachillerato](../REVISION-BACHILLERATO.md). [Informe de CFGB](../REVISION-CFGB.md). [Inventario](../inventario.json).

Al extraer el texto del Decreto 175/2022 pueden aparecer caracteres de control o letras incorrectas en algunas cabeceras, aunque el PDF se ve correctamente. Son problemas de extracción que se comprobarán visualmente, no erratas normativas que deban trasladarse al registro de incidencias.
