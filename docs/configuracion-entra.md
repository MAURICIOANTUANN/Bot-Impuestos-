# Configuración previa (una sola vez)

Para que `csctl.py` pueda conectarse a tu entorno de Copilot Studio necesitas
dos datos: la **URL del entorno Dataverse** y un **client id** de una app
registrada en Entra ID.

## 1. Obtener la URL del entorno

1. Entra a https://admin.powerplatform.microsoft.com → **Entornos**.
2. Abre el entorno donde vivirá el agente (o crea uno).
3. Copia la **URL del entorno**, con forma `https://org1234abcd.crm.dynamics.com`
   (la región puede variar: `crm4`, `crm2`, etc.).

Requisitos del entorno: tener **Dataverse habilitado** y tu usuario con rol
de creador; además necesitas licencia/trial de **Copilot Studio**
(https://copilotstudio.microsoft.com — el trial se activa desde ahí mismo).

## 2. Registrar la aplicación en Entra ID

1. https://portal.azure.com → **Microsoft Entra ID** → **App registrations** → **New registration**.
2. Nombre: `csctl-bot-impuestos`. Cuentas: *solo este directorio (single tenant)*. Sin redirect URI.
3. En la app creada:
   - **Authentication** → activar **Allow public client flows** = *Yes* (necesario para device code).
   - **API permissions** → **Add a permission** → **Dynamics CRM** (aparece también como *Dataverse*) → *Delegated* → `user_impersonation` → agregar. Si tu organización lo exige, pulsa *Grant admin consent*.
4. Copia el **Application (client) ID** de la página *Overview*.

## 3. Conectarse

```bash
pip install -r requirements.txt
python csctl.py login --env-url https://TUORG.crm.dynamics.com --client-id <CLIENT_ID>
```

El comando muestra un código y la URL https://microsoft.com/devicelogin:
abres la URL en tu navegador, pegas el código e inicias sesión con tu cuenta
corporativa. El token queda guardado en `.csctl/` (ignorado por git).

Verifica con:

```bash
python csctl.py whoami
python csctl.py list-agents
```
