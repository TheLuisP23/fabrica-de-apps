/* Pantalla de categorías (/categorias.html). */

import { crearAviso, porTestId } from "./comun.js";

const CLASES = ["gasto", "ingreso"];

const form = document.getElementById("form-categoria");
const campoNombre = porTestId("categoria-nombre");
const campoClase = porTestId("categoria-clase");
const boton = porTestId("categoria-guardar");
const aviso = crearAviso(porTestId("categoria-error"), [campoNombre]);
const listas = {
  gasto: { lista: porTestId("categorias-gasto-lista"), vacio: porTestId("categorias-gasto-vacio") },
  ingreso: {
    lista: porTestId("categorias-ingreso-lista"),
    vacio: porTestId("categorias-ingreso-vacio"),
  },
};

function crearItem(categoria) {
  const li = document.createElement("li");
  li.className = "list-group-item item-categoria";
  li.dataset.testid = `categoria-${categoria.clase}-item`;
  li.textContent = categoria.nombre;
  return li;
}

async function cargar() {
  try {
    const r = await fetch("/api/categorias");
    if (!r.ok) throw new Error(String(r.status));
    const categorias = await r.json();
    for (const clase of CLASES) {
      const deClase = categorias.filter((c) => c.clase === clase);
      listas[clase].lista.replaceChildren(...deClase.map(crearItem));
      listas[clase].vacio.hidden = deClase.length > 0;
    }
  } catch {
    aviso.mostrar("No se pudieron cargar las categorías");
  }
}

async function guardar(evento) {
  evento.preventDefault();
  aviso.limpiar();

  const nombre = campoNombre.value.trim();
  if (nombre === "") {
    aviso.mostrar("El nombre de la categoría es obligatorio", campoNombre);
    return;
  }

  boton.disabled = true;
  try {
    const r = await fetch("/api/categorias", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nombre, clase: campoClase.value }),
    });
    if (r.status === 201) {
      aviso.limpiar();
      campoNombre.value = "";
      await cargar();
      campoNombre.focus();
    } else if (r.status === 409) {
      aviso.mostrar("Ya existe una categoría con ese nombre", campoNombre);
    } else if (r.status === 422) {
      aviso.mostrar("Datos inválidos");
    } else {
      aviso.mostrar("No se pudo guardar la categoría");
    }
  } catch {
    aviso.mostrar("No se pudo guardar la categoría");
  } finally {
    boton.disabled = false;
  }
}

form.addEventListener("submit", guardar);
cargar();
