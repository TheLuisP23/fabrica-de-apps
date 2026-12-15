# Mis Gastos

Aplicación para registrar gastos e ingresos, con interfaz en Bootstrap 5 y varias pantallas que se recorren desde una barra de navegación. Gastos (/) registra gastos con monto y categoría de gasto. Ingresos (/ingresos.html) registra ingresos con monto y categoría de ingreso, que puede ser un tipo de ingreso o una billetera. Categorías (/categorias.html) permite crear categorías propias de gasto y de ingreso. Reportes (/reportes.html) muestra totales y gráficos de barras por categoría de los gastos y los ingresos. Las listas muestran primero lo más reciente.

## Pedido original

1. Registrar mis gastos de forma básica: solo cuánto gasté y el tipo de gasto
2. Usar Bootstrap 3 en la interfaz de la aplicación
3. Tener distintas pantallas, incluida una para el registro de ingresos
4. Indicar en cada ingreso el tipo de ingreso o a qué billetera pertenece
5. Crear yo mismo las categorías, tanto para gastos como para ingresos, y usarlas al registrarlos
6. Ver reportes visuales con gráficos de mis gastos e ingresos
7. Cambiar el estilo de la interfaz de Bootstrap 3 a Bootstrap 5 en todas las pantallas

## F1 · Registrar y ver gastos

Como persona que controla su dinero quiero anotar cuánto gasté y en qué tipo de gasto para tener un registro básico de mis gastos _(líneas 1, 5)_

- **F1-C1** (api) — **Dado** la base de datos no tiene gastos y existe la categoría de gasto "Comida" (creada con POST /api/categorias {"nombre": "Comida", "clase": "gasto"}), **cuando** se hace POST /api/gastos con {"monto": 12.5, "tipo": "Comida"}, **entonces** responde 201 con {"id": 1, "monto": 12.5, "tipo": "Comida"}, y GET /api/gastos responde 200 con una lista de exactamente 1 elemento igual a ese objeto
- **F1-C2** (api) — **Dado** no hay gastos y existe la categoría de gasto "Transporte", **cuando** se hace POST /api/gastos con {"monto": 10, "tipo": "  Transporte  "}, **entonces** responde 201 y el campo tipo de la respuesta es "Transporte" (sin espacios al inicio ni al final); GET /api/gastos devuelve 1 elemento con tipo "Transporte"
- **F1-C3** (api) — **Dado** no hay gastos, **cuando** se hace POST /api/gastos con monto 0, con monto -5, con monto "abc" y sin el campo monto (cada uno con tipo "Comida"), **entonces** cada petición responde 422 y GET /api/gastos devuelve una lista vacía []
- **F1-C4** (api) — **Dado** no hay gastos y existe la categoría de gasto "Comida", **cuando** se hace POST /api/gastos con monto 5 y tipo "", con tipo "   ", sin el campo tipo, y con un tipo de 51 caracteres, **entonces** cada petición responde 422 y GET /api/gastos devuelve una lista vacía []
- **F1-C5** (api) — **Dado** existen las categorías de gasto "Comida" y "Ocio" y se registraron en este orden {"monto": 5, "tipo": "Comida"} y {"monto": 20, "tipo": "Ocio"}, **cuando** se hace GET /api/gastos, **entonces** responde 200 con 2 elementos; el primero tiene tipo "Ocio" y monto 20, el segundo tipo "Comida" y monto 5 (más reciente primero; el id del primero es mayor)
- **F1-C6** (api) — **Dado** existe la categoría de gasto "Café" y se registró {"monto": 7.25, "tipo": "Café"}, **cuando** se reinicia el servidor y se hace GET /api/gastos, **entonces** responde 200 con una lista que contiene un elemento con monto 7.25 y tipo "Café"
- **F1-C7** (ui) — **Dado** la página principal está abierta y no hay gastos, **cuando** se carga la página, **entonces** se ve el elemento gastos-vacio con el texto "Aún no hay gastos registrados" y hay 0 elementos gasto-item
- **F1-C8** (ui) — **Dado** no hay gastos, existe la categoría de gasto "Comida" (creada por API) y se abre (o recarga) la página principal, **cuando** se escribe 12.5 en gasto-monto, se elige "Comida" en el select gasto-tipo y se pulsa gasto-guardar, **entonces** aparece exactamente 1 gasto-item cuyo gasto-item-monto muestra "12.50" y cuyo gasto-item-tipo muestra "Comida"; gasto-monto queda vacío y gasto-tipo vuelve al valor "" (opción "Elige una categoría"); gastos-vacio deja de estar visible; tras recargar la página sigue habiendo 1 gasto-item con "12.50" y "Comida"
- **F1-C9** (ui) — **Dado** no hay gastos, existe la categoría de gasto "Comida" (creada por API) y se abre (o recarga) la página principal, **cuando** se deja gasto-monto vacío (o con 0), se elige "Comida" en gasto-tipo y se pulsa gasto-guardar, **entonces** gasto-error es visible con el texto "El monto debe ser mayor que 0", hay 0 elementos gasto-item y GET /api/gastos devuelve []
- **F1-C10** (ui) — **Dado** la página principal está abierta y no hay gastos, **cuando** se escribe 10 en gasto-monto, se deja gasto-tipo vacío y se pulsa gasto-guardar, **entonces** gasto-error es visible con el texto "El tipo de gasto es obligatorio" y hay 0 elementos gasto-item
- **F1-C11** (ui) — **Dado** existe la categoría de gasto "Pan" (creada por API), se abre (o recarga) la página principal y se mostró un error en gasto-error (por pulsar gasto-guardar con gasto-monto vacío), **cuando** se escribe 3 en gasto-monto, se elige "Pan" en gasto-tipo y se pulsa gasto-guardar, **entonces** gasto-error deja de estar visible (o queda con texto vacío) y aparece 1 gasto-item con gasto-item-tipo "Pan"
- **F1-C12** (ui) — **Dado** existen las categorías de gasto "Comida" y "Ocio" y se registraron por API {"monto": 5, "tipo": "Comida"} y luego {"monto": 20, "tipo": "Ocio"}, **cuando** se abre (o recarga) la página principal, **entonces** hay 2 gasto-item; el primero muestra "20.00" y "Ocio", el segundo "5.00" y "Comida"; gastos-vacio no está visible
- **F1-C13** (api) — **Dado** no hay gastos; solo existen la categoría de gasto "Comida" y la categoría de ingreso "Sueldo", **cuando** se hace POST /api/gastos con monto 5 y tipo "Ocio", con tipo "Sueldo" y con tipo "comida" (en minúsculas), **entonces** cada petición responde 422 (el tipo debe coincidir exactamente con el nombre de una categoría de clase gasto) y GET /api/gastos devuelve []
- **F1-C14** (ui) — **Dado** existen, creadas por API en este orden, la categoría de gasto "Comida", la de ingreso "Sueldo" y la de gasto "Ocio", **cuando** se abre (o recarga) la página principal, **entonces** el select gasto-tipo tiene exactamente 3 opciones en este orden: "Elige una categoría" (value "", seleccionada), "Comida" (value "Comida") y "Ocio" (value "Ocio"); no hay opción "Sueldo"; gasto-sin-categorias no está visible
- **F1-C15** (ui) — **Dado** no existe ninguna categoría de gasto, **cuando** se abre la página principal, **entonces** gasto-sin-categorias es visible con el texto "Primero crea una categoría de gastos en Categorías" y gasto-tipo tiene solo la opción "Elige una categoría"

