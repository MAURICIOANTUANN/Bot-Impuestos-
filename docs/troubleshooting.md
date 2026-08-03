# Problemas encontrados y resueltos

Registro de los errores reales que aparecieron al montar el agente contra un
entorno de Copilot Studio, con su causa y solución. Todos están ya corregidos
en el código; sirven como referencia si aparecen en otro entorno.

## 1. "No tiene permiso para acceder a este recurso" al iniciar sesión

**Síntoma**: el login con código de dispositivo se completa en el navegador
pero Microsoft lo rechaza mencionando restricciones del administrador.

**Causa**: política de Acceso Condicional de Entra ID. Muchas organizaciones
bloquean el *device code flow* porque es vector típico de phishing.

**Solución**: usar el flujo de navegador local, que sí corre en el
dispositivo gestionado.

```powershell
python csctl.py login --env-url https://TUORG.crm2.dynamics.com --auth browser
```

Detalle completo y alternativas en [acceso-condicional.md](acceso-condicional.md).

## 2. `create-agent` → "The value 3082 of 'language' is outside the valid range"

**Causa**: la tabla `bot` de Dataverse **no acepta variantes regionales del
español** (3082 es-ES, 13322 es-CL, 2058 es-MX…). El único LCID válido para
español es **1034**.

**Solución**: `language: 1034` en `agent/agent.yaml`. El CLI ahora valida el
LCID contra `ACCEPTED_LANGUAGES` antes de llamar a la API.

## 3. `push-topics` → "An undeclared property 'ParentBotId'..."

**Causa**: el nombre de la propiedad de navegación de `botcomponent` hacia
`bot` no es `ParentBotId`. En este entorno resultó ser **`parentbotid`** (en
minúsculas), y puede variar entre versiones.

**Solución**: el CLI ya no lo asume. Lo consulta en los metadatos y lo cachea:

```
GET /EntityDefinitions(LogicalName='botcomponent')/ManyToOneRelationships
    ?$select=ReferencingAttribute,ReferencedEntity,ReferencingEntityNavigationPropertyName
```

## 4. `push-topics` → `UnicodeDecodeError: 'charmap' codec can't decode byte 0x8f`

**Causa**: en Windows, `Path.read_text()` usa **cp1252** por defecto y falla
con los emoji de los tópicos (⚠️, 📎).

**Solución**: `encoding="utf-8"` explícito en toda la E/S de archivos.

## 5. `publish` → 409 Conflict / `ExternalServiceException`

**Causa**: se intentó publicar un agente recién creado y **sin contenido**.

**Solución**: ejecutar `push-topics` antes de `publish`. Al cargar los tópicos,
Dataverse además aprovisiona los ~15 tópicos de sistema (Saludo, Despedida,
Al producirse un error, etc.) y la publicación funciona.

Si el 409 persiste: esperar 1-2 minutos tras crear el agente (el
aprovisionamiento es asíncrono) o publicar una primera vez desde la interfaz
de Copilot Studio.

## Nota sobre el entorno remoto de Claude

La sesión de Claude Code en la nube **no puede alcanzar `*.dynamics.com`**
(la política de red del entorno responde 403 al CONNECT). Por eso los
comandos de `csctl.py` se ejecutan desde la máquina del usuario. Claude
mantiene el código; el usuario ejecuta y devuelve la salida.
