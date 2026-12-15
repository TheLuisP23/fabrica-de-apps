/* Pantalla de ingresos (/ingresos.html). */

import { iniciarMovimientos } from "./movimientos.js";

iniciarMovimientos({
  prefijo: "ingreso",
  plural: "ingresos",
  mensajeTipo: "El tipo de ingreso es obligatorio",
});