## F2 · Interfaz con Bootstrap 5

Como persona que usa la app quiero una interfaz con el estilo de Bootstrap 5 en todas las pantallas para que se vea ordenada, moderna y consistente _(líneas 7)_

- **F2-C1** (ui) — **Dado** la página principal (/) está abierta, **cuando** se inspeccionan gasto-guardar, gasto-monto, navegacion y nav-gastos, **entonces** gasto-guardar tiene las clases "btn" y "btn-primary" y su estilo calculado background-color es "rgb(13, 110, 253)"; gasto-monto tiene la clase "form-control"; navegacion tiene las clases "navbar" y "navbar-expand" y no tiene la clase "navbar-default"; nav-gastos tiene la clase "nav-link"
- **F2-C2** (ui) — **Dado** se abre /ingresos.html y luego /categorias.html, **cuando** se inspeccionan ingreso-guardar y categoria-guardar, **entonces** ambos botones tienen las clases "btn" y "btn-primary" con background-color calculado "rgb(13, 110, 253)"; ingreso-monto y categoria-nombre tienen la clase "form-control"; en /ingresos.html, /categorias.html y /reportes.html existe 1 elemento navegacion con las clases "navbar" y "navbar-expand"
- **F2-C3** (ui) — **Dado** se abre cada una de las 4 páginas: /, /ingresos.html, /categorias.html y /reportes.html, **cuando** se inspeccionan los elementos link y script del documento, **entonces** en cada página hay exactamente 1 elemento link cuyo atributo href contiene "vendor/bootstrap5/css/bootstrap.min.css", 0 elementos link cuyo href contiene "vendor/bootstrap/css/" (Bootstrap 3) y 0 elementos script cuyo src contiene "jquery" o "vendor/bootstrap/js/"

## F3 · Pantallas y navegación

Como persona que usa la app quiero pantallas separadas para gastos, ingresos, categorías y reportes para encontrar cada cosa rápido _(líneas 3)_

- **F3-C1** (ui) — **Dado** la página principal (/) está abierta, **cuando** se carga la página, **entonces** pantalla-titulo muestra "Gastos"; dentro de navegacion están visibles nav-gastos, nav-ingresos, nav-categorias y nav-reportes con los textos "Gastos", "Ingresos", "Categorías" y "Reportes"
- **F3-C2** (ui) — **Dado** la página principal está abierta, **cuando** se pulsa nav-ingresos, **entonces** la URL termina en "/ingresos.html", pantalla-titulo muestra "Ingresos", ingreso-monto es visible y hay 0 elementos gasto-monto en la página
- **F3-C3** (ui) — **Dado** la página principal está abierta, **cuando** se pulsa nav-categorias, luego nav-reportes y luego nav-gastos, **entonces** tras nav-categorias la URL termina en "/categorias.html" y pantalla-titulo muestra "Categorías"; tras nav-reportes la URL termina en "/reportes.html" y pantalla-titulo muestra "Reportes"; tras nav-gastos la URL es la raíz "/" y pantalla-titulo muestra "Gastos"

## F4 · Crear categorías de gastos e ingresos

Como persona que controla su dinero quiero crear mis propias categorías de gastos y de ingresos para clasificar mis movimientos a mi manera _(líneas 5)_

