"""Cómo se ejecuta un agente: Claude Code sin interfaz (`claude -p`), o uno simulado sin costo."""

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

HARNESS = Path(__file__).resolve().parent
EDICION = "Read,Edit,Write,Bash"
VERIFICAR = "Edit,Write,Bash(python -m pytest *),Bash(python -m ruff check *)"


@dataclass(frozen=True)
class Rol:
    herramientas: str  # las que existen para el agente
    permitidas: str  # las que corren sin pedir permiso; el resto se deniega (dontAsk)
    turnos: int
    presupuesto: float


ROLES = {
    "especificador": Rol("Read", "Read", 15, 2.0),
    "qa": Rol(EDICION, VERIFICAR, 60, 4.0),
    "implementador": Rol(EDICION, VERIFICAR, 120, 6.0),
    # Sin reglas para Bash, en modo dontAsk solo corren comandos de lectura (ls, grep, cat...).
    "revisor": Rol("Read,Bash", "Read", 40, 2.0),
}


class FalloAgente(RuntimeError):
    """El agente no pudo trabajar (credenciales, presupuesto, servicio). Reintentar no ayuda."""


@dataclass
class Respuesta:
    texto: str
    datos: dict | None
    sesion: str | None


class AgenteClaude:
    def __init__(self, trabajo: Path, presupuesto_total: float):
        self.trabajo = trabajo
        self.congelados: list[str] = []
        self.presupuesto_total = presupuesto_total
        self.modelo = os.environ.get("FABRICA_MODELO") or "claude-opus-5-5"
        self.esfuerzo = os.environ.get("FABRICA_ESFUERZO") or "high"
        self._costos: dict[str, float] = {}
        self.binario = shutil.which("claude")
        if not self.binario:
            raise FalloAgente("No se encontró el comando 'claude' (npm install -g @anthropic-ai/claude-code)")

    @property
    def costo(self) -> float:
        return sum(self._costos.values())

    def comando(self, nombre: str, presupuesto: float, esquema: dict | None, sesion: str | None) -> list[str]:
        rol = ROLES[nombre]
        guardia = {
            "type": "command",
            "command": sys.executable,
            "args": [str(HARNESS / "hooks" / "guardia.py"), str(self.trabajo), nombre, *self.congelados],
            "timeout": 20,
            "onFailure": "block",
        }
        ajustes = {"hooks": {"PreToolUse": [{"matcher": "Edit|Write|NotebookEdit", "hooks": [guardia]}]}}
        opciones = {
            "--output-format": "json",
            "--model": self.modelo,
            "--effort": self.esfuerzo,
            "--max-turns": str(rol.turnos),
            "--max-budget-usd": f"{presupuesto:.2f}",
            "--permission-mode": "dontAsk",
            "--tools": rol.herramientas,
            "--allowedTools": rol.permitidas,
            "--setting-sources": "project",
            "--settings": json.dumps(ajustes),
            "--append-system-prompt-file": str(HARNESS / "roles" / f"{nombre}.md"),
        }
        if esquema:
            opciones["--json-schema"] = json.dumps(esquema)
        if sesion:
            opciones["--resume"] = sesion
        return [self.binario, "-p", "--strict-mcp-config", *(x for par in opciones.items() for x in par)]

    def ejecutar(
        self, nombre: str, prompt: str, esquema: dict | None = None, sesion: str | None = None
    ) -> Respuesta:
        presupuesto = min(ROLES[nombre].presupuesto, self.presupuesto_total - self.costo)
        if presupuesto < 0.05:
            raise FalloAgente(f"Se agotó el presupuesto de la ejecución (US$ {self.presupuesto_total:.2f})")
        # Un secreto sin configurar llega de GitHub Actions como cadena vacía: se descarta.
        entorno = {k: v for k, v in os.environ.items() if v or not k.startswith(("ANTHROPIC_", "CLAUDE_"))}
        entorno |= {
            "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1",  # los comandos del agente no ven las credenciales
            "DISABLE_AUTOUPDATER": "1",
            "BASH_DEFAULT_TIMEOUT_MS": "600000",
            "PYTHONUTF8": "1",
        }
        try:
            p = subprocess.run(
                self.comando(nombre, presupuesto, esquema, sesion),
                input=prompt,
                cwd=self.trabajo,
                env=entorno,
                timeout=3600,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
            )
        except subprocess.TimeoutExpired as e:
            raise FalloAgente(f"El agente {nombre} superó una hora de trabajo") from e
        return self.interpretar(nombre, p.stdout, p.stderr)

    def interpretar(self, nombre: str, salida: str, error: str) -> Respuesta:
        try:
            r = json.loads(salida)
        except ValueError as e:
            raise FalloAgente(f"Salida inesperada de claude: {(error or salida)[-1500:]}") from e
        sesion = r.get("session_id")
        # Al reanudar una sesión, total_cost_usd ya incluye lo anterior: se reemplaza, no se suma.
        clave = sesion or nombre
        self._costos[clave] = max(self._costos.get(clave, 0.0), r.get("total_cost_usd") or 0.0)
        if r.get("is_error") or r.get("subtype") != "success":
            # Sin turnos o sin JSON válido: lo hecho sirve; la compuerta dirá qué falta.
            if r.get("subtype") not in {"error_max_turns", "error_max_structured_output_retries"}:
                detalle = r.get("result") or r.get("errors") or error[-800:]
                raise FalloAgente(f"El agente {nombre} terminó con {r.get('subtype')}: {detalle}")
        return Respuesta(r.get("result") or "", r.get("structured_output"), sesion)


class AgenteSimulado:
    """Copia una solución ya escrita en vez de llamar a la IA: prueba la fábrica gratis."""

    costo = 0.0
    congelados: list[str] = []

    def __init__(self, trabajo: Path, origen: Path):
        self.trabajo, self.origen = trabajo, origen

    def ejecutar(
        self, nombre: str, prompt: str, esquema: dict | None = None, sesion: str | None = None
    ) -> Respuesta:
        datos = None
        if nombre == "especificador":
            datos = json.loads((self.origen / "spec.json").read_text(encoding="utf-8"))
        elif nombre == "revisor":
            datos = {"resumen": "Revisión simulada: no se usó IA.", "hallazgos": []}
        else:
            carpeta = "tests" if nombre == "qa" else "app"
            shutil.copytree(self.origen / carpeta, self.trabajo / carpeta, dirs_exist_ok=True)
        return Respuesta("simulado", datos, nombre)
