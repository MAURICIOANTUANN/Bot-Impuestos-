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

## Estado

Flujo verificado de punta a punta contra un entorno real: el agente se crea,
recibe los 7 tópicos y se publica desde el CLI. Los tópicos traen las
categorías típicas de un área tributaria con las respuestas marcadas
`[COMPLETAR EN LEVANTAMIENTO]` — el contenido real sale de la planilla FAQ.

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

3. **Levantamiento:** sigue [docs/levantamiento.md](docs/levantamiento.md),
   completa `docs/plantilla-faq.csv` con las respuestas aprobadas y luego:

```bash
python faq_to_topics.py          # CSV → tópicos YAML
python csctl.py push-topics && python csctl.py publish
```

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
