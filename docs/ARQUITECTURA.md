# Arquitectura

## Idea central

Un modelo de IA puede escribir una app entera, pero también puede decir que terminó sin haber terminado.
La ingeniería de harness consiste en no depender de su palabra: los agentes **proponen** y un programa
determinista **decide**. `harness/orquestador.py` controla el orden, los reintentos y el presupuesto; ningún
agente elige qué etapa sigue ni declara que algo pasa.

## Las piezas del harness

| Pieza | Dónde | Qué evita |
|---|---|---|
| Spec estructurada (SDD) | `harness/spec_schema.json` | Que QA e implementación entiendan cosas distintas |
| Roles con contexto separado | `harness/roles/` | Que quien programa adapte las pruebas a su código |
| Plantilla fija | `plantilla/` | Decisiones repetidas y dependencias inesperadas |
| Compuertas | `harness/compuertas.py` | Avanzar con trabajo incompleto |
| Hook `PreToolUse` | `harness/hooks/guardia.py` | Que un rol escriba en archivos de otro |
| Candado | `compuertas.Candado` | Lo mismo, por caminos que el hook no ve: compara y restaura los archivos |
| Ciclo de corrección | `orquestador.implementar` | Que un error menor obligue a empezar de cero |
| Arbitraje | `orquestador.construir` | Quedarse atascado por una prueba que contradice la spec |
| Límites | Intentos, turnos, US$ y tiempo | Ciclos infinitos y sorpresas en la factura |
| Evidencia | `evidencia.json`, `INFORME.md` | Tener que creer que funcionó |

### Por qué la "fase roja"

Antes de programar, las pruebas corren contra la plantilla vacía y **todas** deben fallar. Una prueba que ya
pasa no comprueba nada. Para que un «si no existe, responde 404» no pase por casualidad, en esa fase las rutas
sin implementar responden 501 (`plantilla/app/main.py`).

### Modificar sin romper

Una modificación pasa por las mismas etapas, con la versión desplegada como punto de partida:

| Riesgo | Control |
|---|---|
| La IA cambia algo que nadie pidió | `validar_continuidad`: todo criterio alterado debe declararse con su motivo |
| Se debilita una prueba para que pase | `validar_conservadas`: las pruebas de lo que no cambia se comparan con las anteriores |
| La spec olvidó declarar un criterio que el cambio altera | `rectificar`: el especificador lo declara con su motivo; solo se desbloquean las pruebas anteriores que fallan |
| La prueba nueva no comprueba nada | Fase roja contra la versión anterior: lo nuevo falla y lo demás pasa |
| El código nuevo no entiende los datos viejos | `probar_migracion.py` arranca la versión nueva sobre bases de la anterior y cuenta filas |
| Se edita un esquema ya aplicado | `esquema.sql` y las migraciones existentes quedan congelados |
| Dos cambios simultáneos se pisan | `concurrency` por app, y cada ejecución parte de lo último de `main` |

### Cómo se ejecuta un agente

`harness/agentes.py` llama a Claude Code sin interfaz (`claude -p`) con:

- `--permission-mode dontAsk` y una lista corta de comandos: lo que no está permitido se deniega, no se pregunta.
- `--json-schema` en el especificador y el revisor: la respuesta es JSON validado, no texto libre.
- `--max-turns` y `--max-budget-usd` por rol, más un tope global por aplicación.
- `--resume` para que una corrección conserve el contexto. El revisor siempre empieza sin contexto previo.
- `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1`: los comandos que lanza el agente no reciben la credencial.

## Despliegue

```mermaid
flowchart LR
    subgraph GitHub Actions
      C[construir<br/>secreto de Claude<br/>ejecuta código generado] -- imagen --> D[desplegar<br/>rol de AWS<br/>no ejecuta código generado]
      D --> P[publicar<br/>escribe en el repo]
    end
    D -- OIDC --> ECR[(ECR)]
    D -- SSM --> EC2
    subgraph EC2
      Caddy -- nombre de la app --> A1[app A]
      Caddy --> A2[app B]
    end
    ECR --> EC2
    N([Navegador]) -- puerto 80 --> Caddy
```

**Tres trabajos, tres privilegios.** El trabajo que ejecuta código escrito por la IA no tiene credenciales de
AWS ni permiso para escribir en el repositorio. El que tiene credenciales de AWS solo mueve la imagen ya probada.

**Sin llaves permanentes.** GitHub obtiene credenciales de AWS temporales por OIDC. El rol solo acepta este
repositorio en la rama `main`. Desde julio de 2026 los repositorios nuevos llevan ids numéricos en el `sub`
(`repo:usuario@123/repo@456:...`), así que `configurar.ps1` lee el prefijo real desde la API de GitHub.

**Sin SSH.** El puerto 22 no está abierto. GitHub solo puede ejecutar un documento SSM concreto
(`infra/gestionar.sh`), con parámetros validados por expresión regular. No puede ejecutar comandos libres.

**Cambio de versión seguro.** Se detiene la versión anterior, se copia su base y arranca la nueva, que puede migrarla.
Si no queda sana, vuelven la base copiada y la versión anterior. Se prefirió una pausa de segundos a tener dos
versiones escribiendo en la misma base. La copia cubre ese momento: no reemplaza a un respaldo periódico.

**Contenedores restringidos.** Usuario sin privilegios, disco de solo lectura, 256 MB, sin capacidades de Linux
y sin acceso a las credenciales del servidor (IMDSv2 con un solo salto).

**Quién puede pedir.** Un issue solo inicia la fábrica si lo abre la persona dueña del repositorio.

## Decisiones

| Decisión | Alternativa | Motivo |
|---|---|---|
| Una EC2 con Docker y Caddy | EKS, ECS | El reto pide EC2; es más barato y basta para varias apps pequeñas |
| Infraestructura creada una vez | `terraform apply` en cada pedido | Desplegar tarda minutos y la IA nunca toca la infraestructura |
| Plataforma fija | Que la IA elija tecnologías | Menos variabilidad: el harness sabe cómo probar y desplegar cualquier resultado |
| SQLite en un volumen | RDS | Suficiente para demostraciones, sin costo adicional |
| Orquestador propio en Python | Un solo agente con un prompt largo | Las reglas se cumplen por código y se pueden probar (`tests/test_harness.py`) |

## Qué falta para producción

HTTPS con dominio propio, copias de seguridad de los volúmenes, inicio de sesión, más de un servidor y
aprobación humana de la spec antes de construir.
