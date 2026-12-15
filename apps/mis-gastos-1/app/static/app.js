/* Pantalla de gastos (/). */

import { iniciarMovimientos } from "./movimientos.js";

iniciarMovimientos({
  prefijo: "gasto",
  plural: "gastos",
  mensajeTipo: "El tipo de gasto es obligatorio",
});
