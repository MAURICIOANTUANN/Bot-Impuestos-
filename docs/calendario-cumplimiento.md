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

### Camino B — Power Automate (operación permanente)

`calendario/out/planner.csv` lo lee un flujo. Dos flujos, ambos sin código y sin
licencia adicional:

**Flujo 1 — carga del calendario (una vez al año, o al re-generar).**
Recorre las filas con `vencimiento` y crea una tarea de Planner por fila:
título, bucket según `bucket`, fecha de inicio y de vencimiento, checklist desde
la columna `checklist` (separada por ` | `) y etiquetas desde `etiquetas`.
Las filas con `recurrencia` NO se cargan aquí: son las rutinas, y se crean **una
sola vez** en Planner como tareas periódicas nativas, que se regeneran solas.

**Flujo 2 — alertas (diario).**
Recorre las tareas no completadas cuyo vencimiento está dentro de los próximos
días y publica una tarjeta en el canal de Teams del equipo.

Columnas del CSV: `tarea`, `bucket`, `rol_responsable`, `rol_revisor`, `inicio`,
`vencimiento`, `recurrencia`, `prioridad`, `etiquetas`, `checklist`, `notas`,
`estado`.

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
