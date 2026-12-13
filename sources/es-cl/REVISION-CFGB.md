# Revisión de CFGB de Castilla y León

El **4 de diciembre de 2026** quedan extraídos, cotejados y revisados los **dos ámbitos comunes**, con desarrollos diferenciados de primero y segundo. Ambos JSON están en `revisado`, con sus [22 decisiones](../../incidencias/es-cl.md#cfgb--decisiones-revisadas) confirmadas por el usuario el 4 de diciembre de 2026 y aplicadas. Infantil, Primaria, ESO y Bachillerato mantienen sus revisiones cerradas.

## Cobertura

Las páginas son posiciones del [PDF de la Orden EDU/1285/2024](normativa/cfgb/2024-11-26-orden-edu-1285-2024-curriculo-grado-basico.pdf), empezando en 1. Los recuentos por curso siguen el orden primero / segundo.

| Ámbito | Páginas | Competencias | Criterios por curso | Contenidos por curso | Estado |
| --- | --- | ---: | --- | --- | --- |
| Comunicación y Ciencias Sociales | 12–31 | 8 | 23 / 23 | 54 / 54 | Revisado |
| Ciencias Aplicadas, incluida Formación física | 32–52 | 10 | 22 / 22 | 54 / 57 | Revisado |

En total: **18 competencias específicas, cuatro desarrollos, 90 criterios y 219 contenidos**, con **327 procedencias**. Hay **520 referencias a descriptores**: 130 en competencias y 390 en criterios.

Formación física aporta las competencias **9 y 10**, cuatro criterios y once contenidos en cada curso. Sus 22 contenidos están incluidos en el recuento de Ciencias Aplicadas, junto con los 43 contenidos científicos de primero y los 46 de segundo. No se crea un tercer ámbito ni se reinicia la numeración de sus competencias.

## Fuentes y vigencia

El artículo 3.1 de la Orden EDU/1285/2024 remite al anexo I.A y distribuye el currículo por cursos. El artículo 2.1.b integra Formación física en Ciencias Aplicadas; el artículo 3.1.b declara ese bloque común para todos los ciclos. Los módulos del ámbito profesional, Empleabilidad y el proyecto intermodular quedan fuera de esta extracción de ámbitos comunes.

La orden entra en vigor el **3 de diciembre de 2024**, día siguiente a su publicación. La disposición adicional segunda distingue los estudios iniciados antes de 2024/2025. El JSON conserva `aplicableDesdeCurso: 2024/2025` separado de la fecha de entrada en vigor, sin anticipar la vigencia legal a septiembre.

La [Orden EDU/391/2026](normativa/cfgb/2026-04-24-orden-edu-391-2026-modificacion-grado-basico.pdf), archivada y comprobada, añade únicamente el apartado 25 al anexo II: Acceso y Conservación en Instalaciones Deportivas. No modifica el currículo común del anexo I.A. La consulta del [Portal de Educación](https://www.educa.jcyl.es/en/informacion/normativa-educacion/educacion-universitaria-1e800/educacion-secundaria-obligatoria-bachillerato) y las búsquedas en el BOCyL el 4 de diciembre de 2026 localizaron esta modificación, sin otra modificación curricular ni corrección de esta orden en la consulta realizada. Los dos PDF se mantienen íntegros por SHA-256.

## Representación

Se utiliza el esquema **0.10.0**, sin ampliarlo. Las abreviaturas `CCS` y `CA`, los identificadores de contenidos y los ID de enlace son internos del proyecto. Los campos `codigoOficial` de competencias y criterios conservan la numeración publicada. Los contenidos individuales no tienen códigos oficiales y usan `codigoOficial: null`; se conservan las letras, los títulos de bloques y los cuatro apartados de Comunicación en lengua castellana.

En Ciencias Aplicadas, `ce-1` a `ce-8` corresponden al componente científico y `ce-9` y `ce-10` a Formación física. Las dos últimas competencias y los bloques **L, M y N** se identifican con `componente: {"es": "Formación física"}`. Los criterios 9.1 a 10.2 se enlazan a esas competencias. Los bloques científicos conservan las letras A a K y no se renumeran al incorporar los físicos.

Los códigos por curso **3161 / 3162** y **3163 / 3164** proceden de las tablas del anexo II, incluida la ampliación de 2026. Estos últimos identifican los módulos Ciencias aplicadas I y II; Formación física I y II se publica sin código propio, por lo que no se le atribuye uno. El JSON de Ciencias Aplicadas reúne el ámbito completo definido en los artículos 2 y 3, sin confundir ese alcance con el del módulo que tiene código.

No se inventan asociaciones entre criterios y contenidos: `saberesBasicosRefs` queda vacío. Las introducciones y las descripciones de todas las competencias se conservan completas.

## Decisiones confirmadas

Las [22 decisiones](../../incidencias/es-cl.md#cfgb--decisiones-revisadas), `CL-CFGB-001` a `022`, fueron confirmadas por el usuario el 4 de diciembre de 2026 y están aplicadas en los dos JSON revisados. Comprenden 21 ajustes de redacción en 19 incidencias —dos erratas se repiten en ambos cursos—, dos puntos finales y una decisión de representación del curso.

En la página 38, los primeros criterios de Ciencias Aplicadas aparecen inmediatamente después de la CE 8, sin «PRIMER CURSO» ni «Criterios de evaluación». El siguiente tramo sí se titula «SEGUNDO CURSO» (43). Se representa el primero en el curso 1 por esa secuencia, el artículo 3.1, los horarios del anexo II y los mapas de primero de las páginas 57–58. Es una reconstrucción editorial del rótulo omitido; no se atribuye al PDF un encabezado inexistente ni se trasladan contenidos entre cursos.

Las correcciones de redacción incluyen «Casilla y León» como «Castilla y León», «contextos funciones» como «contextos funcionales», concordancias, comas indebidas, el punto duplicado de la CE 3 y el fragmento «utilizando, seleccionando» como «utilizando y seleccionando». Son ajustes editoriales confirmados por el usuario y documentados; no son correcciones oficiales del BOCyL.

## Cotejo independiente y mapas

El extractor utiliza coordenadas de PyMuPDF. El auditor recupera el texto mediante **Poppler**, sin importar el extractor, y consume íntegramente las páginas **12–52**, incluidas introducciones y descripciones. Comprueba el esquema, identificadores únicos, vínculos a competencias y cada página de las 327 procedencias. Los ajustes editoriales se comparan reconstruyendo expresamente el texto publicado.

Se cotejan las páginas **53–62**, con tres matrices de competencias —incluida la de Formación física— y diez matrices de criterios. Las **18 filas competenciales y 90 filas criteriales** coinciden con las listas narrativas: **130 y 390 marcas**, respectivamente. No se añaden ni retiran descriptores.

Las coordenadas de palabras y marcas proceden de Poppler; PyMuPDF se utiliza en este cotejo únicamente para leer la geometría vectorial de los bordes de las celdas. La marca `CC3` del criterio físico 10.2 de primero está cerca del borde superior de su celda. Se asigna por ese borde, no por cercanía al número 10.1 de la fila anterior: el PDF y el JSON coinciden.

La segunda matriz de la página 58 omite `CCEC4` en su cabecera y presenta 33 rótulos de descriptor. Toda la zona CCEC está vacía: el auditor lo comprueba sin inventar una columna ni una referencia. Las otras matrices tienen sus 34 descriptores. Las matrices de Comunicación y Ciencias Sociales usan el rótulo abreviado «Comunicación y Sociedad»; se identifica el ámbito por su capítulo y su numeración. Estas particularidades no cambian el currículo y se documentan aquí sin añadir incidencias que consistan únicamente en conservar la fuente.

Se inspeccionan visualmente los pasajes con decisiones editoriales y las tablas, incluidos el inicio de los criterios de Ciencias Aplicadas, el bloque físico y su matriz de primero. La falta de punto tras la letra G del bloque de segundo es un formato del encabezado: se preservan su letra y título, sin convertirlo en una corrección del texto curricular.

```powershell
python scripts/extract-es-cl-cfgb.py --write
python scripts/audit-es-cl-cfgb.py
node scripts/build-site.mjs
node scripts/validate-site.mjs
```

El extractor requiere PyMuPDF; el auditor, PyMuPDF para la geometría, Poppler (`pdftotext`) y `jsonschema`, cuya ubicación puede indicarse con `--packages`.

Al cerrar CFGB el 4 de diciembre de 2026, el proyecto tenía **804 JSON curriculares revisados**. Castilla y León reúne sus **102 JSON extraídos, cotejados y revisados** de las cinco etapas. La ficha de Lengua y Cultura Gallega se mantiene separada. El registro reúne **663 decisiones confirmadas, sin pendientes**; Castilla y León aporta 250, incluidas las 22 de CFGB.

La [auditoría final del 11 de diciembre de 2026](REVISION-FINAL.md) recoge las correcciones posteriores y el estado actual: 102 currículos y 281 decisiones territoriales confirmadas. Los recuentos globales del cierre de esta etapa son históricos.