- **F4-C1** (api) — **Dado** no hay categorías, **cuando** se hace POST /api/categorias con {"nombre": "Comida", "clase": "gasto"}, **entonces** responde 201 con {"id": 1, "nombre": "Comida", "clase": "gasto"} y GET /api/categorias responde 200 con [{"id": 1, "nombre": "Comida", "clase": "gasto"}]
- **F4-C2** (api) — **Dado** no hay categorías, **cuando** se hace POST /api/categorias con {"nombre": "  Sueldo  ", "clase": "ingreso"}, **entonces** responde 201 y la respuesta tiene nombre "Sueldo" y clase "ingreso"
- **F4-C3** (api) — **Dado** no hay categorías, **cuando** se hace POST /api/categorias con clase "gasto" y nombre "", con nombre "   ", sin nombre, con un nombre de 51 caracteres; y con nombre "Comida" y clase "otra", y con nombre "Comida" sin clase, **entonces** cada petición responde 422 y GET /api/categorias devuelve []; en cambio un nombre de exactamente 50 caracteres con clase "gasto" responde 201
- **F4-C4** (api) — **Dado** existe la categoría {"nombre": "Comida", "clase": "gasto"}, **cuando** se hace POST /api/categorias con {"nombre": "Comida", "clase": "gasto"}, luego con {"nombre": "  Comida ", "clase": "gasto"} y luego con {"nombre": "Comida", "clase": "ingreso"}, **entonces** las dos primeras responden 409; la tercera responde 201; GET /api/categorias devuelve exactamente 2 elementos
- **F4-C5** (api) — **Dado** se crearon en este orden: gasto "Comida", ingreso "Sueldo", gasto "Ocio", **cuando** se hace GET /api/categorias?clase=gasto, GET /api/categorias?clase=ingreso, GET /api/categorias y GET /api/categorias?clase=otra, **entonces** ?clase=gasto responde 200 con los nombres ["Comida", "Ocio"] en ese orden; ?clase=ingreso responde 200 con ["Sueldo"]; sin parámetro responde 200 con los 3 en orden de id ascendente (Comida, Sueldo, Ocio); ?clase=otra responde 422
- **F4-C6** (api) — **Dado** se creó la categoría {"nombre": "Billetera", "clase": "ingreso"}, **cuando** se reinicia el servidor y se hace GET /api/categorias, **entonces** responde 200 con una lista que contiene un elemento con nombre "Billetera" y clase "ingreso"
- **F4-C7** (ui) — **Dado** no hay categorías, **cuando** se abre /categorias.html, **entonces** categorias-gasto-vacio es visible con el texto "Aún no hay categorías de gastos", categorias-ingreso-vacio es visible con el texto "Aún no hay categorías de ingresos", y hay 0 categoria-gasto-item y 0 categoria-ingreso-item; categoria-clase tiene seleccionado el valor "gasto"
- **F4-C8** (ui) — **Dado** /categorias.html está abierta y no hay categorías, **cuando** se escribe "Comida" en categoria-nombre, se elige "gasto" en categoria-clase y se pulsa categoria-guardar; después se escribe "Sueldo", se elige "ingreso" y se pulsa categoria-guardar, **entonces** hay exactamente 1 categoria-gasto-item con el texto "Comida" y 1 categoria-ingreso-item con el texto "Sueldo"; categoria-nombre queda vacío; categorias-gasto-vacio y categorias-ingreso-vacio no están visibles; tras recargar la página siguen ambos elementos
- **F4-C9** (ui) — **Dado** /categorias.html está abierta y no hay categorías, **cuando** se deja categoria-nombre vacío (o con solo espacios) y se pulsa categoria-guardar, **entonces** categoria-error es visible con el texto "El nombre de la categoría es obligatorio", hay 0 categoria-gasto-item y GET /api/categorias devuelve []
- **F4-C10** (ui) — **Dado** existe la categoría de gasto "Comida" (creada por API) y se abre /categorias.html, **cuando** se escribe "Comida" en categoria-nombre, se deja "gasto" en categoria-clase y se pulsa categoria-guardar, **entonces** categoria-error es visible con el texto "Ya existe una categoría con ese nombre" y sigue habiendo exactamente 1 categoria-gasto-item
- **F4-C11** (ui) — **Dado** /categorias.html está abierta y se mostró un error en categoria-error (por guardar con nombre vacío), **cuando** se escribe "Ocio", se deja "gasto" y se pulsa categoria-guardar, **entonces** categoria-error deja de estar visible (o queda con texto vacío) y aparece 1 categoria-gasto-item con el texto "Ocio"

## F5 · Registrar y ver ingresos

Como persona que controla su dinero quiero anotar mis ingresos indicando su tipo o la billetera a la que pertenecen para saber cuánto dinero entra y por dónde _(líneas 3, 4, 5)_

