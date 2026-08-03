# Bot de Impuestos — Agente Tributario Corporativo en Copilot Studio

Herramienta + contenido para crear y mantener un **agente conversacional de
impuestos corporativo** en Microsoft Copilot Studio, gestionado desde este
repositorio (agent-as-code).

## ¿Qué hay aquí?

```
csctl.py                 CLI: conecta con Copilot Studio (Dataverse Web API)
faq_to_topics.py         Convierte el CSV del levantamiento en tópicos del agente
agent/agent.yaml         Definición del agente (nombre, idioma, instrucciones)
agent/topics/*.yaml      Tópicos del agente (preguntas frecuentes) versionados
docs/levantamiento.md    Guía completa del levantamiento con el equipo
docs/plantilla-faq.csv   Planilla para capturar las FAQ y respuestas oficiales
docs/configuracion-acceso.md  Cómo conectarse (sin licencia de Azure)
docs/acceso-condicional.md    Si el login lo bloquea una política de TI
docs/troubleshooting.md  Errores encontrados y resueltos
docs/plan-b-manual.md    Crear el agente por la interfaz web si el CLI falla
```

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

- Los tópicos incluidos en `agent/topics/` traen las **categorías típicas**
  de un área tributaria (vencimientos, facturas, retenciones, IVA, gastos,
  certificados, escalamiento) con respuestas marcadas `[COMPLETAR EN
  LEVANTAMIENTO]` — el contenido real sale de la planilla FAQ.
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
