# Calendario de cumplimiento tributario

Una sola fuente de verdad — `calendario/obligaciones.yaml` — alimentando tres
consumidores distintos. Nada de mantener el calendario en tres partes.

```
                          calendario/obligaciones.yaml
                          calendario/feriados.yaml
                                     │
                            build_calendario.py
                                     │
        ┌────────────────────────────┼────────────────────────────┐
        ▼                            ▼                            ▼
  planner.csv                calendario-tributario.ics    kb/08-calendario-…md
  → Power Automate           → Outlook / Google / celular  → responde el agente
  → tareas en Planner           (solo lectura)                "¿cuándo vence el F29?"
```

Por qué así: el vencimiento del F29 es el mismo dato para la tarea del analista,
para el calendario del gerente y para la respuesta del bot. Escrito una vez, no
se puede desincronizar.

## Uso

```bash
pip install -r requirements.txt
python build_calendario.py                 # año del YAML, los tres destinos
python build_calendario.py --anio 2027
python build_calendario.py --solo ics
```

## Estados: qué llega a dónde

Se usa la misma convención de `docs/plantilla-faq.csv`:

| Estado | Planner | .ics | Agente |
|---|---|---|---|
| `borrador` | Sí, con prefijo `[BORRADOR]` | Sí, con prefijo | **No** |
| `aprobada` | Sí | Sí | Sí |

El equipo puede operar el calendario mientras lo depura, sin que el bot repita
fechas sin visado. Cada obligación trae un campo `verificar` con lo puntual que
falta confirmar antes de pasarla a `aprobada`.

**Hoy las 19 obligaciones están en `borrador`.** Fueron redactadas desde
normativa pública y fuentes secundarias, no están visadas.

## Orden sugerido para depurar

1. **`perfil`** (arriba del YAML). Es lo que enciende y apaga obligaciones
   completas: régimen de renta, si hay estación de servicio, tarjeta propia,
   cambio de sujeto, número de locales. Diez minutos aquí evitan depurar
   obligaciones que no aplican.
2. **Las tres críticas del mes**: `f29-iva`, `f29-cambio-sujeto`, `f50-adicional`.
3. **Las fechas que el SII fija por resolución cada año**: `dj-marzo` y
   `dj-junio`. Están cargadas con las fechas del AT 2026 encontradas en fuentes
   secundarias y **hay que reemplazarlas contra la resolución oficial**, además
   de agregar las DJ del grupo que apliquen a la compañía y que no están.
4. **Las de evento** (`aviso-destruccion-mermas`, `f3239-modificaciones`): sus
   plazos son los menos verificados de todo el archivo.
5. **Las rutinas** diarias y semanales: ajustar día, hora y responsable a cómo
   trabaja el equipo hoy. Es lo que define si el calendario se adopta o no.

## Mantención anual (noviembre)

1. Agregar el año siguiente a `calendario/feriados.yaml` (los feriados variables
   se escriben a mano: Semana Santa, solsticio de junio, feriados trasladables).
2. Reemplazar las fechas de `dj-marzo` y `dj-junio` con la resolución del nuevo
   año tributario.
3. Actualizar `periodo_vigencia` y correr `build_calendario.py`.
4. Revisar tasas que cambian por gradualidad legal (retención de honorarios).

## Cómo se carga en Planner

Hay dos caminos. El CLI es el rápido para partir; Power Automate es el que deja
el proceso andando solo.

### Camino A — `plannerctl.py` (carga inicial, desde el computador del analista)

```bash
pip install -r requirements.txt
python build_calendario.py

python plannerctl.py login                            # device code, sin app de Azure
# el id del plan se copia de la URL de Planner en el navegador
# (…/planner/plan/AAAAA…  ← eso es el id), o con:
python plannerctl.py plans --con-grupos                # opcional
python plannerctl.py init-plan --plan-id XXX          # crea los 6 buckets y las etiquetas
python plannerctl.py push --plan-id XXX --dry-run     # revisa qué se va a crear
python plannerctl.py push --plan-id XXX --limite 5    # prueba con 5 tareas
python plannerctl.py push --plan-id XXX               # carga completa
python plannerctl.py push-recurrentes --plan-id XXX   # rutinas y obligaciones de evento
```

Usa el client id público de Microsoft (*Microsoft Graph Command Line Tools*),
igual que `csctl.py` con Dataverse: **no requiere suscripción de Azure ni
registrar una app**. Los permisos son delegados —el CLI no puede hacer nada que
el usuario no pueda hacer a mano en Planner.

Los scopes por defecto son `Tasks.ReadWrite` y `User.Read`: **los dos los
consiente el propio usuario**, sin aprobación de administrador. El comando
`plans` es la excepción (recorre los grupos del usuario y necesita
`GroupMember.Read.All`, que suele requerir consentimiento de administrador); por
eso es opcional y el id del plan se puede sacar de la URL del navegador.

Detalles que conviene saber:

- **Es idempotente por título**: vuelve a correrlo y omite lo que ya existe.
  Así se re-genera el año sin duplicar.
- **Asignación por rol**: se resuelve con `calendario/asignaciones.yaml`
  (rol → correo). Sin ese archivo las tareas se crean sin asignar.
- **Recurrencia**: Graph v1.0 no expone el campo `recurrence` de Planner. Las
  rutinas se crean como tareas normales con su periodicidad en la descripción, y
  hay que marcarles **Repetir** una vez en la interfaz. Son 16 tareas, una sola vez.
- **Checklist**: Planner admite 20 ítems por tarea; el CLI avisa y trunca si
  alguna obligación se pasa (hoy la más larga tiene 13).
