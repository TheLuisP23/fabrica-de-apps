/* Pantalla de reportes (/reportes.html): totales y barras por categoría. */

import { dosDecimales, porTestId } from "./comun.js";

const error = document.getElementById("reportes-error");

function crearSpan(testid, clase, texto) {
  const span = document.createElement("span");
  span.dataset.testid = testid;
  span.className = clase;
  span.textContent = texto;
  return span;
}

function crearFila(entrada, total, singular, colorBarra) {
  const porcentaje = total > 0 ? Math.round((entrada.total * 100) / total) : 0;
  const texto = `${porcentaje}%`;

  const fila = document.createElement("div");
  fila.className = "fila-reporte";
  fila.dataset.testid = `reporte-${singular}-fila`;

  const cabecera = document.createElement("div");
  cabecera.className = "fila-cabecera";
  const cifras = document.createElement("span");
  cifras.className = "fila-cifras";
  cifras.append(
    crearSpan(`reporte-${singular}-monto`, "fila-monto", dosDecimales(entrada.total)),
    crearSpan(`reporte-${singular}-porcentaje`, "fila-porcentaje", texto),
  );
  cabecera.append(
    crearSpan(`reporte-${singular}-categoria`, "fila-categoria", entrada.tipo),
    cifras,
  );

  // Bootstrap 5.3: los atributos ARIA van en el contenedor .progress.
  const progreso = document.createElement("div");
  progreso.className = "progress";
  progreso.setAttribute("role", "progressbar");
  progreso.setAttribute("aria-valuemin", "0");
  progreso.setAttribute("aria-valuemax", "100");
  progreso.setAttribute("aria-valuenow", String(porcentaje));
  progreso.setAttribute("aria-label", `${entrada.tipo}: ${texto}`);
  const barra = document.createElement("div");
  barra.className = `progress-bar ${colorBarra}`;
  barra.dataset.testid = `reporte-${singular}-barra`;
  barra.style.width = texto;
  progreso.append(barra);

  fila.append(cabecera, progreso);
  return fila;
}

function pintarSeccion(datos, singular, plural, colorBarra) {
  porTestId(`reporte-${plural}-total`).textContent = dosDecimales(datos.total);
  porTestId(`reporte-${plural}-grafico`).replaceChildren(
    ...datos.por_tipo.map((e) => crearFila(e, datos.total, singular, colorBarra)),
  );
  porTestId(`reporte-${plural}-vacio`).hidden = datos.por_tipo.length > 0;
}

async function cargar() {
  try {
    const r = await fetch("/api/reportes");
    if (!r.ok) throw new Error(String(r.status));
    const datos = await r.json();
    pintarSeccion(datos.gastos, "gasto", "gastos", "bg-danger");
    pintarSeccion(datos.ingresos, "ingreso", "ingresos", "bg-success");
    error.hidden = true;
  } catch {
    error.textContent = "No se pudieron cargar los reportes";
    error.hidden = false;
  }
}

cargar();