- **F5-C1** (api) — **Dado** no hay ingresos y existe la categoría de ingreso "Sueldo", **cuando** se hace POST /api/ingresos con {"monto": 1500, "tipo": "Sueldo"}, **entonces** responde 201 con {"id": 1, "monto": 1500, "tipo": "Sueldo"} y GET /api/ingresos responde 200 con una lista de exactamente 1 elemento igual a ese objeto
- **F5-C2** (api) — **Dado** no hay ingresos y existe la categoría de ingreso "Efectivo", **cuando** se hace POST /api/ingresos con {"monto": 30.5, "tipo": "  Efectivo  "}, **entonces** responde 201 y el campo tipo de la respuesta es "Efectivo"
- **F5-C3** (api) — **Dado** no hay ingresos y existe la categoría de ingreso "Sueldo", **cuando** se hace POST /api/ingresos con monto 0, con monto -5, con monto "abc" y sin el campo monto (cada uno con tipo "Sueldo"), **entonces** cada petición responde 422 y GET /api/ingresos devuelve []
- **F5-C4** (api) — **Dado** no hay ingresos; existen la categoría de ingreso "Sueldo" y la categoría de gasto "Comida", **cuando** se hace POST /api/ingresos con monto 100 y tipo "", con tipo "   ", sin el campo tipo, con un tipo de 51 caracteres, con tipo "Inexistente" y con tipo "Comida", **entonces** cada petición responde 422 y GET /api/ingresos devuelve []
- **F5-C5** (api) — **Dado** existen las categorías de ingreso "Sueldo" y "Efectivo" y se registraron en este orden {"monto": 1000, "tipo": "Sueldo"} y {"monto": 50, "tipo": "Efectivo"}, **cuando** se hace GET /api/ingresos, **entonces** responde 200 con 2 elementos; el primero tiene tipo "Efectivo" y monto 50, el segundo tipo "Sueldo" y monto 1000 (más reciente primero)
- **F5-C6** (api) — **Dado** existen la categoría de gasto "Comida" y la de ingreso "Sueldo"; se registró el gasto {"monto": 5, "tipo": "Comida"} y el ingreso {"monto": 900, "tipo": "Sueldo"}, **cuando** se hace GET /api/gastos y GET /api/ingresos, **entonces** GET /api/gastos devuelve solo 1 elemento (tipo "Comida") y GET /api/ingresos devuelve solo 1 elemento (tipo "Sueldo")
- **F5-C7** (api) — **Dado** existe la categoría de ingreso "Sueldo" y se registró {"monto": 1234.56, "tipo": "Sueldo"}, **cuando** se reinicia el servidor y se hace GET /api/ingresos, **entonces** responde 200 con una lista que contiene un elemento con monto 1234.56 y tipo "Sueldo"
- **F5-C8** (ui) — **Dado** no hay ingresos ni categorías, **cuando** se abre /ingresos.html, **entonces** ingresos-vacio es visible con el texto "Aún no hay ingresos registrados", hay 0 ingreso-item, e ingreso-sin-categorias es visible con el texto "Primero crea una categoría de ingresos en Categorías"
- **F5-C9** (ui) — **Dado** existen, creadas por API en este orden, la categoría de ingreso "Sueldo", la de gasto "Comida" y la de ingreso "Efectivo", **cuando** se abre /ingresos.html, **entonces** el select ingreso-tipo tiene exactamente 3 opciones en este orden: "Elige una categoría" (value "", seleccionada), "Sueldo" y "Efectivo"; no hay opción "Comida"; ingreso-sin-categorias no está visible
- **F5-C10** (ui) — **Dado** no hay ingresos, existe la categoría de ingreso "Sueldo" (creada por API) y se abre /ingresos.html, **cuando** se escribe 1500 en ingreso-monto, se elige "Sueldo" en ingreso-tipo y se pulsa ingreso-guardar, **entonces** aparece exactamente 1 ingreso-item cuyo ingreso-item-monto muestra "1500.00" y cuyo ingreso-item-tipo muestra "Sueldo"; ingreso-monto queda vacío e ingreso-tipo vuelve al valor ""; ingresos-vacio deja de estar visible; tras recargar sigue habiendo 1 ingreso-item
- **F5-C11** (ui) — **Dado** no hay ingresos, existe la categoría de ingreso "Sueldo" (creada por API) y se abre /ingresos.html, **cuando** (a) se deja ingreso-monto vacío, se elige "Sueldo" y se pulsa ingreso-guardar; (b) se escribe 0 en ingreso-monto y se pulsa ingreso-guardar; (c) se escribe 100 en ingreso-monto, se elige la opción "Elige una categoría" y se pulsa ingreso-guardar, **entonces** en (a) y (b) ingreso-error es visible con el texto "El monto debe ser mayor que 0"; en (c) muestra "El tipo de ingreso es obligatorio"; en todos los casos hay 0 ingreso-item y GET /api/ingresos devuelve []
- **F5-C12** (ui) — **Dado** existe la categoría de ingreso "Sueldo", /ingresos.html está abierta y se mostró un error en ingreso-error (por guardar con monto vacío), **cuando** se escribe 200, se elige "Sueldo" y se pulsa ingreso-guardar, **entonces** ingreso-error deja de estar visible (o queda con texto vacío) y aparece 1 ingreso-item con ingreso-item-tipo "Sueldo"
- **F5-C13** (ui) — **Dado** existen las categorías de ingreso "Sueldo" y "Efectivo" y se registraron por API {"monto": 1000, "tipo": "Sueldo"} y luego {"monto": 50, "tipo": "Efectivo"}, **cuando** se abre /ingresos.html, **entonces** hay 2 ingreso-item; el primero muestra "50.00" y "Efectivo", el segundo "1000.00" y "Sueldo"; ingresos-vacio no está visible

## F6 · Reportes con gráficos

Como persona que controla su dinero quiero ver gráficos de mis gastos e ingresos por categoría para entender en qué gasto y de dónde viene mi dinero _(líneas 6)_

