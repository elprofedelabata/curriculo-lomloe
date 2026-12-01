# Revisión de CFGB de Castilla-La Mancha

Los dos ámbitos comunes están extraídos, cotejados y revisados. El usuario confirmó las seis decisiones el 1 de diciembre de 2026. El [registro de Castilla-La Mancha](../../incidencias/es-cm.md#cfgb--decisiones-revisadas) reúne las seis decisiones editoriales confirmadas y aplicadas.

## Fuentes y representación

El [anexo V del Decreto 82/2022](normativa/eso/2022-07-12-decreto-82-2022-curriculo-eso-cfgb.pdf#page=251) publica el currículo completo de Ciencias Aplicadas y Comunicación y Ciencias Sociales. La disposición adicional tercera, apartados 2 y 3, remite a ese anexo para los módulos I y II de ambos ámbitos, en la página 21. El [artículo undécimo.2.2 del Decreto 78/2024](normativa/cfgb/2024-11-05-decreto-78-2024-modificacion-grado-basico.pdf#page=8) mantiene expresamente esa remisión. Su anexo I, en las páginas 10–19, sitúa ambos ámbitos en los dos cursos y establece la distribución horaria por título.

El currículo de cada ámbito se publica para el conjunto del ciclo. El JSON reproduce los criterios y saberes en los desarrollos de 1.º y 2.º, con identificadores internos distintos por curso. La programación de los centros concreta su distribución. La presencia de un elemento en ambos desarrollos representa su pertenencia al marco común del ciclo.

Los descriptores se conservan por competencia específica. Los criterios y los saberes aparecen en listas separadas en el anexo. Las abreviaturas de los ámbitos y los identificadores individuales de saberes son internos del proyecto.

El campo `codigoOficial` de cada curso conserva los códigos del anexo I del Decreto 78/2024. Ciencias Aplicadas usa 3163 en 1.º y 3164 en 2.º. Comunicación y Ciencias Sociales usa 3161 en 1.º y 3162 en 2.º. La auditoría final del 1 de diciembre de 2026 completó estos metadatos.

La disposición final primera.2 del Decreto 82/2022 implanta el currículo en 1.º en 2022/2023 y en 2.º en 2023/2024, en la página 23. La actualización organizativa de 2024 se implanta en 1.º en 2024/2025 y en 2.º en 2025/2026, según la disposición final primera del Decreto 78/2024, en la página 9. El JSON fecha la entrada en vigor del currículo base el 15 de julio de 2022.

La corrección de febrero de 2024 rectifica la presentación de los anexos del decreto y pasajes del anexo II de ESO. El Decreto 31/2024 modifica el ámbito profesional en el artículo 34.3.c. El texto de los dos ámbitos comunes procede del anexo V de 2022.

## Cobertura

| Ámbito | Páginas del Decreto 82/2022 | Competencias | Criterios del ciclo | Saberes del ciclo | Bloques |
| --- | ---: | ---: | ---: | ---: | --- |
| Ciencias Aplicadas | 251–259 | 8 | 18 | 56 | A–K |
| Comunicación y Ciencias Sociales | 259–268 | 8 | 26 | 62 | A–C |
| Total | 251–268 | 16 | 44 | 118 | 14 |

Al representar los dos cursos, los JSON contienen cuatro desarrollos, 88 criterios y 236 saberes. El bloque B de Comunicación y Ciencias Sociales conserva sus cuatro apartados numerados, con 5, 13, 6 y 4 saberes respectivamente. Los otros bloques tienen listas simples de saberes.

## Cotejo y reproducción

El auditor contrasta el texto de la introducción, los enunciados, las explicaciones, los descriptores, los criterios, los títulos de bloque y apartado y los saberes con una extracción independiente de Poppler. Comprueba 340 elementos con procedencia, incluyendo las dos representaciones por curso, 119 referencias de descriptor con el Perfil de salida y el esquema de ambos JSON. También verifica la igualdad del currículo común entre los dos cursos y los identificadores únicos.

Las dos viñetas del bloque C de Comunicación y Ciencias Sociales que aparecen pegadas a su texto en la página 268 se reconocen como saberes independientes. La falta de coma entre CC1 y CC2 en la competencia 1 se resuelve al extraer cada referencia como elemento de la lista. Estas operaciones se documentan como parte de la extracción.

Las seis correcciones editoriales están aplicadas en los JSON revisados y confirmadas en el registro. El auditor coteja los literales publicados y comprueba las transformaciones documentadas.

```powershell
python scripts/extract-es-cm-cfgb.py --write
python scripts/audit-es-cm-cfgb.py
node scripts/build-site.mjs
node scripts/validate-site.mjs
```

El extractor requiere PyMuPDF. El auditor usa `pdftotext` y `jsonschema`, que admite cargarse desde una carpeta local con `--packages`.
