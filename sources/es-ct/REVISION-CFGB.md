# Grado Básico de Cataluña

Los dos ámbitos comunes se han extraído y cotejado en catalán. La revisión del 13 de diciembre de 2026 resuelve cinco incidencias. [Inventario](inventario.json). [Registro de incidencias](../../incidencias/es-ct.md#cfgb--incidencias-revisadas).

| Ámbito o componente publicado | Páginas | Competencias | Criterios del ciclo | Saberes del ciclo |
| --- | ---: | ---: | ---: | ---: |
| Ciències Aplicades | 458–469 | 8 | 25 | 63 |
| Comunicació i Ciències Socials | 470–481 | 8 | 25 | 79 |
| Educació Física, dentro de Ciències Aplicades | 482–487 | 4 | 11 | 32 |
| Total | 458–487 | 20 | 61 | 174 |

Los JSON representan los dos cursos y contienen cuatro desarrollos, 122 criterios y 348 saberes contando ambas representaciones. [Ciències Aplicades](../../data/es-ct/cfgb/materias/ciencies-aplicades.json). [Comunicació i Ciències Socials](../../data/es-ct/cfgb/materias/comunicacio-i-ciencies-socials.json).

## Representación y vigencia

- El anexo 6 del Decreto 175/2022 publica criterios y saberes comunes al ciclo. Se reproducen en los desarrollos de primero y segundo con identificadores diferenciados. La programación de centro concreta la secuenciación. Se conservan los cuatro apartados de comunicación en catalán, castellano y aranés y el bloque de lengua extranjera. [Anexo 6](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=458).
- Educación Física se integra como componente de Ciencias Aplicadas conforme al apartado 2.2 de las instrucciones del Departament. Conserva sus cuatro competencias y sus números de competencia y criterio de origen. Sus 66 horas se asignan al conjunto del ciclo. El centro decide si las concentra en un curso o las distribuye entre ambos. [DOIGC, pp. 5–6](normativa/cfgb/2026-06-10-doigc-grado-basico.pdf#page=5).
- La implantación de Grado Básico comienza en 2022/2023 según la disposición final primera del Decreto 175/2022. El Decreto 480/2024 modifica la edad máxima de escolarización y mantiene el currículo del anexo 6. El proyecto de segunda modificación seguía en tramitación el 13 de diciembre de 2026. [Calendario original](normativa/educacion-basica/2022-09-27-decreto-175-2022-curriculo-educacion-basica.pdf#page=31). [Modificación de 2024](normativa/educacion-basica/2024-12-17-decreto-480-2024-modificacion-educacion-basica.pdf#page=2). [Expediente en tramitación](https://governobert.gencat.cat/ca/transparencia/normativa-i-informacio-interes-juridic/normativa/normativa-en-tramit/edu/en-tramit/dmod175-2).

## Cotejo reproducible

`python scripts/extract-es-ct-cfgb.py --write` reconstruye los dos archivos. `python scripts/audit-es-ct-cfgb.py` coteja con Poppler los textos y los recuentos del anexo y verifica que los JSON coincidan con la extracción regenerada.