- **F6-C1** (api) — **Dado** no hay gastos ni ingresos, **cuando** se hace GET /api/reportes, **entonces** responde 200 con {"gastos": {"total": 0, "por_tipo": []}, "ingresos": {"total": 0, "por_tipo": []}}
- **F6-C2** (api) — **Dado** existen las categorías de gasto "Comida" y "Ocio" y de ingreso "Sueldo" y "Efectivo"; se registraron los gastos 5 "Comida", 20 "Ocio" y 2.5 "Comida", y los ingresos 1000 "Sueldo" y 250 "Efectivo", **cuando** se hace GET /api/reportes, **entonces** responde 200 con {"gastos": {"total": 27.5, "por_tipo": [{"tipo": "Ocio", "total": 20}, {"tipo": "Comida", "total": 7.5}]}, "ingresos": {"total": 1250, "por_tipo": [{"tipo": "Sueldo", "total": 1000}, {"tipo": "Efectivo", "total": 250}]}}
- **F6-C3** (api) — **Dado** existen las categorías de gasto "Ocio" y "Comida"; se registraron los gastos 10 "Ocio", 0.1 "Comida", 9.9 "Comida" y 0.2 "Ocio" restados no: solo esos tres primeros (10 Ocio, 0.1 Comida, 9.9 Comida), **cuando** se hace GET /api/reportes, **entonces** gastos.total es 20 y gastos.por_tipo es [{"tipo": "Comida", "total": 10}, {"tipo": "Ocio", "total": 10}] (a igual total, orden por tipo ascendente; los totales se redondean a 2 decimales)
- **F6-C4** (ui) — **Dado** no hay gastos ni ingresos, **cuando** se abre /reportes.html, **entonces** reporte-gastos-total muestra "0.00" y reporte-ingresos-total muestra "0.00"; reporte-gastos-vacio es visible con el texto "No hay gastos para mostrar" y reporte-ingresos-vacio con "No hay ingresos para mostrar"; hay 0 reporte-gasto-fila y 0 reporte-ingreso-fila
- **F6-C5** (ui) — **Dado** los mismos datos que F6-C2 creados por API, **cuando** se abre /reportes.html, **entonces** reporte-gastos-total muestra "27.50"; hay 2 reporte-gasto-fila: la primera con reporte-gasto-categoria "Ocio", reporte-gasto-monto "20.00", reporte-gasto-porcentaje "73%" y reporte-gasto-barra con style.width "73%"; la segunda con "Comida", "7.50", "27%" y ancho "27%"; reporte-ingresos-total muestra "1250.00"; hay 2 reporte-ingreso-fila: la primera "Sueldo", "1000.00", "80%", ancho "80%"; la segunda "Efectivo", "250.00", "20%", ancho "20%"; cada reporte-gasto-barra y reporte-ingreso-barra tiene la clase "progress-bar"; reporte-gastos-vacio y reporte-ingresos-vacio no están visibles
- **F6-C6** (ui) — **Dado** existe la categoría de gasto "Comida", /reportes.html está abierta y no hay gastos, **cuando** se registra por API el gasto {"monto": 8, "tipo": "Comida"} y se recarga /reportes.html, **entonces** hay 1 reporte-gasto-fila con "Comida", "8.00", "100%" y reporte-gasto-barra con style.width "100%"; reporte-gastos-total muestra "8.00"; sigue habiendo 0 reporte-ingreso-fila

## Datos

### Gasto

| Campo | Tipo | Reglas |
|---|---|---|
| id | integer | Clave primaria autoincremental, asignada por el servidor |
| monto | real | Obligatorio, numérico y mayor que 0. Se devuelve tal como se guardó (número JSON) |
| tipo | text | Obligatorio. Se recortan espacios al inicio y final; tras recortar debe tener entre 1 y 50 caracteres y coincidir exactamente (distingue mayúsculas, sin normalizar acentos) con el nombre de una Categoria existente de clase "gasto". Se guarda el texto del nombre (no un id). Los gastos ya guardados antes de este cambio conservan su tipo aunque no exista una categoría con ese nombre; no se modifican ni se validan de nuevo. La tabla gastos no cambia |

### Categoria

| Campo | Tipo | Reglas |
|---|---|---|
| id | integer | Clave primaria autoincremental, asignada por el servidor |
| nombre | text | Obligatorio. Se recortan espacios al inicio y final; tras recortar debe tener entre 1 y 50 caracteres. Único dentro de la misma clase (comparación exacta tras recortar, distingue mayúsculas); el mismo nombre puede existir una vez como gasto y otra como ingreso |
| clase | text | Obligatorio. Solo "gasto" o "ingreso" (exactamente, en minúsculas) |

### Ingreso

| Campo | Tipo | Reglas |
|---|---|---|
| id | integer | Clave primaria autoincremental, asignada por el servidor (secuencia propia, independiente de la de gastos) |
| monto | real | Obligatorio, numérico y mayor que 0. Se devuelve tal como se guardó (número JSON) |
| tipo | text | Obligatorio. Tipo de ingreso o billetera. Se recortan espacios al inicio y final; tras recortar debe tener entre 1 y 50 caracteres y coincidir exactamente con el nombre de una Categoria existente de clase "ingreso". Se guarda el texto del nombre |

## API

### POST /api/gastos

Registrar un gasto

- Entrada: Cuerpo JSON: {"monto": 12.5, "tipo": "Comida"} (tipo = nombre de una categoría de clase gasto)
- Respuesta: 201 {"id": 1, "monto": 12.5, "tipo": "Comida"}
- Errores: 422 si falta monto, no es numérico o es <= 0; 422 si falta tipo, está vacío o solo con espacios, supera 50 caracteres tras recortar, o no coincide exactamente con el nombre de una categoría de clase "gasto"

### GET /api/gastos

Listar todos los gastos, del más reciente (id mayor) al más antiguo

- Entrada: Sin parámetros
- Respuesta: 200 [{"id": 2, "monto": 20, "tipo": "Ocio"}, {"id": 1, "monto": 12.5, "tipo": "Comida"}]  (lista vacía [] si no hay gastos)
- Errores: Ninguno

### POST /api/categorias

Crear una categoría de gasto o de ingreso

