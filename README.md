# Bot de Impuestos — Agente Tributario Corporativo en Copilot Studio

Herramienta + contenido para crear y mantener un **agente conversacional de
impuestos corporativo** en Microsoft Copilot Studio, gestionado desde este
repositorio (agent-as-code).

## ¿Qué hay aquí?

```
csctl.py                 CLI: conecta con Copilot Studio (Dataverse Web API)
build_kb.py              Genera la base de conocimiento (respuestas generativas)
kb/                      Base de conocimiento que se carga en Copilot Studio
faq_to_topics.py         Convierte el CSV en tópicos (modo clásico, rígido)
build_calendario.py      Genera el calendario de cumplimiento (Planner, .ics, KB)
plannerctl.py            CLI: carga el calendario en Microsoft Planner (Graph)
calendario/              Fuente única de vencimientos tributarios y feriados
agent/agent.yaml         Definición del agente (nombre, idioma, instrucciones)
agent/topics/*.yaml      Tópicos del agente (preguntas frecuentes) versionados
docs/levantamiento.md    Guía completa del levantamiento con el equipo
docs/plantilla-faq.csv   Planilla para capturar las FAQ y respuestas oficiales
docs/conocimiento.md     Cómo pasar a respuestas generativas y conectar el SII
docs/diagnostico-generativo.md  Si el bot responde "no sé cómo ayudarle"
docs/benchmark-asistentes-tributarios.md  Qué hacen otros asistentes y qué copiar
docs/configuracion-acceso.md  Cómo conectarse (sin licencia de Azure)
docs/acceso-condicional.md    Si el login lo bloquea una política de TI
docs/puesta-en-marcha.md  Paso a paso desde cero para dejar el calendario operando
docs/calendario-cumplimiento.md  Calendario de vencimientos: una fuente, tres salidas
docs/flujo-power-automate.md  El flujo que carga el calendario en Planner, campo por campo
docs/troubleshooting.md  Errores encontrados y resueltos
docs/plan-b-manual.md    Crear el agente por la interfaz web si el CLI falla
```

## Dos modos de funcionamiento

| | Modo clásico (tópicos) | Modo generativo (conocimiento) |
|---|---|---|
| Cómo responde | Coincidencia con frases de activación | Razona sobre la base de conocimiento |
| Si cambias la redacción | No responde | Responde igual |
| Casos nuevos | No los cubre | Los razona con los criterios aprobados |
| Se arma con | `faq_to_topics.py` → `push-topics` | `build_kb.py` → subir `kb/` en la UI |

El modo generativo es el recomendado. Guía completa en
[docs/conocimiento.md](docs/conocimiento.md).

La derivación al equipo humano se mantiene como **tópico determinista**
(`agent/topics/00-derivacion.yaml`) en ambos modos: no debe depender del
criterio del modelo.

## Estado — MVP ola 1 (Chile)

Flujo verificado de punta a punta contra un entorno real: el agente se crea,
recibe los tópicos y se publica desde el CLI.

`docs/plantilla-faq.csv` tiene **35 filas**: 22 `aprobada` (se cargan al
agente) y 13 `borrador` (no se cargan). Cubre IVA/F29, Renta/RLI, Impuesto
Adicional/F50 y cumplimiento general.

> ⚠️ **Las respuestas marcadas `aprobada` fueron redactadas a partir de
> normativa pública (DL 825, LIR, Código Tributario) y del levantamiento,
> pero AÚN NO cuentan con el visado del especialista tributario.** Ese
> visado es el paso 10–12 del cronograma y es obligatorio antes de abrir el
> agente al equipo. Hasta entonces, úsalo como demo, no como fuente oficial.

Las 13 filas en `borrador` son las que dependen de un criterio interno, de
una fecha del año en curso o de una instrucción por confirmar. No llegan al
agente hasta que alguien las apruebe explícitamente.

