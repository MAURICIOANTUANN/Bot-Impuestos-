# "No tiene permiso para acceder a este recurso"

> Ha iniciado sesión correctamente, pero no cumple los criterios para poder
> acceder a este recurso. Puede que haya iniciado sesión en un navegador, una
> aplicación, una ubicación o un flujo de autenticación restringidos por su
> administrador.

Este mensaje **no es un error del CLI**. Es una política de **Acceso
Condicional (Conditional Access)** de Entra ID configurada por el área de TI.
El inicio de sesión fue correcto; lo que se rechazó fue el *método* o la *app*.

## Causa más frecuente

Muchas organizaciones **bloquean el flujo de código de dispositivo** (device
code flow) porque es el vector habitual de ataques de phishing. Es la causa
número uno de este mensaje.

## Solución 1 — usar el navegador local (probar primero)

El flujo interactivo corre en el navegador de tu equipo corporativo, que sí
suele cumplir los requisitos de dispositivo gestionado/compatible:

```powershell
python csctl.py login --env-url https://org47911704.crm2.dynamics.com --auth browser
```

## Solución 2 — otro client id público

Si la política restringe apps concretas, prueba el client id de Power
Platform CLI, que suele estar aprobado en tenants con Power Platform:

```powershell
python csctl.py login --env-url https://org47911704.crm2.dynamics.com --client-id 9cee029c-6210-4654-90bb-17e6e9d36617 --auth browser
```

## Solución 3 — registrar tu propia app

Una app registrada dentro del propio tenant queda sujeta a las políticas
internas y suele pasar donde falla una app pública de terceros. Pasos en
[configuracion-acceso.md](configuracion-acceso.md), sección "Registrar tu
propia app". No requiere suscripción de Azure.

## Solución 4 — pedir a TI (con el texto listo)

Si nada de lo anterior funciona, envía esto a tu administrador de Microsoft 365:

> Necesito acceder por API a nuestro entorno de Dataverse
> `org47911704.crm2.dynamics.com` para automatizar la creación y el
> mantenimiento de un agente de Copilot Studio del área tributaria.
>
> El inicio de sesión devuelve un bloqueo de Acceso Condicional. ¿Podrían
> indicarme cuál de estas opciones es viable?
>
> 1. Permitir el flujo interactivo de navegador para mi usuario contra la
>    API de Dataverse (sin habilitar device code flow, que entiendo esté
>    bloqueado por seguridad).
> 2. Autorizar una app registration propia en nuestro tenant con permiso
>    delegado `Dynamics CRM / user_impersonation`, y darle consentimiento
>    de administrador.
>
> No requiere suscripción de Azure ni permisos de aplicación; es acceso
> delegado con mi propio usuario y mis permisos actuales en el entorno.

---

## Lo mismo con `plannerctl.py` (carga del calendario en Planner)

El bloqueo es idéntico y la salida también: por eso `plannerctl.py` usa
**navegador por defecto** y no device code.

```powershell
python plannerctl.py login                    # ya usa el navegador
python plannerctl.py login --auth browser     # explícito, es lo mismo
python plannerctl.py login --auth browser --client-id 04b07795-8ddb-461a-bbee-02f9e1bf7b46
```

La tercera línea usa el client id de **Azure CLI**, público y aprobado en la
mayoría de los tenants, por si la política restringe apps concretas.

### Si sale "Se necesita la aprobación del administrador"

Es **otro muro, más arriba**: el login pasó el Acceso Condicional, pero el tenant
tiene deshabilitado el consentimiento de usuario, así que ninguna app de terceros
puede autorizarse sin un administrador — incluidas las de Microsoft.

Esto explica por qué `csctl.py` sí funciona y `plannerctl.py` no: el client id
público de **Dataverse ya está consentido** en un tenant con Power Platform
desplegado, y el de **Graph Command Line Tools** no lo está.

No intentes rodearlo probando client ids de primera parte hasta que alguno pase:
el consentimiento de usuario está deshabilitado a propósito por el área de
seguridad. Las dos salidas legítimas son pedir el consentimiento (texto abajo) o
usar Power Automate, que corre dentro de la superficie de Power Platform ya
aprobada (ver [calendario-cumplimiento.md](calendario-cumplimiento.md), camino B).

Si ninguna pasa, el texto para TI es este:

> Necesito acceder por API a Microsoft Planner para cargar el calendario de
> vencimientos tributarios del área de Impuestos, con mi propio usuario.
>
> El inicio de sesión devuelve un bloqueo de Acceso Condicional. Son permisos
> **delegados** (`Tasks.ReadWrite`, `User.Read`): la herramienta no puede hacer
> nada en Planner que yo no pueda hacer a mano en la interfaz, y no accede a
> ningún dato fuera de los planes de los que ya soy miembro.
>
> ¿Podrían permitir el flujo interactivo de navegador para mi usuario contra
> Microsoft Graph? No pido habilitar device code flow, que entiendo esté
> bloqueado por seguridad.

Y si TI no autoriza nada, el calendario igual se carga: `calendario/out/planner.csv`
se puede importar con un flujo de Power Automate, que corre dentro del tenant y
no pasa por Acceso Condicional (ver
[calendario-cumplimiento.md](calendario-cumplimiento.md), camino B).

---

## Solución 5 — no usar el CLI

El agente se puede construir íntegramente desde la interfaz web de Copilot
Studio, que usa el inicio de sesión normal del navegador y no choca con
estas políticas. Todo el contenido ya está escrito en `agent/`:
ver [plan-b-manual.md](plan-b-manual.md).

Esta ruta desbloquea el proyecto hoy mismo; el CLI se puede habilitar
después, cuando TI responda.