- Entrada: Cuerpo JSON: {"nombre": "Comida", "clase": "gasto"}  (clase: "gasto" o "ingreso")
- Respuesta: 201 {"id": 1, "nombre": "Comida", "clase": "gasto"}
- Errores: 422 si falta nombre, está vacío o solo con espacios, o supera 50 caracteres tras recortar; 422 si falta clase o no es "gasto" ni "ingreso"; 409 {"detail": "Ya existe una categoría con ese nombre"} si ya existe una categoría de la misma clase con el mismo nombre (tras recortar)

### GET /api/categorias

Listar categorías en orden de creación (id ascendente), opcionalmente filtradas por clase

- Entrada: Parámetro de consulta opcional clase=gasto o clase=ingreso. Ej.: GET /api/categorias?clase=gasto
- Respuesta: 200 [{"id": 1, "nombre": "Comida", "clase": "gasto"}, {"id": 3, "nombre": "Ocio", "clase": "gasto"}]  (lista vacía [] si no hay)
- Errores: 422 si clase viene con un valor distinto de "gasto" o "ingreso"

### POST /api/ingresos

Registrar un ingreso indicando su tipo o billetera

- Entrada: Cuerpo JSON: {"monto": 1500, "tipo": "Sueldo"} (tipo = nombre de una categoría de clase ingreso)
- Respuesta: 201 {"id": 1, "monto": 1500, "tipo": "Sueldo"}
- Errores: 422 si falta monto, no es numérico o es <= 0; 422 si falta tipo, está vacío o solo con espacios, supera 50 caracteres tras recortar, o no coincide exactamente con el nombre de una categoría de clase "ingreso"

### GET /api/ingresos

Listar todos los ingresos, del más reciente (id mayor) al más antiguo

- Entrada: Sin parámetros
- Respuesta: 200 [{"id": 2, "monto": 50, "tipo": "Efectivo"}, {"id": 1, "monto": 1000, "tipo": "Sueldo"}]  (lista vacía [] si no hay ingresos)
- Errores: Ninguno

### GET /api/reportes

Totales de gastos e ingresos y suma por tipo (categoría) para los gráficos

- Entrada: Sin parámetros
- Respuesta: 200 {"gastos": {"total": 27.5, "por_tipo": [{"tipo": "Ocio", "total": 20}, {"tipo": "Comida", "total": 7.5}]}, "ingresos": {"total": 1250, "por_tipo": [{"tipo": "Sueldo", "total": 1000}, {"tipo": "Efectivo", "total": 250}]}}. Agrupa por el texto exacto de tipo (incluye gastos antiguos cuyo tipo no sea una categoría). Todos los totales se redondean a 2 decimales. por_tipo se ordena por total descendente y, a igual total, por tipo ascendente (orden binario, como ORDER BY tipo en SQLite). Sin datos: total 0 y por_tipo []
- Errores: Ninguno

## Interfaz

