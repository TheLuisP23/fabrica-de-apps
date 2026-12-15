# Informe de modificación: Mis Gastos

**Resultado:** ✅ lista para desplegar  
**Costo estimado de IA:** US$ 2.76 · **Duración:** 7.1 min

## Cambio pedido

- Cambiar el estilo de la interfaz de Bootstrap 3 a Bootstrap 5 en todas las pantallas
- Cambia F2-C1: Con Bootstrap 5 el fondo de btn-primary es rgb(13, 110, 253) (ya no rgb(51, 122, 183)) y la clase navbar-default no existe; ahora se exige navbar + navbar-expand, sin navbar-default, y nav-link en los enlaces
- Cambia F2-C2: El color calculado esperado de ingreso-guardar y categoria-guardar cambia a rgb(13, 110, 253) y la barra de las demás páginas debe tener también navbar-expand

## Lo que no se construyó

- «Usar Bootstrap 3 en la interfaz de la aplicación»: Reemplazada por la línea 7: la interfaz deja de usar Bootstrap 3 y pasa a Bootstrap 5 en todas las pantallas (cubierta por F2)

## Criterios de aceptación

| Criterio | Resultado esperado | Pruebas | Estado |
|---|---|---|---|
| F1-C1 (api) | responde 201 con {"id": 1, "monto": 12.5, "tipo": "Comida"}, y GET /api/gastos responde 200 con una lista de exactamente 1 elemento igual a ese objeto | 1 | ✅ |
| F1-C2 (api) | responde 201 y el campo tipo de la respuesta es "Transporte" (sin espacios al inicio ni al final); GET /api/gastos devuelve 1 elemento con tipo "Transporte" | 1 | ✅ |
| F1-C3 (api) | cada petición responde 422 y GET /api/gastos devuelve una lista vacía [] | 1 | ✅ |
| F1-C4 (api) | cada petición responde 422 y GET /api/gastos devuelve una lista vacía [] | 2 | ✅ |
| F1-C5 (api) | responde 200 con 2 elementos; el primero tiene tipo "Ocio" y monto 20, el segundo tipo "Comida" y monto 5 (más reciente primero; el id del primero es mayor) | 1 | ✅ |
| F1-C6 (api) | responde 200 con una lista que contiene un elemento con monto 7.25 y tipo "Café" | 1 | ✅ |
| F1-C7 (ui) | se ve el elemento gastos-vacio con el texto "Aún no hay gastos registrados" y hay 0 elementos gasto-item | 1 | ✅ |
| F1-C8 (ui) | aparece exactamente 1 gasto-item cuyo gasto-item-monto muestra "12.50" y cuyo gasto-item-tipo muestra "Comida"; gasto-monto queda vacío y gasto-tipo vuelve al valor "" (opción "Elige una categoría"); gastos-vacio deja de estar visible; tras recargar la página sigue habiendo 1 gasto-item con "12.50" y "Comida" | 2 | ✅ |
| F1-C9 (ui) | gasto-error es visible con el texto "El monto debe ser mayor que 0", hay 0 elementos gasto-item y GET /api/gastos devuelve [] | 2 | ✅ |
| F1-C10 (ui) | gasto-error es visible con el texto "El tipo de gasto es obligatorio" y hay 0 elementos gasto-item | 1 | ✅ |
| F1-C11 (ui) | gasto-error deja de estar visible (o queda con texto vacío) y aparece 1 gasto-item con gasto-item-tipo "Pan" | 1 | ✅ |
| F1-C12 (ui) | hay 2 gasto-item; el primero muestra "20.00" y "Ocio", el segundo "5.00" y "Comida"; gastos-vacio no está visible | 1 | ✅ |
| F1-C13 (api) | cada petición responde 422 (el tipo debe coincidir exactamente con el nombre de una categoría de clase gasto) y GET /api/gastos devuelve [] | 1 | ✅ |
| F1-C14 (ui) | el select gasto-tipo tiene exactamente 3 opciones en este orden: "Elige una categoría" (value "", seleccionada), "Comida" (value "Comida") y "Ocio" (value "Ocio"); no hay opción "Sueldo"; gasto-sin-categorias no está visible | 1 | ✅ |
| F1-C15 (ui) | gasto-sin-categorias es visible con el texto "Primero crea una categoría de gastos en Categorías" y gasto-tipo tiene solo la opción "Elige una categoría" | 1 | ✅ |
| F2-C1 (ui) 🆕 | gasto-guardar tiene las clases "btn" y "btn-primary" y su estilo calculado background-color es "rgb(13, 110, 253)"; gasto-monto tiene la clase "form-control"; navegacion tiene las clases "navbar" y "navbar-expand" y no tiene la clase "navbar-default"; nav-gastos tiene la clase "nav-link" | 1 | ✅ |
| F2-C2 (ui) 🆕 | ambos botones tienen las clases "btn" y "btn-primary" con background-color calculado "rgb(13, 110, 253)"; ingreso-monto y categoria-nombre tienen la clase "form-control"; en /ingresos.html, /categorias.html y /reportes.html existe 1 elemento navegacion con las clases "navbar" y "navbar-expand" | 1 | ✅ |
| F2-C3 (ui) 🆕 | en cada página hay exactamente 1 elemento link cuyo atributo href contiene "vendor/bootstrap5/css/bootstrap.min.css", 0 elementos link cuyo href contiene "vendor/bootstrap/css/" (Bootstrap 3) y 0 elementos script cuyo src contiene "jquery" o "vendor/bootstrap/js/" | 1 | ✅ |
| F3-C1 (ui) | pantalla-titulo muestra "Gastos"; dentro de navegacion están visibles nav-gastos, nav-ingresos, nav-categorias y nav-reportes con los textos "Gastos", "Ingresos", "Categorías" y "Reportes" | 1 | ✅ |
| F3-C2 (ui) | la URL termina en "/ingresos.html", pantalla-titulo muestra "Ingresos", ingreso-monto es visible y hay 0 elementos gasto-monto en la página | 1 | ✅ |
| F3-C3 (ui) | tras nav-categorias la URL termina en "/categorias.html" y pantalla-titulo muestra "Categorías"; tras nav-reportes la URL termina en "/reportes.html" y pantalla-titulo muestra "Reportes"; tras nav-gastos la URL es la raíz "/" y pantalla-titulo muestra "Gastos" | 1 | ✅ |
| F4-C1 (api) | responde 201 con {"id": 1, "nombre": "Comida", "clase": "gasto"} y GET /api/categorias responde 200 con [{"id": 1, "nombre": "Comida", "clase": "gasto"}] | 1 | ✅ |
| F4-C2 (api) | responde 201 y la respuesta tiene nombre "Sueldo" y clase "ingreso" | 1 | ✅ |
| F4-C3 (api) | cada petición responde 422 y GET /api/categorias devuelve []; en cambio un nombre de exactamente 50 caracteres con clase "gasto" responde 201 | 1 | ✅ |
| F4-C4 (api) | las dos primeras responden 409; la tercera responde 201; GET /api/categorias devuelve exactamente 2 elementos | 1 | ✅ |
| F4-C5 (api) | ?clase=gasto responde 200 con los nombres ["Comida", "Ocio"] en ese orden; ?clase=ingreso responde 200 con ["Sueldo"]; sin parámetro responde 200 con los 3 en orden de id ascendente (Comida, Sueldo, Ocio); ?clase=otra responde 422 | 1 | ✅ |
| F4-C6 (api) | responde 200 con una lista que contiene un elemento con nombre "Billetera" y clase "ingreso" | 1 | ✅ |
| F4-C7 (ui) | categorias-gasto-vacio es visible con el texto "Aún no hay categorías de gastos", categorias-ingreso-vacio es visible con el texto "Aún no hay categorías de ingresos", y hay 0 categoria-gasto-item y 0 categoria-ingreso-item; categoria-clase tiene seleccionado el valor "gasto" | 1 | ✅ |
| F4-C8 (ui) | hay exactamente 1 categoria-gasto-item con el texto "Comida" y 1 categoria-ingreso-item con el texto "Sueldo"; categoria-nombre queda vacío; categorias-gasto-vacio y categorias-ingreso-vacio no están visibles; tras recargar la página siguen ambos elementos | 1 | ✅ |
| F4-C9 (ui) | categoria-error es visible con el texto "El nombre de la categoría es obligatorio", hay 0 categoria-gasto-item y GET /api/categorias devuelve [] | 1 | ✅ |
| F4-C10 (ui) | categoria-error es visible con el texto "Ya existe una categoría con ese nombre" y sigue habiendo exactamente 1 categoria-gasto-item | 1 | ✅ |
| F4-C11 (ui) | categoria-error deja de estar visible (o queda con texto vacío) y aparece 1 categoria-gasto-item con el texto "Ocio" | 1 | ✅ |
| F5-C1 (api) | responde 201 con {"id": 1, "monto": 1500, "tipo": "Sueldo"} y GET /api/ingresos responde 200 con una lista de exactamente 1 elemento igual a ese objeto | 1 | ✅ |
| F5-C2 (api) | responde 201 y el campo tipo de la respuesta es "Efectivo" | 1 | ✅ |
| F5-C3 (api) | cada petición responde 422 y GET /api/ingresos devuelve [] | 1 | ✅ |
| F5-C4 (api) | cada petición responde 422 y GET /api/ingresos devuelve [] | 1 | ✅ |
| F5-C5 (api) | responde 200 con 2 elementos; el primero tiene tipo "Efectivo" y monto 50, el segundo tipo "Sueldo" y monto 1000 (más reciente primero) | 1 | ✅ |
| F5-C6 (api) | GET /api/gastos devuelve solo 1 elemento (tipo "Comida") y GET /api/ingresos devuelve solo 1 elemento (tipo "Sueldo") | 1 | ✅ |
| F5-C7 (api) | responde 200 con una lista que contiene un elemento con monto 1234.56 y tipo "Sueldo" | 1 | ✅ |
| F5-C8 (ui) | ingresos-vacio es visible con el texto "Aún no hay ingresos registrados", hay 0 ingreso-item, e ingreso-sin-categorias es visible con el texto "Primero crea una categoría de ingresos en Categorías" | 1 | ✅ |
| F5-C9 (ui) | el select ingreso-tipo tiene exactamente 3 opciones en este orden: "Elige una categoría" (value "", seleccionada), "Sueldo" y "Efectivo"; no hay opción "Comida"; ingreso-sin-categorias no está visible | 1 | ✅ |
| F5-C10 (ui) | aparece exactamente 1 ingreso-item cuyo ingreso-item-monto muestra "1500.00" y cuyo ingreso-item-tipo muestra "Sueldo"; ingreso-monto queda vacío e ingreso-tipo vuelve al valor ""; ingresos-vacio deja de estar visible; tras recargar sigue habiendo 1 ingreso-item | 1 | ✅ |
| F5-C11 (ui) | en (a) y (b) ingreso-error es visible con el texto "El monto debe ser mayor que 0"; en (c) muestra "El tipo de ingreso es obligatorio"; en todos los casos hay 0 ingreso-item y GET /api/ingresos devuelve [] | 3 | ✅ |
| F5-C12 (ui) | ingreso-error deja de estar visible (o queda con texto vacío) y aparece 1 ingreso-item con ingreso-item-tipo "Sueldo" | 1 | ✅ |
| F5-C13 (ui) | hay 2 ingreso-item; el primero muestra "50.00" y "Efectivo", el segundo "1000.00" y "Sueldo"; ingresos-vacio no está visible | 1 | ✅ |
| F6-C1 (api) | responde 200 con {"gastos": {"total": 0, "por_tipo": []}, "ingresos": {"total": 0, "por_tipo": []}} | 1 | ✅ |
| F6-C2 (api) | responde 200 con {"gastos": {"total": 27.5, "por_tipo": [{"tipo": "Ocio", "total": 20}, {"tipo": "Comida", "total": 7.5}]}, "ingresos": {"total": 1250, "por_tipo": [{"tipo": "Sueldo", "total": 1000}, {"tipo": "Efectivo", "total": 250}]}} | 1 | ✅ |
| F6-C3 (api) | gastos.total es 20 y gastos.por_tipo es [{"tipo": "Comida", "total": 10}, {"tipo": "Ocio", "total": 10}] (a igual total, orden por tipo ascendente; los totales se redondean a 2 decimales) | 1 | ✅ |
| F6-C4 (ui) | reporte-gastos-total muestra "0.00" y reporte-ingresos-total muestra "0.00"; reporte-gastos-vacio es visible con el texto "No hay gastos para mostrar" y reporte-ingresos-vacio con "No hay ingresos para mostrar"; hay 0 reporte-gasto-fila y 0 reporte-ingreso-fila | 1 | ✅ |
| F6-C5 (ui) | reporte-gastos-total muestra "27.50"; hay 2 reporte-gasto-fila: la primera con reporte-gasto-categoria "Ocio", reporte-gasto-monto "20.00", reporte-gasto-porcentaje "73%" y reporte-gasto-barra con style.width "73%"; la segunda con "Comida", "7.50", "27%" y ancho "27%"; reporte-ingresos-total muestra "1250.00"; hay 2 reporte-ingreso-fila: la primera "Sueldo", "1000.00", "80%", ancho "80%"; la segunda "Efectivo", "250.00", "20%", ancho "20%"; cada reporte-gasto-barra y reporte-ingreso-barra tiene la clase "progress-bar"; reporte-gastos-vacio y reporte-ingresos-vacio no están visibles | 1 | ✅ |
| F6-C6 (ui) | hay 1 reporte-gasto-fila con "Comida", "8.00", "100%" y reporte-gasto-barra con style.width "100%"; reporte-gastos-total muestra "8.00"; sigue habiendo 0 reporte-ingreso-fila | 1 | ✅ |

