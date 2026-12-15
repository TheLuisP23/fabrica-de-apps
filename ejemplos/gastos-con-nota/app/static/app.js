const $ = (id) => document.getElementById(id);

async function cargar() {
  const filtro = $("filtro").value;
  const r = await fetch("/api/gastos" + (filtro ? `?categoria=${encodeURIComponent(filtro)}` : ""));
  const { gastos, total } = await r.json();
  $("total").textContent = total.toFixed(2);
  $("vacio").hidden = gastos.length > 0;
  $("lista").replaceChildren(...gastos.map(fila));
}

function fila(gasto) {
  const li = document.createElement("li");
  li.dataset.testid = "gasto";
  const texto = document.createElement("span");
  texto.textContent = gasto.nota ? `${gasto.descripcion} · ${gasto.nota}` : gasto.descripcion;
  const categoria = document.createElement("small");
  categoria.textContent = gasto.categoria;
  const monto = document.createElement("strong");
  monto.textContent = gasto.monto.toFixed(2);
  const boton = document.createElement("button");
  boton.dataset.testid = "eliminar";
  boton.textContent = "Eliminar";
  boton.setAttribute("aria-label", `Eliminar ${gasto.descripcion}`);
  boton.onclick = async () => {
    await fetch(`/api/gastos/${gasto.id}`, { method: "DELETE" });
    cargar();
  };
  li.append(texto, categoria, monto, boton);
  return li;
}

$("formulario").onsubmit = async (evento) => {
  evento.preventDefault();
  const f = evento.target;
  const r = await fetch("/api/gastos", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      descripcion: f.descripcion.value,
      monto: Number(f.monto.value),
      categoria: f.categoria.value,
      nota: f.nota.value,
    }),
  });
  $("error").hidden = r.ok;
  if (!r.ok) {
    $("error").textContent = "Escribe una descripción y un monto mayor que 0.";
    return;
  }
  f.reset();
  f.descripcion.focus();
  cargar();
};

$("filtro").onchange = cargar;
cargar();