| data-testid | Elemento | Comportamiento |
|---|---|---|
| `navegacion` | nav, único en cada una de las 4 páginas (/, /ingresos.html, /categorias.html, /reportes.html) | Barra de navegación de Bootstrap 5 con clases "navbar navbar-expand bg-body-tertiary" (sin "navbar-default"). Contiene una ul con clase "navbar-nav" con nav-gastos, nav-ingresos, nav-categorias y nav-reportes, siempre visibles (sin menú colapsable ni botón de hamburguesa) |
| `nav-gastos` | a, único en cada página, dentro de navegacion | Clase "nav-link". Texto "Gastos"; href="/" |
| `nav-ingresos` | a, único en cada página, dentro de navegacion | Clase "nav-link". Texto "Ingresos"; href="/ingresos.html" |
| `nav-categorias` | a, único en cada página, dentro de navegacion | Clase "nav-link". Texto "Categorías"; href="/categorias.html" |
| `nav-reportes` | a, único en cada página, dentro de navegacion | Clase "nav-link". Texto "Reportes"; href="/reportes.html" |
| `pantalla-titulo` | h1, único en cada página | Título de la pantalla: "Gastos" en /, "Ingresos" en /ingresos.html, "Categorías" en /categorias.html, "Reportes" en /reportes.html |
| `gasto-monto` | input type=number (step=0.01), único, en / | Campo para el monto del gasto, con clase "form-control". Se vacía tras guardar con éxito |
| `gasto-tipo` | select, único, en / | Clase "form-select" o "form-control" de Bootstrap 5. Al cargar la página pide GET /api/categorias?clase=gasto. Primera opción "Elige una categoría" con value "" (seleccionada por defecto), seguida de una option por cada categoría de gasto en orden de id ascendente, con value y texto iguales al nombre. Vuelve a value "" tras guardar con éxito |
| `gasto-sin-categorias` | p, único, en / | Visible con el texto "Primero crea una categoría de gastos en Categorías" solo cuando no existe ninguna categoría de gasto; oculto en caso contrario |
| `gasto-guardar` | button, único, en / | Clases "btn btn-primary" de Bootstrap 5 (fondo calculado rgb(13, 110, 253)). Valida en el cliente: si el monto está vacío, no es número o es <= 0 muestra en gasto-error "El monto debe ser mayor que 0"; si no, si gasto-tipo tiene value "" muestra "El tipo de gasto es obligatorio"; si no, hace POST /api/gastos con {monto, tipo} y al recibir 201 limpia el error, vacía gasto-monto, devuelve gasto-tipo a "" y recarga la lista. Si el servidor responde 422 muestra "Datos inválidos" en gasto-error |
| `gasto-error` | p, único | Mensaje de error de validación. Oculto o con texto vacío cuando no hay error |
| `gastos-lista` | ul, único | Contiene un gasto-item por cada gasto, del más reciente al más antiguo |
| `gasto-item` | li, se repite por cada gasto | Fila de un gasto; contiene gasto-item-monto y gasto-item-tipo |
| `gasto-item-monto` | span, uno por cada gasto-item | Muestra el monto con exactamente 2 decimales y punto decimal, sin símbolo de moneda (ej. "12.50") |
| `gasto-item-tipo` | span, uno por cada gasto-item | Muestra el tipo de gasto tal como fue guardado (usando textContent) |
| `gastos-vacio` | p, único | Visible con el texto "Aún no hay gastos registrados" solo cuando no hay gastos; oculto cuando hay al menos uno |
| `ingreso-monto` | input type=number (step=0.01), único, en /ingresos.html | Campo para el monto del ingreso, con clase "form-control". Se vacía tras guardar con éxito |
| `ingreso-tipo` | select, único, en /ingresos.html | Etiqueta visible "Tipo o billetera". Clase "form-select" o "form-control" de Bootstrap 5. Al cargar pide GET /api/categorias?clase=ingreso. Primera opción "Elige una categoría" con value "" (seleccionada por defecto), seguida de una option por cada categoría de ingreso en orden de id ascendente, con value y texto iguales al nombre. Vuelve a "" tras guardar con éxito |
| `ingreso-sin-categorias` | p, único, en /ingresos.html | Visible con el texto "Primero crea una categoría de ingresos en Categorías" solo cuando no existe ninguna categoría de ingreso; oculto en caso contrario |
| `ingreso-guardar` | button, único, en /ingresos.html | Clases "btn btn-primary" de Bootstrap 5 (fondo calculado rgb(13, 110, 253)). Valida en el cliente: si el monto está vacío, no es número o es <= 0 muestra en ingreso-error "El monto debe ser mayor que 0"; si no, si ingreso-tipo tiene value "" muestra "El tipo de ingreso es obligatorio"; si no, hace POST /api/ingresos y al recibir 201 limpia el error, vacía ingreso-monto, devuelve ingreso-tipo a "" y recarga la lista. Si el servidor responde 422 muestra "Datos inválidos" |
| `ingreso-error` | p, único, en /ingresos.html | Mensaje de error de validación. Oculto o con texto vacío cuando no hay error |
| `ingresos-lista` | ul, único, en /ingresos.html | Contiene un ingreso-item por cada ingreso, del más reciente al más antiguo |
| `ingreso-item` | li, se repite por cada ingreso | Fila de un ingreso; contiene ingreso-item-monto e ingreso-item-tipo |
| `ingreso-item-monto` | span, uno por cada ingreso-item | Muestra el monto con exactamente 2 decimales y punto decimal, sin símbolo de moneda (ej. "1500.00") |
| `ingreso-item-tipo` | span, uno por cada ingreso-item | Muestra el tipo o billetera tal como fue guardado (usando textContent) |
| `ingresos-vacio` | p, único, en /ingresos.html | Visible con el texto "Aún no hay ingresos registrados" solo cuando no hay ingresos; oculto cuando hay al menos uno |
| `categoria-nombre` | input type=text, único, en /categorias.html | Nombre de la nueva categoría, con clase "form-control". Se vacía tras guardar con éxito |
| `categoria-clase` | select, único, en /categorias.html | Clase "form-select" o "form-control" de Bootstrap 5. Dos opciones: value "gasto" texto "Gasto" (seleccionada por defecto) y value "ingreso" texto "Ingreso". Conserva su valor tras guardar |
| `categoria-guardar` | button, único, en /categorias.html | Clases "btn btn-primary" de Bootstrap 5 (fondo calculado rgb(13, 110, 253)). Si categoria-nombre está vacío tras recortar muestra en categoria-error "El nombre de la categoría es obligatorio"; si no, hace POST /api/categorias con {nombre, clase}; con 201 limpia el error, vacía categoria-nombre y recarga ambas listas; con 409 muestra "Ya existe una categoría con ese nombre"; con 422 muestra "Datos inválidos" |
| `categoria-error` | p, único, en /categorias.html | Mensaje de error. Oculto o con texto vacío cuando no hay error |
| `categorias-gasto-lista` | ul, único, en /categorias.html | Contiene un categoria-gasto-item por cada categoría de gasto, en orden de id ascendente |
| `categoria-gasto-item` | li, se repite por cada categoría de gasto | Su texto es exactamente el nombre de la categoría (textContent) |
| `categorias-gasto-vacio` | p, único, en /categorias.html | Visible con el texto "Aún no hay categorías de gastos" solo cuando no hay categorías de gasto |
| `categorias-ingreso-lista` | ul, único, en /categorias.html | Contiene un categoria-ingreso-item por cada categoría de ingreso, en orden de id ascendente |
| `categoria-ingreso-item` | li, se repite por cada categoría de ingreso | Su texto es exactamente el nombre de la categoría (textContent) |
| `categorias-ingreso-vacio` | p, único, en /categorias.html | Visible con el texto "Aún no hay categorías de ingresos" solo cuando no hay categorías de ingreso |
| `reporte-gastos-total` | span, único, en /reportes.html | Total de gastos (gastos.total de GET /api/reportes) con exactamente 2 decimales, ej. "27.50"; "0.00" si no hay |
| `reporte-gastos-grafico` | div, único, en /reportes.html | Gráfico de barras horizontales de gastos por tipo; contiene un reporte-gasto-fila por cada elemento de gastos.por_tipo, en el mismo orden |
| `reporte-gasto-fila` | div, se repite por cada tipo de gasto en el reporte | Contiene reporte-gasto-categoria, reporte-gasto-monto, reporte-gasto-porcentaje y un div con clase "progress" que envuelve a reporte-gasto-barra |
| `reporte-gasto-categoria` | span, uno por reporte-gasto-fila | Nombre del tipo (textContent) |
| `reporte-gasto-monto` | span, uno por reporte-gasto-fila | Total del tipo con 2 decimales, ej. "20.00" |
| `reporte-gasto-porcentaje` | span, uno por reporte-gasto-fila | Porcentaje entero del total de gastos: Math.round(total_tipo * 100 / gastos.total) seguido de "%", ej. "73%" |
| `reporte-gasto-barra` | div, uno por reporte-gasto-fila | Barra de Bootstrap 5 con clase "progress-bar"; su estilo en línea width es el mismo porcentaje (element.style.width, ej. "73%") |
| `reporte-gastos-vacio` | p, único, en /reportes.html | Visible con el texto "No hay gastos para mostrar" solo cuando no hay gastos |
| `reporte-ingresos-total` | span, único, en /reportes.html | Total de ingresos con exactamente 2 decimales, ej. "1250.00"; "0.00" si no hay |
| `reporte-ingresos-grafico` | div, único, en /reportes.html | Gráfico de barras horizontales de ingresos por tipo; contiene un reporte-ingreso-fila por cada elemento de ingresos.por_tipo, en el mismo orden |
| `reporte-ingreso-fila` | div, se repite por cada tipo de ingreso en el reporte | Contiene reporte-ingreso-categoria, reporte-ingreso-monto, reporte-ingreso-porcentaje y un div con clase "progress" que envuelve a reporte-ingreso-barra |
| `reporte-ingreso-categoria` | span, uno por reporte-ingreso-fila | Nombre del tipo o billetera (textContent) |
| `reporte-ingreso-monto` | span, uno por reporte-ingreso-fila | Total del tipo con 2 decimales, ej. "1000.00" |
| `reporte-ingreso-porcentaje` | span, uno por reporte-ingreso-fila | Porcentaje entero del total de ingresos: Math.round(total_tipo * 100 / ingresos.total) seguido de "%", ej. "80%" |
| `reporte-ingreso-barra` | div, uno por reporte-ingreso-fila | Barra de Bootstrap 5 con clase "progress-bar"; su estilo en línea width es el mismo porcentaje (ej. "80%") |
| `reporte-ingresos-vacio` | p, único, en /reportes.html | Visible con el texto "No hay ingresos para mostrar" solo cuando no hay ingresos |

