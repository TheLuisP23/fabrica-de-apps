# Fábrica de aplicaciones

Le das funcionalidades en lenguaje natural y te devuelve la URL de la aplicación funcionando en AWS.
Por dentro escribe la spec, las pruebas y el código, corre QA y despliega, sin intervención humana.

```powershell
.\fabrica.ps1 funcionalidades.md
# ...
# RESULTADO: gastos-12 lista en http://gastos-12.3-14-15-92.sslip.io
```

`funcionalidades.md` es una lista normal:

```markdown
# Control de gastos
- Registrar un gasto con descripción, monto y categoría
- Ver la lista de mis gastos y el total gastado
- Filtrar los gastos por categoría
```

También puedes abrir un issue **Nueva aplicación** en GitHub: la URL llega como comentario.

## Pedirlo desde VS Code

Abre esta carpeta y escríbele al agente (Claude Code, Copilot u otro que lea `AGENTS.md`):

> Quiero una app para anotar tareas con fecha límite.

> Agrégale a gastos una nota opcional en cada gasto.

[AGENTS.md](AGENTS.md) le indica que use la fábrica en vez de programar por su cuenta: escribe la lista, inicia la
ejecución, la consulta y te entrega la URL.

## Cómo funciona

```mermaid
flowchart TD
    U([Funcionalidades]) --> E[Especificador<br/>IA]
    E --> G1{Compuerta 1<br/>spec completa}
    G1 -- errores --> E
    G1 --> Q[QA<br/>IA]
    Q --> G2{Compuerta 2<br/>cada criterio con prueba<br/>y todas fallan sin app}
    G2 -- errores --> Q
    G2 --> I[Implementador<br/>IA]
    I --> G3{Compuerta 3<br/>todas las pruebas pasan<br/>y nadie las tocó}
    G3 -- errores --> I
    G3 -- 4 intentos sin éxito --> Q
    G3 --> R[Revisor<br/>IA, contexto nuevo]
    R -- bloqueante --> I
    R --> D[Imagen Docker probada]
    D --> A[ECR → SSM → EC2]
    A --> H{Comprobación<br/>de la URL pública}
    H --> URL([URL])
```

| Etapa | Quién la hace | Cómo se aprueba (sin IA) |
|---|---|---|
| Spec | Agente especificador | Esquema JSON; cada línea del pedido está cubierta o rechazada con motivo |
| Pruebas | Agente QA, sin ver código | Cada criterio tiene prueba; **todas fallan con la app vacía** (TDD) |
| Código | Agente implementador | Pruebas de API y de navegador (Playwright) en verde, análisis estático |
| Revisión | Agente revisor, solo lectura | Sin hallazgos bloqueantes |
| Despliegue | GitHub Actions | `/health` responde con la versión recién desplegada |

Si una etapa agota sus intentos, no se despliega nada y el informe dice dónde se detuvo.
El detalle y las decisiones están en [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).

### Modificar una aplicación

`-Modificar` parte de la spec, las pruebas y el código actuales, y conserva la URL y los datos. Agrega controles:

- Cambiar o quitar un criterio anterior exige declararlo con su motivo; queda en el informe.
- Las pruebas de lo que no cambia siguen idénticas y deben pasar antes y después.
- Los cambios de base de datos van en migraciones, probadas sobre datos creados por la versión anterior.
- Al desplegar se copia la base. Si la versión nueva no arranca, vuelven la versión y los datos anteriores.

La app deja de responder unos segundos durante el cambio.

## Configuración (una sola vez)

