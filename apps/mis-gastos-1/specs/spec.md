# Mis Gastos

Aplicación sencilla para registrar gastos. Cada gasto guarda solo el monto y el tipo de gasto. La pantalla tiene un formulario para registrar y la lista de gastos guardados, con el más reciente primero.

## Pedido original

1. Registrar mis gastos de forma básica: solo cuánto gasté y el tipo de gasto

## F1 · Registrar y ver gastos

Como persona que controla su dinero quiero anotar cuánto gasté y en qué tipo de gasto para tener un registro básico de mis gastos _(líneas 1)_

- **F1-C1** (api) — **Dado** la base de datos no tiene gastos, **cuando** se hace POST /api/gastos con {"monto": 12.5, "tipo": "Comida"}, **entonces** responde 201 con {"id": 1, "monto": 12.5, "tipo": "Comida"}, y GET /api/gastos responde 200 con una lista de exactamente 1 elemento igual a ese objeto
- **F1-C2** (api) — **Dado** no hay gastos, **cuando** se hace POST /api/gastos con {"monto": 10, "tipo": "  Transporte  "}, **entonces** responde 201 y el campo tipo de la respuesta es "Transporte" (sin espacios al inicio ni al final)
- **F1-C3** (api) — **Dado** no hay gastos, **cuando** se hace POST /api/gastos con monto 0, con monto -5, con monto "abc" y sin el campo monto (cada uno con tipo "Comida"), **entonces** cada petición responde 422 y GET /api/gastos devuelve una lista vacía []
- **F1-C4** (api) — **Dado** no hay gastos, **cuando** se hace POST /api/gastos con monto 5 y tipo "", con tipo "   ", sin el campo tipo, y con un tipo de 51 caracteres, **entonces** cada petición responde 422 y GET /api/gastos devuelve una lista vacía []
- **F1-C5** (api) — **Dado** se registraron en este orden {"monto": 5, "tipo": "Comida"} y {"monto": 20, "tipo": "Ocio"}, **cuando** se hace GET /api/gastos, **entonces** responde 200 con 2 elementos; el primero tiene tipo "Ocio" y el segundo tipo "Comida" (más reciente primero)
- **F1-C6** (api) — **Dado** se registró {"monto": 7.25, "tipo": "Café"}, **cuando** se reinicia el servidor y se hace GET /api/gastos, **entonces** responde 200 con una lista que contiene un elemento con monto 7.25 y tipo "Café"
- **F1-C7** (ui) — **Dado** la página principal está abierta y no hay gastos, **cuando** se carga la página, **entonces** se ve el elemento gastos-vacio con el texto "Aún no hay gastos registrados" y hay 0 elementos gasto-item
- **F1-C8** (ui) — **Dado** la página principal está abierta y no hay gastos, **cuando** se escribe 12.5 en gasto-monto, "Comida" en gasto-tipo y se pulsa gasto-guardar, **entonces** aparece exactamente 1 gasto-item cuyo gasto-item-monto muestra "12.50" y cuyo gasto-item-tipo muestra "Comida"; los campos gasto-monto y gasto-tipo quedan vacíos; gastos-vacio deja de estar visible
- **F1-C9** (ui) — **Dado** la página principal está abierta y no hay gastos, **cuando** se deja gasto-monto vacío (o con 0), se escribe "Comida" en gasto-tipo y se pulsa gasto-guardar, **entonces** gasto-error es visible con el texto "El monto debe ser mayor que 0" y hay 0 elementos gasto-item
- **F1-C10** (ui) — **Dado** la página principal está abierta y no hay gastos, **cuando** se escribe 10 en gasto-monto, se deja gasto-tipo vacío y se pulsa gasto-guardar, **entonces** gasto-error es visible con el texto "El tipo de gasto es obligatorio" y hay 0 elementos gasto-item
- **F1-C11** (ui) — **Dado** se mostró un error en gasto-error, **cuando** se completan monto 3 y tipo "Pan" y se pulsa gasto-guardar, **entonces** gasto-error deja de estar visible (o queda con texto vacío) y aparece 1 gasto-item con tipo "Pan"
- **F1-C12** (ui) — **Dado** se registraron por API {"monto": 5, "tipo": "Comida"} y luego {"monto": 20, "tipo": "Ocio"}, **cuando** se abre la página principal, **entonces** hay 2 gasto-item; el primero muestra "20.00" y "Ocio", el segundo "5.00" y "Comida"

