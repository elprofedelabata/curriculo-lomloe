# Revisión de Bachillerato de Castilla-La Mancha

Los tres lotes suman 50 JSON cotejados y revisados. Las 20 decisiones fueron confirmadas por el usuario el 1 de diciembre de 2026. El [registro de Castilla-La Mancha](../../incidencias/es-cm.md#bachillerato--decisiones-revisadas) reúne las 20 decisiones confirmadas y aplicadas.

## Alcance

- El [anexo II del Decreto 83/2022](normativa/bachillerato/2022-07-12-decreto-83-2022-curriculo-bachillerato.pdf#page=30) contiene 49 entradas con currículo propio. Cuando la introducción y las competencias son comunes a I y II, el inventario cuenta una entrada con dos desarrollos.
- El [Decreto 19/2024](normativa/bachillerato/2024-04-09-decreto-19-2024-modificacion-bachillerato.pdf#page=6) añade Unión Europea como optativa de 1.º (páginas 6–10), modifica pasajes de Diseño y Latín y actualiza los horarios en el anexo IV (páginas 11–15).
- El artículo 15 en la redacción de 2024 sitúa la Segunda Lengua Extranjera entre las optativas de oferta obligada. La introducción de [Lengua Extranjera](normativa/bachillerato/2022-07-12-decreto-83-2022-curriculo-bachillerato.pdf#page=248) presenta el marco curricular compartido para primera y segunda lengua. El [inventario](inventario.json) cuenta el currículo común una vez.
- La [Orden 179/2025](normativa/eso-bachillerato/2025-12-09-orden-179-2025-optativas-de-centro.pdf) regula la oferta de optativas que define cada centro. Los 50 currículos inventariados corresponden a desarrollos autonómicos publicados.

## Primer lote

| Materia | Páginas del Decreto 83/2022 | Competencias | Curso | Criterios por curso | Saberes por curso |
| --- | ---: | ---: | --- | ---: | ---: |
| Análisis Musical | 30–35 | 5 | 1.º y 2.º | 10 / 12 | 11 / 9 |
| Anatomía Aplicada | 35–40 | 5 | 1.º | 15 | 45 |
| Artes Escénicas | 40–47 | 5 | 1.º y 2.º | 17 / 17 | 30 / 27 |
| Biología, Geología y Ciencias Ambientales | 47–53 | 6 | 1.º | 17 | 48 |
| Biología | 53–58 | 6 | 2.º | 12 | 37 |
| Ciencias Generales | 58–64 | 6 | 2.º | 15 | 32 |
| Total | 30–64 | 33 | 8 desarrollos | 115 | 239 |

Análisis Musical y Artes Escénicas conservan las competencias comunes y los criterios y saberes separados por curso. La [corrección oficial de febrero de 2024](normativa/bachillerato/2024-02-12-correccion-decreto-83-2022.pdf) se aplica a la competencia 1 de Biología y a las competencias 3 y 5 de Ciencias Generales.

## Segundo lote

Veinte materias desde Coro y Técnica Vocal hasta Griego, en las páginas 64–183. Suman 119 competencias específicas, 25 desarrollos, 357 criterios y 665 saberes.

- La corrección oficial se aplica a las cinco competencias de Dibujo Técnico Aplicado a las Artes Plásticas y al Diseño, a la competencia 5 de Dibujo Técnico, a la competencia 6 de Física y a la competencia 3 de Geografía. La lista rectificada de Dibujo Técnico tiene dos erratas adicionales que se documentan como corrección editorial confirmada.
- En Diseño se incorporan los dos párrafos que la modificación de 2024 publica juntos para la competencia 3. El decreto original había unido y truncado esos pasajes. El resto de la competencia conserva la procedencia del anexo de 2022.
- En Griego se conservan los bloques I–V y, dentro del bloque I, los apartados A y B. Los identificadores internos de saber usan letras A–E conforme al esquema común.

## Tercer lote

Veintitrés materias desde Historia de España hasta Volumen, en las páginas 183–341 del Decreto 83/2022, y Unión Europea, en las páginas 6–10 del Decreto 19/2024. Suman 150 competencias específicas, 30 desarrollos, 472 criterios y 884 saberes.

- En Historia de España se incorporan las cuatro rectificaciones oficiales del DOCM. Afectan a un pasaje de la competencia 5, a los descriptores de las competencias 6 y 7 y a un saber del bloque A.
- En Latín se aplica el párrafo que el Decreto 19/2024 sustituye en la competencia 1. Los bloques I–V y los apartados A y B siguen el mismo criterio de identificación interna que en Griego.
- En Literatura Dramática y Literatura Universal se conservan los apartados anidados. Los tres subapartados cuyo título contiene por sí solo un saber se representan con un saber del mismo texto.
- Las cuatro decisiones editoriales del lote corresponden a Historia de la Música y de la Danza, Psicología, Técnicas de Expresión Gráfico-plástica y Tecnología e Ingeniería. Se recogen en el registro como CM-BACH-013 a CM-BACH-016.

La auditoría final del 1 de diciembre de 2026 normaliza ocho menciones del topónimo en Coro y Técnica Vocal, Economía, Griego y Literatura Dramática. Las cuatro decisiones están confirmadas y aplicadas.

## Cotejo y reproducción

El auditor coteja con Poppler 3.034 elementos y sus páginas de procedencia, comprueba 2.211 enlaces a descriptores con el anexo I y valida los 50 JSON contra el esquema común. En las páginas compartidas, consume el texto de cada materia hasta el título de la siguiente.

```powershell
python scripts/extract-es-cm-bachillerato.py --write
python scripts/audit-es-cm-bachillerato.py
node scripts/build-site.mjs
node scripts/validate-site.mjs
```

El extractor requiere PyMuPDF. El auditor usa `pdftotext` y `jsonschema`, que admite cargarse desde una carpeta local con `--packages`.