- **Requisito de red**: el equipo desde donde se corre necesita alcanzar
  `graph.microsoft.com`. En entornos con egreso restringido esto falla; ahí
  corresponde el camino B.
- **Acceso Condicional**: el login usa el navegador por defecto, porque el flujo
  de código de dispositivo suele estar bloqueado por política del tenant. Si
  aparece *"No tiene permiso para acceder a este recurso"*, ver
  [acceso-condicional.md](acceso-condicional.md).

### Camino B — Power Automate (cuando Graph está cerrado)

**Este es el camino que no depende de TI.** El conector de Planner corre dentro
de Power Platform, que en un tenant con Power Platform desplegado **ya está
consentido**: no requiere app registration, ni consentimiento de administrador,
ni alcanzar `graph.microsoft.com` desde tu equipo.

Es el mismo motivo por el que `csctl.py` sí pudo conectarse a Dataverse mientras
`plannerctl.py` choca contra el consentimiento: Dataverse vive en la superficie
aprobada, Graph no.

Insumo: **`calendario/out/planner.xlsx`**, que trae los mismos datos del CSV pero
como *tabla de Excel con nombre* (`Calendario`). Power Automate la lee nativamente,
sin tener que parsear texto.

#### Preparación (una vez)

1. Sube `planner.xlsx` a la biblioteca de documentos del equipo en SharePoint o
   a tu OneDrive corporativo.
2. En Planner, crea los **6 buckets a mano** (son dos minutos y evita un flujo
   entero): `IVA y F29`, `Renta y DDJJ`, `DTE y operación diaria`,
   `Locales y territorial`, `Revisión y firma`, `Contabilidad`.

> **El detalle campo por campo, con todas las expresiones, está en
> [flujo-power-automate.md](flujo-power-automate.md).** Lo que sigue es el resumen.

#### Flujo 1 — cargar el calendario

En [make.powerautomate.com](https://make.powerautomate.com) → *Crear* →
*Flujo instantáneo* → *Desencadenar manualmente*.

1. **Excel Online (Business) → Enumerar filas presentes en una tabla.**
   Ubicación, biblioteca, el archivo `planner.xlsx`, tabla `Calendario`.
   **Importante:** en *Configuración* de esta acción, activa **Paginación** y
   sube el umbral a 1000. Sin eso solo lee las primeras 256 filas y son 172… hoy;
   al agregar obligaciones se pasa y falla en silencio.
2. **Aplicar a cada uno**, sobre `value`.
   En *Configuración* de esta acción, pon **Control de simultaneidad = 1**: el
   conector de Planner hace throttling agresivo y en paralelo se cae.
3. Dentro del bucle, **Condición**: `recurrencia` *es igual a* (vacío).
   - **Rama Sí** (tareas con fecha) → *Planner → Crear una tarea*.
   - **Rama No** (rutinas y obligaciones de evento) → misma acción, sin fecha.
4. En *Crear una tarea*: Id. de grupo y Id. de plan del desplegable; Título =
   `tarea`; Fecha de vencimiento = `vencimiento`.
   El **depósito** pide un id, no un nombre: usa un **Switch** sobre `bucket` con
   los 6 casos y elige el depósito del desplegable en cada uno. Es feo pero se
   arma una vez y no falla.
5. **Planner → Actualizar detalles de la tarea**: Descripción = `notas`, y la
   lista de comprobación desde `checklist` (viene separada por ` | `: usa
   `split(item()?['checklist'], ' | ')`).

#### Flujo 2 — alertas (diario)

*Periodicidad* diaria → *Planner → Enumerar tareas* del plan → *Filtrar matriz*
por tareas no completadas con vencimiento dentro de los próximos días →
*Publicar mensaje en un chat o canal* de Teams.

#### Las rutinas periódicas

Igual que con el CLI: se crean como tareas normales y hay que marcarles
**Repetir** una vez en la interfaz de Planner. Son 16.

---

### Detalle de las columnas

`calendario/out/planner.csv` (y su gemelo `.xlsx`) tienen estas columnas:

`tarea`, `bucket`, `rol_responsable`, `rol_revisor`, `inicio`, `vencimiento`,
`recurrencia`, `prioridad`, `etiquetas`, `checklist`, `notas`, `estado`.

Las filas con `recurrencia` son las rutinas y las obligaciones de evento: no
tienen fecha, y su periodicidad va escrita en esa columna.

Los responsables se expresan como **rol**, no como persona. El mapeo rol →
persona se hace en el flujo de Power Automate, para que una licencia médica o un
cambio de equipo no obligue a tocar el repositorio.

## Cómo se conecta con Outlook

`calendario/out/calendario-tributario.ics` se publica en una biblioteca de
SharePoint del equipo y se suscribe desde Outlook (*Agregar calendario → Suscribirse
desde Internet*). Es de **solo lectura**: nadie edita fechas ahí. Cada evento trae
alarmas según `alerta_dias_antes` y el checklist en la descripción.

## Cómo se conecta con el agente

`build_calendario.py --solo kb` escribe `kb/08-calendario-vencimientos.md`, que
se carga como fuente de conocimiento junto al resto de `kb/` (ver
[docs/conocimiento.md](conocimiento.md)). Mientras no haya obligaciones
aprobadas, el archivo instruye explícitamente al agente a derivar las consultas
de fechas al equipo tributario.

## Advertencia

Este calendario es una herramienta de gestión interna. No reemplaza la revisión
del especialista tributario ni la verificación contra las resoluciones vigentes
del SII, que cambian todos los años.