## Datos

### Gasto

| Campo | Tipo | Reglas |
|---|---|---|
| id | integer | Clave primaria autoincremental, asignada por el servidor |
| monto | real | Obligatorio, numérico y mayor que 0. Se devuelve tal como se guardó (número JSON) |
| tipo | text | Obligatorio. Se recortan espacios al inicio y final; tras recortar debe tener entre 1 y 50 caracteres. Texto libre |

## API

### POST /api/gastos

Registrar un gasto

- Entrada: Cuerpo JSON: {"monto": 12.5, "tipo": "Comida"}
- Respuesta: 201 {"id": 1, "monto": 12.5, "tipo": "Comida"}
- Errores: 422 si falta monto, no es numérico o es <= 0; 422 si falta tipo, está vacío o solo con espacios, o supera 50 caracteres tras recortar

### GET /api/gastos

Listar todos los gastos, del más reciente (id mayor) al más antiguo

- Entrada: Sin parámetros
- Respuesta: 200 [{"id": 2, "monto": 20, "tipo": "Ocio"}, {"id": 1, "monto": 12.5, "tipo": "Comida"}]  (lista vacía [] si no hay gastos)
- Errores: Ninguno

## Interfaz

| data-testid | Elemento | Comportamiento |
|---|---|---|
| `gasto-monto` | input type=number (step=0.01), único | Campo para el monto del gasto. Se vacía tras guardar con éxito |
| `gasto-tipo` | input type=text, único | Campo de texto libre para el tipo de gasto. Se vacía tras guardar con éxito |
| `gasto-guardar` | button, único | Valida en el cliente: si el monto está vacío, no es número o es <= 0 muestra en gasto-error "El monto debe ser mayor que 0"; si no, si el tipo está vacío tras recortar muestra "El tipo de gasto es obligatorio"; si no, hace POST /api/gastos y al recibir 201 limpia el error, vacía los campos y recarga la lista. Si el servidor responde 422 muestra "Datos inválidos" en gasto-error |
| `gasto-error` | p, único | Mensaje de error de validación. Oculto o con texto vacío cuando no hay error |
| `gastos-lista` | ul, único | Contiene un gasto-item por cada gasto, del más reciente al más antiguo |
| `gasto-item` | li, se repite por cada gasto | Fila de un gasto; contiene gasto-item-monto y gasto-item-tipo |
| `gasto-item-monto` | span, uno por cada gasto-item | Muestra el monto con exactamente 2 decimales y punto decimal, sin símbolo de moneda (ej. "12.50") |
| `gasto-item-tipo` | span, uno por cada gasto-item | Muestra el tipo de gasto tal como fue guardado (usando textContent) |
| `gastos-vacio` | p, único | Visible con el texto "Aún no hay gastos registrados" solo cuando no hay gastos; oculto cuando hay al menos uno |

## Supuestos

- El tipo de gasto es texto libre (máx. 50 caracteres) en lugar de una lista fija, por ser lo más simple
- No se guarda fecha: el pedido dice 'solo cuánto gasté y el tipo'. El orden de la lista se basa en el id (más reciente primero)
- El monto no tiene límite superior ni se redondea al guardar; en la interfaz se muestra con 2 decimales
- No hay moneda; el monto se muestra como número sin símbolo
- Una sola página en / con el formulario y la lista

## Fuera de alcance

- Editar o eliminar gastos
- Fecha, descripción u otros campos del gasto
- Totales, resúmenes, filtros o gráficos
- Lista predefinida de tipos o categorías
- Monedas y símbolos de moneda
- Usuarios y login