Necesitas `git`, `gh`, `aws` y `terraform` con sesión iniciada en GitHub y AWS, y una credencial de Claude:
tu suscripción Pro o Max, o una API key de [platform.claude.com](https://platform.claude.com).

```powershell
.\configurar.ps1
```

El script hace lo siguiente, y puedes repetirlo sin duplicar nada:

1. Crea el repositorio privado `fabrica-de-apps` y la etiqueta `nueva-app`.
2. Crea con Terraform el servidor EC2, la red, ECR y el rol que usará GitHub. Muestra el plan y espera tu `yes`.
3. Guarda las variables del repositorio (tabla de abajo).
4. Pide la credencial de Claude y la guarda como secreto cifrado.
5. Sube el código.

Para reemplazar solo la credencial: `.\configurar.ps1 -SoloCredencial`.

| Nombre en GitHub | Tipo | Para qué | Lo pone |
|---|---|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` o `ANTHROPIC_API_KEY` | Secreto | Ejecutar los agentes | Tú, cuando el script lo pide |
| `AWS_ROL`, `AWS_REGION` | Variable | Entrar a AWS por OIDC, sin access keys | `configurar.ps1` |
| `ECR_REPOSITORIO`, `EC2_INSTANCIA`, `SSM_DOCUMENTO`, `FABRICA_DOMINIO` | Variable | Destino del despliegue | `configurar.ps1` |
| `FABRICA_MODELO` | Variable opcional | Modelo (por defecto `claude-opus-5-5`) | Tú |
| `FABRICA_ESFUERZO` | Variable opcional | `low`, `medium`, `high`... (por defecto `high`) | Tú |
| `FABRICA_PRESUPUESTO_USD` | Variable opcional | Tope de gasto de IA por aplicación (por defecto 15) | Tú |

## Uso diario

```powershell
.\fabrica.ps1 ejemplos\gastos\funcionalidades.md      # crear desde un archivo
.\fabrica.ps1 -Funcionalidades 'Anotar tareas', 'Marcar una tarea como hecha'
.\fabrica.ps1 cambios.md -Modificar gastos-12         # cambiar una aplicación
.\fabrica.ps1 -Listar                                # ver las aplicaciones y sus URL
.\fabrica.ps1 funcionalidades.md -SinEsperar         # iniciar sin esperar...
.\fabrica.ps1 -Estado 123456789                      # ...y consultar esa ejecución
.\fabrica.ps1 -Retirar gastos-12                      # quitar una aplicación
.\destruir.ps1                                        # eliminar todo de AWS
```

Cada aplicación queda en `apps/<nombre>/` con su spec, sus pruebas, su `INFORME.md` y `evidencia.json`.

## Costos

- **AWS:** unos US$ 20 al mes si el servidor queda encendido (t3.small, IP pública y disco). Puede ser menos
  si tu cuenta tiene crédito gratuito. `destruir.ps1` lo lleva a cero, salvo unos centavos del bucket de estado.
- **IA:** con suscripción consume tu cuota; con API key se paga por uso, hasta el tope configurado.

## Probar la fábrica sin gastar

El agente simulado entrega la solución de `ejemplos/gastos`, y todo lo demás corre de verdad:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r harness\requirements.txt
.venv\Scripts\playwright install chromium
.venv\Scripts\python -m pytest
.venv\Scripts\python harness\orquestador.py --entrada ejemplos\gastos\funcionalidades.md --simulado ejemplos\gastos --salida .trabajo\gastos
```

## Límites

- Las aplicaciones son web con FastAPI, SQLite y HTML/JS. Si pides Bootstrap, usan la versión 3.4.1 o 5.3.9 incluida
  en la plantilla; no cargan nada de internet. Lo que no cabe ahí (cobros, correos, integraciones)
  se declara en el informe como no construido; no se simula.
- Las URL son HTTP, sin cifrar, y públicas. No uses contraseñas ni datos reales. Para HTTPS hace falta un
  dominio propio.
- Las direcciones usan [sslip.io](https://sslip.io), un DNS gratuito de terceros que traduce el nombre a la IP.
- El servidor admite 5 aplicaciones a la vez (`max_apps` en `infra/variables.tf`).
- Una modificación se prueba con datos creados por las pruebas de la versión anterior, no con tus datos reales.