## Etapas

| Etapa | Intento | Resultado | Segundo | US$ acumulado |
|---|---|---|---|---|
| Spec | 1 | ✅ | 151 | 0.76 |
| Pruebas (fase roja) | 1 | ✅ | 240 | 1.29 |
| Implementación y QA | 1 | ✅ | 397 | 2.29 |
| Revisión | 1 | ✅ | 424 | 2.76 |

## Revisión independiente

Revisé la API (rutas.py), el esquema, la migración 001 y las 4 páginas con su JS y CSS, comparándolos con la spec. No encontré fallos bloqueantes. Todo el SQL usa parámetros. Las tablas que se interpolan en las consultas ("gastos"/"ingresos") las fija el código, no el usuario. El texto del usuario se pinta siempre con textContent. No hay código que detecte el entorno de pruebas. Las 4 páginas enlazan solo Bootstrap 5, sin jQuery ni Bootstrap 3, y la barra de navegación tiene las clases y enlaces que pide la spec. La validación del cliente y del servidor coincide con los criterios, incluidos el recorte de espacios, el límite de 50 caracteres, el 409 por duplicado dentro de la misma clase y el 422 si el tipo no es una categoría de la clase correcta. Los reportes agrupan por el texto exacto del tipo, redondean a 2 decimales y ordenan por total descendente y luego por tipo. Ese orden por punto de código equivale al orden binario UTF-8 de SQLite. Las listas salen por id descendente y los selects de categorías por id ascendente. Solo encontré un detalle menor de robustez con montos enteros enormes.

- **menor** · `app/rutas.py`: Un monto entero JSON muy grande no se rechaza con 422: provoca un error 500. math.isfinite() lanza OverflowError con enteros que no caben en un float. Si el entero sí cabe en un float pero supera 2^63-1, el error lo lanza sqlite3 al insertarlo. No se pierden datos, pero el cliente recibe un error interno en lugar de una respuesta de validación.