## Supuestos

- El tipo de gasto ya no es texto libre: debe ser el nombre de una categoría de gasto creada por la persona. Se sigue guardando como texto en el campo tipo, así el JSON de gastos no cambia
- Los gastos guardados antes de este cambio conservan su tipo aunque no haya una categoría con ese nombre; se siguen listando y aparecen en los reportes agrupados por ese texto. No se crean categorías automáticamente a partir de ellos
- Un ingreso tiene un único campo tipo que sirve para el tipo de ingreso o la billetera: la persona crea categorías de ingreso con el nombre que quiera (ej. "Sueldo" o "Efectivo")
- No se guarda fecha: el pedido dice 'solo cuánto gasté y el tipo'. El orden de la lista se basa en el id (más reciente primero)
- El monto no tiene límite superior ni se redondea al guardar; en la interfaz se muestra con 2 decimales
- No hay moneda; el monto se muestra como número sin símbolo
- Las pantallas son páginas HTML separadas: / (Gastos), /ingresos.html, /categorias.html y /reportes.html, enlazadas por una barra de navegación de Bootstrap
- Los nombres de categoría se comparan de forma exacta tras recortar espacios ("Comida" y "comida" son distintas); para duplicados se responde 409
- Los gráficos son barras horizontales con el componente progress de Bootstrap 5; el ancho de cada barra es el porcentaje entero del total de su clase
- Cambios de base de datos en app/migraciones/001.sql: se agregan las tablas categorias e ingresos; la tabla gastos no cambia
- El cambio a Bootstrap 5 es solo visual: las 4 páginas enlazan vendor/bootstrap5/css/bootstrap.min.css (antes de styles.css) y dejan de enlazar Bootstrap 3 y jQuery; como no se usan componentes con JavaScript (sin menú colapsable), no hace falta cargar bootstrap.bundle.min.js. No cambian la API, los textos, los data-testid ni la base de datos (no hay migración nueva)
- Con Bootstrap 5 la barra usa "navbar navbar-expand bg-body-tertiary" en lugar de "navbar navbar-default" (que no existe en Bootstrap 5) y los enlaces usan "nav-link"; el color primario pasa de rgb(51, 122, 183) a rgb(13, 110, 253)
- styles.css no debe sobrescribir el color de fondo de los botones btn-primary

## Fuera de alcance

- Editar o eliminar gastos, ingresos o categorías
- Fecha, descripción u otros campos de gastos e ingresos
- Filtros, búsquedas o reportes por período; balance (ingresos menos gastos)
- Bibliotecas de gráficos externas: los gráficos son barras de Bootstrap (progress)
- Categorías predefinidas: solo existen las que crea la persona
- Billeteras con saldo propio o transferencias entre billeteras
- Monedas y símbolos de moneda
- Usuarios y login
- Iconos (Bootstrap 5 local no incluye iconos) y tema oscuro
- Línea 2 del pedido: Reemplazada por la línea 7: la interfaz deja de usar Bootstrap 3 y pasa a Bootstrap 5 en todas las pantallas (cubierta por F2)
