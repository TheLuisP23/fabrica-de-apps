# Informe de fabricación: Mis Gastos

**Resultado:** ✅ lista para desplegar  
**Costo estimado de IA:** US$ 1.11 · **Duración:** 3.9 min

## Criterios de aceptación

| Criterio | Resultado esperado | Pruebas | Estado |
|---|---|---|---|
| F1-C1 (api) | responde 201 con {"id": 1, "monto": 12.5, "tipo": "Comida"}, y GET /api/gastos responde 200 con una lista de exactamente 1 elemento igual a ese objeto | 1 | ✅ |
| F1-C2 (api) | responde 201 y el campo tipo de la respuesta es "Transporte" (sin espacios al inicio ni al final) | 1 | ✅ |
| F1-C3 (api) | cada petición responde 422 y GET /api/gastos devuelve una lista vacía [] | 1 | ✅ |
| F1-C4 (api) | cada petición responde 422 y GET /api/gastos devuelve una lista vacía [] | 2 | ✅ |
| F1-C5 (api) | responde 200 con 2 elementos; el primero tiene tipo "Ocio" y el segundo tipo "Comida" (más reciente primero) | 1 | ✅ |
| F1-C6 (api) | responde 200 con una lista que contiene un elemento con monto 7.25 y tipo "Café" | 1 | ✅ |
| F1-C7 (ui) | se ve el elemento gastos-vacio con el texto "Aún no hay gastos registrados" y hay 0 elementos gasto-item | 1 | ✅ |
| F1-C8 (ui) | aparece exactamente 1 gasto-item cuyo gasto-item-monto muestra "12.50" y cuyo gasto-item-tipo muestra "Comida"; los campos gasto-monto y gasto-tipo quedan vacíos; gastos-vacio deja de estar visible | 2 | ✅ |
| F1-C9 (ui) | gasto-error es visible con el texto "El monto debe ser mayor que 0" y hay 0 elementos gasto-item | 2 | ✅ |
| F1-C10 (ui) | gasto-error es visible con el texto "El tipo de gasto es obligatorio" y hay 0 elementos gasto-item | 1 | ✅ |
| F1-C11 (ui) | gasto-error deja de estar visible (o queda con texto vacío) y aparece 1 gasto-item con tipo "Pan" | 1 | ✅ |
| F1-C12 (ui) | hay 2 gasto-item; el primero muestra "20.00" y "Ocio", el segundo "5.00" y "Comida" | 1 | ✅ |

## Etapas

| Etapa | Intento | Resultado | Segundo | US$ acumulado |
|---|---|---|---|---|
| Spec | 1 | ✅ | 35 | 0.15 |
| Pruebas (fase roja) | 1 | ✅ | 133 | 0.47 |
| Implementación y QA | 1 | ✅ | 212 | 0.88 |
| Revisión | 1 | ✅ | 235 | 1.11 |

## Revisión independiente

No encontré fallos bloqueantes. La API valida el monto (numérico, finito y mayor que 0, rechaza booleanos) y el tipo (recorta espacios, 1 a 50 caracteres). Devuelve 201 o 422 según la spec, lista por id descendente y guarda en SQLite con parámetros. El frontend usa textContent y valida en el orden que pide la spec, con los mensajes exactos. Muestra \"Datos inválidos\" ante un 422, vacía los campos tras guardar y alterna gastos-vacio. La regla `[hidden]` con `!important` garantiza que los elementos ocultos no se vean. No hay código que detecte el entorno de pruebas. Solo hay detalles menores con valores extremos. Esta revisión es solo de lectura del código: Bash no funcionó porque el sandbox no pudo arrancar, así que no ejecuté pruebas ni la app.

- **menor** · `app/rutas.py`: Un monto entero muy grande provoca un error 500 en vez de 201 o 422. Puede fallar `math.isfinite` (OverflowError al pasar a float) o el INSERT, porque sqlite3 no acepta enteros mayores de 2^63. La spec dice que el monto no tiene límite superior.
- **menor** · `app/static/app.js`: `toFixed(2)` no cumple el formato "exactamente 2 decimales" para montos ≥ 1e21, porque devuelve notación exponencial. Además, montos válidos menores que 0.005 se muestran como "0.00".
- **menor** · `app/static/index.html`: `maxlength=50` cuenta unidades UTF-16 y el servidor cuenta caracteres (code points). Un tipo con emojis u otros caracteres fuera del BMP queda cortado en la interfaz antes de llegar a 50 caracteres.
