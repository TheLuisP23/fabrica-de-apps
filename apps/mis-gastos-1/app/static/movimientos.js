/* Formulario y lista de movimientos (gastos o ingresos). Llama a la API con fetch("/api/..."). */

import { crearAviso, dosDecimales, porTestId } from "./comun.js";

/**
 * prefijo: "gasto" o "ingreso" (también es la clase de categoría).
 * plural: "gastos" o "ingresos" (también es el recurso de la API).
 */
export function iniciarMovimientos({ prefijo, plural, mensajeTipo }) {
  const form = document.getElementById(`form-${prefijo}`);
  const campoMonto = porTestId(`${prefijo}-monto`);
  const campoTipo = porTestId(`${prefijo}-tipo`);
  const opcionVacia = campoTipo.options[0];
  const boton = porTestId(`${prefijo}-guardar`);
  const sinCategorias = porTestId(`${prefijo}-sin-categorias`);
  const lista = porTestId(`${plural}-lista`);
  const vacio = porTestId(`${plural}-vacio`);
  const aviso = crearAviso(porTestId(`${prefijo}-error`), [campoMonto, campoTipo]);

  function crearItem(movimiento) {
    const li = document.createElement("li");
    li.className = "list-group-item item";
    li.dataset.testid = `${prefijo}-item`;

    const tipo = document.createElement("span");
    tipo.className = "item-tipo";
    tipo.dataset.testid = `${prefijo}-item-tipo`;
    tipo.textContent = movimiento.tipo;

    const monto = document.createElement("span");
    monto.className = "item-monto";
    monto.dataset.testid = `${prefijo}-item-monto`;
    monto.textContent = dosDecimales(movimiento.monto);

    li.append(tipo, monto);
    return li;
  }

  function pintar(movimientos) {
    lista.replaceChildren(...movimientos.map(crearItem));
    vacio.hidden = movimientos.length > 0;
  }

  async function cargarLista() {
    try {
      const r = await fetch(`/api/${plural}`);
      if (!r.ok) throw new Error(String(r.status));
      pintar(await r.json());
    } catch {
      aviso.mostrar(`No se pudieron cargar los ${plural}`);
    }
  }

  async function cargarCategorias() {
    try {
      const r = await fetch(`/api/categorias?clase=${prefijo}`);
      if (!r.ok) throw new Error(String(r.status));
      const categorias = await r.json();
      const opciones = categorias.map((c) => {
        const opcion = document.createElement("option");
        opcion.value = c.nombre;
        opcion.textContent = c.nombre;
        return opcion;
      });
      campoTipo.replaceChildren(opcionVacia, ...opciones);
      campoTipo.value = "";
      sinCategorias.hidden = categorias.length > 0;
    } catch {
      aviso.mostrar("No se pudieron cargar las categorías");
    }
  }

  async function guardar(evento) {
    evento.preventDefault();
    aviso.limpiar();

    const textoMonto = campoMonto.value.trim();
    const monto = Number(textoMonto);
    if (textoMonto === "" || !Number.isFinite(monto) || monto <= 0) {
      aviso.mostrar("El monto debe ser mayor que 0", campoMonto);
      return;
    }
    const tipo = campoTipo.value;
    if (tipo === "") {
      aviso.mostrar(mensajeTipo, campoTipo);
      return;
    }

    boton.disabled = true;
    try {
      const r = await fetch(`/api/${plural}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ monto, tipo }),
      });
      if (r.status === 201) {
        aviso.limpiar();
        form.reset();
        campoTipo.value = "";
        await cargarLista();
        campoMonto.focus();
      } else if (r.status === 422) {
        aviso.mostrar("Datos inválidos");
      } else {
        aviso.mostrar(`No se pudo guardar el ${prefijo}`);
      }
    } catch {
      aviso.mostrar(`No se pudo guardar el ${prefijo}`);
    } finally {
      boton.disabled = false;
    }
  }

  form.addEventListener("submit", guardar);
  cargarCategorias();
  cargarLista();
}
