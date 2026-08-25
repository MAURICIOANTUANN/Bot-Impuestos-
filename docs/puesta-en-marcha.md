# Puesta en marcha desde cero

Guía completa del calendario de cumplimiento: de un equipo sin nada instalado a
un calendario operando. Cinco fases. Las fases 0 a 2 se hacen en una mañana; la
fase 3 es la que toma semanas y es la que decide si esto sirve.

Todo se ejecuta **en tu equipo con la red corporativa**, no desde la sesión de
Claude: la red del entorno remoto bloquea `graph.microsoft.com` y `*.dynamics.com`.

---

## Fase 0 — Preparar el equipo (una vez)

### 0.1 Python

```powershell
python --version
```

- Responde `Python 3.x.x` → listo.
- Se abre la Microsoft Store, o dice que no se reconoce el comando → instala
  desde [python.org](https://www.python.org/downloads/) marcando
  **"Add Python to PATH"** en la primera pantalla. Cierra PowerShell y ábrelo
  de nuevo.

### 0.2 Git

```powershell
git --version
```

Si falta: [git-scm.com/download/win](https://git-scm.com/download/win), todo por
defecto.

### 0.3 PowerShell normal, no como administrador

Abre PowerShell desde el menú Inicio **sin** "Ejecutar como administrador". Como
administrador el prompt parte en `C:\Windows\System32`, que es carpeta de sistema
y no te deja escribir ahí.

---

## Fase 1 — Bajar el proyecto y generar el calendario (10 min)

```powershell
cd $HOME\Documents
git clone https://github.com/MAURICIOANTUANN/Bot-Impuestos-.git
cd Bot-Impuestos-
git checkout claude/tax-tasks-calendar-tool-bizfvb
python -m pip install -r requirements.txt
python build_calendario.py
```

**Si ya tenías el repo clonado**, no lo clones de nuevo:

```powershell
cd $HOME\Documents\Bot-Impuestos-
git checkout claude/tax-tasks-calendar-tool-bizfvb
git pull
python -m pip install -r requirements.txt
python build_calendario.py
```

`git pull` es obligatorio: sin él trabajas con una versión vieja del código.

Debe imprimir:

```
Calendario tributario 2026 — rubro supermercados-retail
  calendario\out\planner.csv: 172 tareas
  calendario\out\planner.xlsx: 172 filas (tabla 'Calendario' para Power Automate)
  calendario\out\calendario-tributario.ics: 85 eventos
  kb\08-calendario-vencimientos.md: 0 obligaciones aprobadas
```

Las tres primeras líneas son los tres consumidores. La cuarta dice 0 porque nada
está visado todavía: es correcto, y es la protección de la fase 4.

---

## Fase 2 — Poner el calendario a la vista

### 2.1 El calendario en Outlook (15 min, funciona hoy)

Es lo primero porque **no depende de ninguna autorización**.

1. Sube `calendario\out\calendario-tributario.ics` a la biblioteca de documentos
   del equipo en SharePoint o Teams.
2. Copia el vínculo directo del archivo.
3. En Outlook: **Agregar calendario → Suscribirse desde Internet**, pega el
   vínculo, nómbralo *Calendario Tributario*.
4. Que cada persona del equipo haga lo mismo.

Es de solo lectura: nadie edita fechas ahí. Cada evento trae sus alarmas y el
checklist en la descripción. Al regenerar el año, se reemplaza el archivo y
todos ven lo nuevo.

### 2.2 Las tareas en Planner

Primero crea el plan:

1. En Teams, en el equipo del área: pestaña **+** → **Tasks by Planner** →
   *Crear un plan nuevo* → **Calendario Tributario 2026**.
2. Ábrelo en el navegador y copia el **id del plan desde la URL**:
   `…/Home/PlanViews/AAAAbbbbCCCC1234…` ← eso es el id.
3. Crea a mano los 6 buckets: `IVA y F29`, `Renta y DDJJ`,
   `DTE y operación diaria`, `Locales y territorial`, `Revisión y firma`,
   `Contabilidad`.

Ahora hay dos caminos para cargar las tareas. **Prueba el A; si tu tenant lo
bloquea, el B siempre funciona.**

#### Camino A — el CLI (5 min, si el tenant lo permite)

```powershell
python plannerctl.py login
python plannerctl.py push --plan-id TU_ID --dry-run    # revisa sin crear nada
python plannerctl.py init-plan --plan-id TU_ID
python plannerctl.py push --plan-id TU_ID --limite 5   # prueba con 5
python plannerctl.py push --plan-id TU_ID              # carga completa
python plannerctl.py push-recurrentes --plan-id TU_ID
```

Si en el login sale **"Se necesita la aprobación del administrador"**, este
camino está cerrado para ti: el tenant tiene deshabilitado el consentimiento de
usuario. Ver [acceso-condicional.md](acceso-condicional.md). Pasa al camino B.

#### Camino B — Power Automate (1-2 horas, no depende de nadie)

El conector de Planner corre dentro de Power Platform, que en tu tenant ya está
aprobado. Paso a paso en
[calendario-cumplimiento.md](calendario-cumplimiento.md), sección *Camino B*.
Resumen:

1. Sube `calendario\out\planner.xlsx` a SharePoint.
2. [make.powerautomate.com](https://make.powerautomate.com) → *Crear* →
   *Flujo instantáneo* → *Desencadenar manualmente*.
3. *Excel Online (Business) → Enumerar filas presentes en una tabla*, tabla
   `Calendario`. **Activa Paginación y súbela a 1000.**
4. *Aplicar a cada uno* sobre `value`, con **simultaneidad = 1**.
5. *Planner → Crear una tarea*, y luego *Actualizar detalles de la tarea* para
   descripción y checklist.

### 2.3 Marcar las tareas recurrentes

Con cualquiera de los dos caminos: abre las **16 tareas sin fecha** y márcales
**Repetir** con la periodicidad que dice su descripción. Es una vez y quedan
regenerándose solas para siempre.

---

## Fase 3 — Depurar el contenido (semanas, con el especialista)

**Nada de lo cargado está visado.** Esta es la fase que decide si el calendario
sirve o es sólo una lista ordenada de fechas inventadas.

Se edita un solo archivo: `calendario\obligaciones.yaml`.

### 3.1 El perfil, primero

Arriba del archivo, el bloque `perfil`. Diez minutos acá evitan depurar
obligaciones que no aplican: régimen de renta, si hay estación de servicio,
tarjeta propia, cambio de sujeto, ventas exentas, número de locales.

### 3.2 Luego, en este orden

| # | Qué | Por qué primero |
|---|---|---|
| 1 | `dj-marzo`, `dj-junio` | Fechas de fuentes secundarias, cambian cada año por resolución del SII, y faltan las DJ que apliquen a la compañía |
| 2 | Plazos de evento: `aviso-destruccion-mermas`, `f3239-modificaciones` | Lo menos verificado del archivo |
| 3 | `f29-iva`, `f29-cambio-sujeto`, `f50-adicional` | Donde está el riesgo real de plata |
| 4 | Las 12 rutinas | Día, hora y responsable reales: de esto depende que se adopte |

Cada obligación trae un campo `verificar` con lo puntual que falta confirmar.

### 3.3 Al visar cada una

Cambia `estado: borrador` → `estado: aprobada`. Desaparece el prefijo
`[BORRADOR]` y la obligación pasa a estar disponible para el agente.

### 3.4 Responsables

Completa `calendario\asignaciones.yaml` con los correos reales de cada rol.

### 3.5 Al terminar una tanda

```powershell
python build_calendario.py
```

Y vuelves a cargar: el CLI es idempotente (no duplica lo que ya existe); con
Power Automate, re-subes el `.xlsx` y corres el flujo.

---

## Fase 4 — Conectar el bot (cuando haya obligaciones aprobadas)

```powershell
python build_calendario.py --solo kb
```

Genera `kb\08-calendario-vencimientos.md` **solo con lo aprobado**. Se sube como
fuente de conocimiento junto al resto de `kb\` — ver [conocimiento.md](conocimiento.md).

Recién ahí el agente responde "¿cuándo vence el F29?" con fechas visadas.
Mientras el archivo esté vacío, instruye explícitamente al agente a derivar esas
consultas al equipo tributario. Esa es la protección: **no puede haber una fecha
en boca del bot que el especialista no haya visado.**

---

## Mantención anual (noviembre)

1. Agregar los feriados del año siguiente a `calendario\feriados.yaml`.
2. Reemplazar las fechas de `dj-marzo` y `dj-junio` con la resolución del nuevo
   año tributario.
3. Actualizar `periodo_vigencia` en `obligaciones.yaml`.
4. `python build_calendario.py` y volver a cargar.

---

## Errores frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `could not create work tree dir: Permission denied` | Estás en `C:\Windows\System32` | `cd $HOME\Documents` |
| `destination path already exists` | Ya lo clonaste | No clones: `cd` a la carpeta y `git pull` |
| `pathspec ... did not match any file(s)` | Repo viejo, o carpeta equivocada | `git fetch origin` y luego el `checkout` |
| `error: unrecognized arguments` | Código desactualizado | `git pull` |
| "No tiene permiso para acceder a este recurso" | Acceso Condicional bloquea device code | Ya está resuelto: el login usa navegador |
| "Se necesita la aprobación del administrador" | Consentimiento de usuario deshabilitado | Camino B (Power Automate) |
| El flujo solo carga 256 tareas | Paginación de Excel apagada | Activarla y subirla a 1000 |
| El flujo falla a la mitad | Throttling de Planner | Simultaneidad = 1 en el bucle |
