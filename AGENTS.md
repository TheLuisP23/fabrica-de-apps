# Fábrica de aplicaciones

Esta carpeta convierte funcionalidades en lenguaje natural en aplicaciones web desplegadas en AWS. El trabajo
(spec, pruebas, código, revisión y despliegue) lo hacen agentes en GitHub Actions. Hay dos tipos de pedido:

## 1. «Quiero una app que…» o «agrégale esto a mi app»

Usa la fábrica. **No programes la aplicación tú mismo** ni edites `apps/`: te saltarías la spec, el QA y el
despliegue, y tus cambios no llegarían a la URL.

1. Decide si es una app nueva o un cambio. Para un cambio, busca el nombre exacto:
   `powershell -ExecutionPolicy Bypass -File .\fabrica.ps1 -Listar`. Si más de una app encaja, pregunta cuál.
2. Escribe `funcionalidades.md` (git lo ignora) en UTF-8: un título `# Nombre` y una funcionalidad por línea, con
   `- `. Conserva lo que pidió la persona. No agregues funcionalidades ni decisiones técnicas; los detalles que
   falten los resuelve el especificador y quedan como supuestos en el informe.
3. Inicia la fábrica y dile a la persona qué enviaste. Un pedido claro ya es la autorización. No inicies dos veces
   el mismo pedido: cada ejecución gasta cuota de IA.
   - Nueva: `powershell -ExecutionPolicy Bypass -File .\fabrica.ps1 funcionalidades.md -SinEsperar`
   - Cambio: lo mismo con `-Modificar <nombre>`. Conserva la URL y los datos.
4. Suele tardar bastantes minutos. Consulta cada pocos minutos con
   `powershell -ExecutionPolicy Bypass -File .\fabrica.ps1 -Estado <número>` hasta que diga `RESULTADO:`. Si no
   puedes esperar, entrega ese comando a la persona.
5. Entrega la URL. Si el informe (`apps/<nombre>/INFORME.md` en el repositorio) tiene la sección «Lo que no se
   construyó», dilo también. Si falló, resume la causa con
   `gh run view <número> --log-failed`; no reintentes sin consultarlo.

Retirar una app (`-Retirar`) y `destruir.ps1` quitan cosas en uso: hazlo solo si lo piden de forma expresa.
Nunca pidas ni muestres el token de Claude; se guarda con `.\configurar.ps1 -SoloCredencial`.

## 2. Cambiar la fábrica misma

- `harness/` orquestador y compuertas · `plantilla/` base de cada app · `infra/` Terraform y scripts del servidor
- `apps/` lo escribe el workflow: no lo edites a mano.
- Las reglas de los agentes que construyen apps están en `plantilla/CLAUDE.md` y `harness/roles/`. Una regla nueva
  se respalda con una compuerta en `harness/compuertas.py` y una prueba que demuestre que se cierra.
- Las restricciones del contenedor están en `infra/gestionar.sh` y `infra/probar-imagen.sh`: cámbialas juntas.
- Los cambios surten efecto al subirlos a `main`; los de `infra/`, además, al ejecutar `configurar.ps1`.

Verificar: `ruff check .`, `python -m pytest`, `terraform -chdir=infra validate`.
