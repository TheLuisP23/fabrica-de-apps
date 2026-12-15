"""Hook PreToolUse: cada rol solo escribe en sus archivos.

Uso: guardia.py <carpeta de trabajo> <rol> [archivos congelados...]. Recibe por stdin la llamada que el agente quiere
hacer. Salir con código 2 la bloquea y el texto de stderr le llega al agente como explicación.
Ante cualquier duda (entrada ilegible, ruta rara) bloquea.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from permisos import puede_escribir  # noqa: E402


def main() -> int:
    trabajo, rol, congelados = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3:]
    try:
        ruta = json.load(sys.stdin)["tool_input"]["file_path"]
        destino = (trabajo / ruta).resolve()
        relativa = destino.relative_to(trabajo).as_posix()
    except (ValueError, KeyError, TypeError, OSError):
        print("Bloqueado: la ruta no está dentro de la carpeta de trabajo.", file=sys.stderr)
        return 2
    if puede_escribir(rol, relativa, congelados):
        return 0
    print(f"Bloqueado: el rol '{rol}' no puede escribir '{relativa}'.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