**Alcance deliberado:** solo normativa general y pública. El agente no
contiene ni accede a sociedades, RUT, montos, proveedores ni casos en
fiscalización. Sin integraciones a ERP ni SharePoint en esta ola.

## Flujo de trabajo

```
 Levantamiento con el equipo          Este repo                    Copilot Studio
┌──────────────────────────┐   ┌─────────────────────┐   ┌──────────────────────┐
│ correos/tickets/encuesta │ → │ plantilla-faq.csv    │ → │ csctl.py create-agent│
│ entrevistas + taller     │   │ faq_to_topics.py     │   │ csctl.py push-topics │
│ respuestas aprobadas     │   │ agent/topics/*.yaml  │   │ csctl.py publish     │
└──────────────────────────┘   └─────────────────────┘   └──────────────────────┘
```

## Inicio rápido

> **No requiere suscripción ni licencia de Azure.** El CLI usa el client id
> público de Microsoft para Dataverse. Solo necesitas tu cuenta corporativa
> con acceso al entorno y una licencia/trial de Copilot Studio.
> Detalles en [docs/configuracion-acceso.md](docs/configuracion-acceso.md).

**Ejecuta estos comandos en tu máquina** (la red de la sesión remota de Claude
bloquea `*.dynamics.com`):

```bash
pip install -r requirements.txt
python csctl.py login --env-url https://org47911704.crm2.dynamics.com
python csctl.py whoami           # verifica la conexión
python csctl.py create-agent     # crea el agente definido en agent/agent.yaml
python csctl.py push-topics      # sube los tópicos de agent/topics/
python csctl.py publish          # publica el agente
```

Si el CLI no logra autenticarse por restricciones del tenant, usa
[docs/plan-b-manual.md](docs/plan-b-manual.md).

3. **Actualizar contenido:** edita `docs/plantilla-faq.csv` (pon `estado`
   en `aprobada` cuando el especialista valide una fila) y regenera:

```bash
python faq_to_topics.py              # CSV → tópicos YAML (solo filas aprobadas)
python csctl.py push-topics --prune  # sube y borra los que ya no existen
python csctl.py publish
```

   `--prune` solo elimina tópicos gestionados por este repo; los tópicos de
   sistema del agente (Saludo, Despedida, Al producirse un error…) no se tocan.

   El **disclaimer legal** vive en `agent/agent.yaml` y se agrega
   automáticamente al final de cada respuesta: editarlo ahí lo cambia en los
   22 tópicos a la vez.

   Guía del levantamiento: [docs/levantamiento.md](docs/levantamiento.md).
   Respuestas del equipo: [docs/levantamiento-respuestas.md](docs/levantamiento-respuestas.md).

4. **Despliegue en Teams:** desde la UI de Copilot Studio
   (Canales → Microsoft Teams) una vez publicado.

## Notas importantes

- `agent/topics/` contiene dos tópicos deterministas escritos a mano
  (`00-derivacion`, `01-capacidades`) que se mantienen en ambos modos, más
  los `faq-*.yaml` generados desde la planilla por `faq_to_topics.py`.
  Regenerar la FAQ nunca pisa los dos primeros.
- `.csctl/` guarda tokens y configuración local; está en `.gitignore` y
  nunca debe subirse.
- La API de Dataverse para bots (`bots` / `botcomponents` / `PvaPublish`)
  es la misma que usa la UI de Copilot Studio, pero su contrato puede
  evolucionar; si algún comando devuelve un error del servidor, pega el
  mensaje en la sesión de Claude para ajustar el cliente.
- Alternativa oficial de Microsoft por CLI: Power Platform CLI
  (`pac copilot list|create|publish`) — útil como plan B.
- Un agente de impuestos debe llevar **disclaimer** ("respuesta orientativa,
  no constituye asesoría tributaria") y reglas de escalamiento; ambas cosas
  están contempladas en las instrucciones (`agent/agent.yaml`) y en el
  cuestionario del levantamiento.
