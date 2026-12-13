# Compatibilidad del esquema 0.11.0

Comprobación técnica realizada el **13 de diciembre de 2026**, al incorporar Infantil de Cataluña. No es un registro de erratas normativas.

La comparación usa el esquema anterior guardado en Git (`a1d2e3515d84576f53935d0bb3348c1fb159bec2`) y el ampliado, mediante `jsonschema` Draft 2020-12 con comprobación de formatos. Se comprueban los 804 documentos anteriores con ambos esquemas: **la ampliación no introduce nuevos errores**. Los cuatro JSON de Infantil de Cataluña validan correctamente.

La validación global detecta **386 errores anteriores en 18 archivos**, reproducibles también con el esquema previo. Por ello no se afirma que la validación completa de los 808 documentos esté limpia. Quedan anotados para una revisión técnica independiente; no se han modificado los currículos de Aragón ni Baleares en esta tarea.

## Categorías

| Campo | Errores | Archivos afectados | Ejemplo |
| --- | ---: | ---: | --- |
| `codigoOficial` | 324 | 15 | Códigos almacenados en `codigoOficial` como `A.5`, no contemplados en el patrón vigente. |
| `tipo` | 1 | 1 | Fuente con `real-decreto`, frente al valor `real_decreto` del esquema. |
| `id` | 61 | 2 | ID de saberes como `projecte-empresarial.P.A.01`, fuera del patrón común; una corrección futura debe actualizar también las referencias. |

Los recuentos por categoría pueden compartir archivo.

## Archivos anteriores afectados

- [data/es-ar/bachillerato/materias/ciencias-de-la-tierra-y-del-medioambiente.json](../data/es-ar/bachillerato/materias/ciencias-de-la-tierra-y-del-medioambiente.json)
- [data/es-ar/bachillerato/materias/cultura-y-patrimonio-de-aragon.json](../data/es-ar/bachillerato/materias/cultura-y-patrimonio-de-aragon.json)
- [data/es-ar/bachillerato/materias/geografia.json](../data/es-ar/bachillerato/materias/geografia.json)
- [data/es-ar/bachillerato/materias/historia-de-espana.json](../data/es-ar/bachillerato/materias/historia-de-espana.json)
- [data/es-ar/bachillerato/materias/historia-del-arte.json](../data/es-ar/bachillerato/materias/historia-del-arte.json)
- [data/es-ar/bachillerato/materias/historia-del-mundo-contemporaneo.json](../data/es-ar/bachillerato/materias/historia-del-mundo-contemporaneo.json)
- [data/es-ar/bachillerato/materias/informatica.json](../data/es-ar/bachillerato/materias/informatica.json)
- [data/es-ar/bachillerato/materias/literatura-universal.json](../data/es-ar/bachillerato/materias/literatura-universal.json)
- [data/es-ar/bachillerato/materias/movimientos-culturales-y-artisticos.json](../data/es-ar/bachillerato/materias/movimientos-culturales-y-artisticos.json)
- [data/es-ar/bachillerato/materias/oratoria.json](../data/es-ar/bachillerato/materias/oratoria.json)
- [data/es-ar/bachillerato/materias/proyecto-de-investigacion-e-innovacion-integrado.json](../data/es-ar/bachillerato/materias/proyecto-de-investigacion-e-innovacion-integrado.json)
- [data/es-ar/bachillerato/materias/sociedad-medioambiente-y-territorios-sostenibles.json](../data/es-ar/bachillerato/materias/sociedad-medioambiente-y-territorios-sostenibles.json)
- [data/es-ar/bachillerato/materias/union-europea.json](../data/es-ar/bachillerato/materias/union-europea.json)
- [data/es-ar/cfgb/materias/ciencias-aplicadas.json](../data/es-ar/cfgb/materias/ciencias-aplicadas.json)
- [data/es-ar/eso/materias/atencion-educativa.json](../data/es-ar/eso/materias/atencion-educativa.json)
- [data/es-ar/eso/materias/musica.json](../data/es-ar/eso/materias/musica.json)
- [data/es-ib/bachillerato/materias/projecte-empresarial.json](../data/es-ib/bachillerato/materias/projecte-empresarial.json)
- [data/es-ib/bachillerato/materias/treball-d-investigacio-analisi-i-creativitat.json](../data/es-ib/bachillerato/materias/treball-d-investigacio-analisi-i-creativitat.json)

## Comprobaciones de la ampliación

Los cuatro ejes de Infantil de Cataluña validan sin errores. Se verifica además que el esquema rechaza: ciclos sin criterios ni desarrollo de final de etapa, un desarrollo de etapa atribuido simultáneamente a un ciclo, una etapa sin criterios, la mezcla de saberes por ciclo en el desarrollo de final de etapa y un código oficial con formato inválido.

El [cotejo de Infantil de Cataluña](es-ct/REVISION-INFANTIL.md) y la validación del sitio son comprobaciones separadas. La existencia de estos fallos previos no es una errata de su decreto y no se traslada al registro de incidencias de Cataluña.
