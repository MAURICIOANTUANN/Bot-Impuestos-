# Conexión al entorno — sin licencia ni suscripción de Azure

Tu entorno: `https://org47911704.crm2.dynamics.com`

## Lo que NO necesitas

- **Suscripción de Azure**: no. La API de Dataverse se autentica contra Entra ID,
  que viene incluido con cualquier tenant de Microsoft 365 / Power Platform.
- **Registrar una app en Entra ID**: tampoco, porque `csctl.py` usa por defecto
  el **client id público de Microsoft para Dataverse**
  (`51f81489-12ee-4a9e-aaae-a2591f45987d`), el mismo que aparece en los ejemplos
  oficiales de la Web API. Ya está registrado por Microsoft.

## Lo que SÍ necesitas

1. Tu cuenta corporativa con acceso al entorno `org47911704` y **rol de creador
   de entorno** (o System Customizer / System Administrator en Dataverse).
2. Una **licencia o trial de Copilot Studio** — es independiente de Azure. Se
   activa en https://copilotstudio.microsoft.com (hay trial de 30 días gratuito).

## Conectarse

**Importante: estos comandos se ejecutan en TU máquina, no desde la sesión de
Claude.** La red de este entorno remoto bloquea `*.dynamics.com`, así que yo
puedo construir y mantener el código, pero la conexión al tenant la haces tú.

```bash
git clone <este repo> && cd Bot-Impuestos-
pip install -r requirements.txt

python csctl.py login --env-url https://org47911704.crm2.dynamics.com
```

Verás un código y la URL https://microsoft.com/devicelogin. Abres la URL,
pegas el código e inicias sesión con tu cuenta corporativa.

Si tu máquina tiene navegador, esta variante suele ser más directa:

```bash
python csctl.py login --env-url https://org47911704.crm2.dynamics.com --auth browser
```

Verifica que quedó conectado:

```bash
python csctl.py whoami        # debe devolver tu UserId y OrganizationId
python csctl.py list-agents   # lista los agentes del entorno
```

## Si el login falla

El administrador de tu tenant puede tener restringido el client id público.
En orden, prueba:

1. **Client id de Power Platform CLI** (también público):
   ```bash
   python csctl.py login --env-url https://org47911704.crm2.dynamics.com \
     --client-id 9cee029c-6210-4654-90bb-17e6e9d36617
   ```

2. **Registrar tu propia app** (gratis, no requiere suscripción de Azure — el
   portal permite crear app registrations con Entra ID gratuito):
   - https://portal.azure.com → *Microsoft Entra ID* → *App registrations* → *New registration*
   - Nombre `csctl-bot-impuestos`, single tenant, sin redirect URI
   - *Authentication* → **Allow public client flows = Yes**
   - *API permissions* → *Dynamics CRM* → delegated → `user_impersonation`
   - Copia el *Application (client) ID* y úsalo con `--client-id`

3. **Plan B sin CLI**: crear el agente a mano en
   https://copilotstudio.microsoft.com y pegar el contenido de los tópicos.
   Ver [docs/plan-b-manual.md](plan-b-manual.md).
