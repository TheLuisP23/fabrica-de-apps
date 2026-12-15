/* Utilidades compartidas por las pantallas. */

export const porTestId = (id) => document.querySelector(`[data-testid="${id}"]`);

export const dosDecimales = (n) => Number(n).toFixed(2);

/** Controla un elemento de error: lo muestra con un mensaje o lo oculta y vacía. */
export function crearAviso(elemento, campos = []) {
  return {
    mostrar(mensaje, campo) {
      elemento.textContent = mensaje;
      elemento.hidden = false;
      if (campo) {
        campo.setAttribute("aria-invalid", "true");
        campo.focus();
      }
    },
    limpiar() {
      elemento.textContent = "";
      elemento.hidden = true;
      for (const c of campos) c.removeAttribute("aria-invalid");
    },
  };
}
