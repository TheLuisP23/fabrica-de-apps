/* Lógica de la interfaz. Llama a la API con fetch("/api/..."). */

const form = document.getElementById("form-gasto");
const campoMonto = document.querySelector('[data-testid="gasto-monto"]');
const campoTipo = document.querySelector('[data-testid="gasto-tipo"]');
const boton = document.querySelector('[data-testid="gasto-guardar"]');
const error = document.querySelector('[data-testid="gasto-error"]');
const lista = document.querySelector('[data-testid="gastos-lista"]');
const vacio = document.querySelector('[data-testid="gastos-vacio"]');

function mostrarError(mensaje, campo) {
  error.textContent = mensaje;
  error.hidden = false;
  if (campo) {
    campo.setAttribute("aria-invalid", "true");
    campo.focus();
  }
}

function limpiarError() {
  error.textContent = "";
  error.hidden = true;
  campoMonto.removeAttribute("aria-invalid");
  campoTipo.removeAttribute("aria-invalid");
}

function crearItem(gasto) {
  const li = document.createElement("li");
  li.className = "item";
  li.dataset.testid = "gasto-item";

  const tipo = document.createElement("span");
  tipo.className = "item-tipo";
  tipo.dataset.testid = "gasto-item-tipo";
  tipo.textContent = gasto.tipo;

  const monto = document.createElement("span");
  monto.className = "item-monto";
  monto.dataset.testid = "gasto-item-monto";
  monto.textContent = Number(gasto.monto).toFixed(2);

  li.append(tipo, monto);
  return li;
}

function pintar(gastos) {
  lista.replaceChildren(...gastos.map(crearItem));
  vacio.hidden = gastos.length > 0;
}

async function cargar() {
  try {
    const r = await fetch("/api/gastos");
    if (!r.ok) throw new Error(String(r.status));
    pintar(await r.json());
  } catch {
    mostrarError("No se pudieron cargar los gastos");
  }
}

async function guardar(evento) {
  evento.preventDefault();
  limpiarError();

  const textoMonto = campoMonto.value.trim();
  const monto = Number(textoMonto);
  if (textoMonto === "" || !Number.isFinite(monto) || monto <= 0) {
    mostrarError("El monto debe ser mayor que 0", campoMonto);
    return;
  }
  const tipo = campoTipo.value.trim();
  if (tipo === "") {
    mostrarError("El tipo de gasto es obligatorio", campoTipo);
    return;
  }

  boton.disabled = true;
  try {
    const r = await fetch("/api/gastos", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ monto, tipo }),
    });
    if (r.status === 201) {
      limpiarError();
      form.reset();
      await cargar();
      campoMonto.focus();
    } else if (r.status === 422) {
      mostrarError("Datos inválidos");
    } else {
      mostrarError("No se pudo guardar el gasto");
    }
  } catch {
    mostrarError("No se pudo guardar el gasto");
  } finally {
    boton.disabled = false;
  }
}

form.addEventListener("submit", guardar);
cargar();
