# Flujo de Power Automate, campo por campo

Cómo cargar `calendario/out/planner.xlsx` en Planner sin CLI, sin app
registration y sin consentimiento de administrador.

Los nombres de acciones van en inglés y español: la interfaz cambia según el
idioma de la cuenta.

---

## Parte 1 — Qué preparar en Planner (antes del flujo)

### 1.1 El plan

En Teams, en el canal del área tributaria: **+** → **Tasks by Planner** →
*Crear un plan nuevo* → **Calendario Tributario 2026**.

### 1.2 Los 6 buckets, con estos nombres exactos

El flujo los busca por nombre; una tilde o un espacio de más y la tarea queda sin
bucket:

```
IVA y F29
Renta y DDJJ
DTE y operación diaria
Locales y territorial
Revisión y firma
Contabilidad
```

Salen de `calendario/obligaciones.yaml`, bloque `roles`. Si cambias uno ahí,
cámbialo también en Planner.

### 1.3 Los dos identificadores

- **Id. de grupo**: el del equipo de Teams dueño del plan.
- **Id. de plan**: está en la URL al abrir el plan en el navegador —
  `…/Home/PlanViews/AAAAbbbbCCCC…` ← eso.

En el conector los dos aparecen como desplegable: **elígelos de la lista**, no
los pegues a mano.

---

## Parte 2 — El flujo, acción por acción

[make.powerautomate.com](https://make.powerautomate.com) → *Crear* →
*Flujo instantáneo* → *Desencadenar manualmente este flujo*.

Estructura final — **un solo bucle, sin anidar**:

```
Manually trigger a flow
List rows present in a table          ← Excel
List buckets                          ← Planner (FUERA del bucle)
Apply to each        (sobre value)
├─ Filter array                       ← encuentra el id del bucket por nombre
├─ Select                             ← arma el checklist
├─ Create a task
└─ Update task details
```

> Si aparece un `For each` **dentro** de `Apply to each`, sobra: Power Automate
> lo agrega solo cuando un campo toma dinámica de otra colección. Bórralo y usa
> las expresiones de más abajo, que referencian el bucle explícitamente.

---

### Acción 1 — `List rows present in a table` (Enumerar filas presentes en una tabla)

Conector: **Excel Online (Business)**.

| Campo | Valor |
|---|---|
| Ubicación | El sitio de SharePoint donde subiste el archivo |
| Biblioteca de documentos | `Documentos` (o la que uses) |
| Archivo | `planner.xlsx` |
| Tabla | `Calendario` |

**Obligatorio:** en los **…** de la acción → *Configuración* → **Paginación =
Activada**, **Umbral = 1000**.

Sin esto lee solo las primeras 256 filas. Son 172 hoy: funciona, y el día que
agregues obligaciones deja de cargarlas **sin dar ningún error**.

---

### Acción 2 — `List buckets` (Enumerar depósitos)

Conector: **Planner**. Va **fuera** del bucle: los buckets son 6 y no cambian.

| Campo | Valor |
|---|---|
| Id. de grupo | Del desplegable |
| Id. de plan | Del desplegable |

---

### Acción 3 — `Apply to each` (Aplicar a cada uno)

| Campo | Valor |
|---|---|
| Salida de pasos anteriores | `value` (de *List rows*) |

**Obligatorio:** en *Configuración* de esta acción → **Control de simultaneidad =
Activado**, **Grado de paralelismo = 1**.

El conector de Planner hace throttling agresivo: en paralelo el flujo se cae a
la mitad, con la mitad de las tareas creadas.

---

### Acción 4 — `Filter array` (Filtrar matriz)

Dentro del bucle. Traduce el **nombre** del bucket al **id** que pide Planner.

| Campo | Valor |
|---|---|
| Desde | `body('List_buckets')?['value']` |
| Condición (izquierda) | `item()?['name']` |
| Operador | es igual a |
| Condición (derecha) | `items('Apply_to_each')?['bucket']` |

> En los nombres de acción dentro de expresiones, **los espacios van como
> guiones bajos** y las tildes se mantienen: `List_buckets`,
> `Enumerar_depósitos`, `Aplicar_a_cada_uno`.

---

### Acción 5 — `Select` (Seleccionar)

Dentro del bucle, antes de crear la tarea. Convierte el texto del checklist
(separado por ` | `) en la matriz que espera Planner.

| Campo | Valor |
|---|---|
| Desde | `if(empty(items('Apply_to_each')?['checklist']), json('[]'), split(items('Apply_to_each')?['checklist'], ' \| '))` |

En **Map**, cambia a **modo texto** y pega esto tal cual:

```json
{
  "id": "@{guid()}",
  "title": "@{item()}",
  "isChecked": false
}
```

**El `id` es obligatorio.** Sin él, `Update task details` falla con
`missing required property 'body/checklist/0/id'`. El conector exige un
identificador por ítem; `guid()` se evalúa una vez por elemento, así que cada
uno queda único. Verifica en la salida del `Select` que los `id` sean
distintos entre sí.

El modo texto además importa para el `isChecked`: escrito en la tabla se guarda
como el **texto** `"false"` y no como booleano.

**El detalle que rompe esto:** dentro de *Select*, `item()` ya no es la fila del
bucle sino el elemento del checklist. Por eso en *Desde* hay que escribir
`items('Apply_to_each')` explícito y no tomar la dinámica.

---

### Acción 6 — `Create a task` (Crear una tarea)

Conector: **Planner**.

| Campo | Valor |
|---|---|
| Id. de grupo | Del desplegable |
| Id. de plan | Del desplegable |
| Título | `items('Apply_to_each')?['tarea']` |
| Id. de depósito | *Escribir valor personalizado* → `first(body('Filter_array'))?['id']` |
| Fecha de inicio | `if(empty(items('Apply_to_each')?['inicio']), null, concat(items('Apply_to_each')?['inicio'], 'T12:00:00Z'))` |
| Fecha de vencimiento | `if(empty(items('Apply_to_each')?['vencimiento']), null, concat(items('Apply_to_each')?['vencimiento'], 'T12:00:00Z'))` |
| Asignado a | *(vacío por ahora)* |

**Por qué `T12:00:00Z`:** el archivo trae la fecha sin hora. Si se envía a
medianoche UTC, Chile (UTC-3/-4) la muestra **un día antes**. El mediodía UTC cae
a media mañana en Chile y se ve en el día correcto.

**Por qué el `if(empty(...))`:** las rutinas y las obligaciones de evento no
tienen fecha. Sin el `if`, el flujo falla en esas filas.

**Asignaciones:** déjalo vacío en la primera carga. El archivo trae *roles*
(`analista_iva`), no personas. Se asignan después en Planner, o se agrega un
*Switch* sobre `rol_responsable` cuando el equipo esté definido.

---

### Acción 7 — `Update task details` (Actualizar detalles de la tarea)

**No es `Update a task`.** Esa otra actualiza título, fechas y asignaciones; la
descripción y el checklist solo existen en *task details*.

| Campo | Valor |
|---|---|
| Id. de tarea | `Id` (dinámica de *Create a task*) |
| Descripción | `items('Apply_to_each')?['notas']` |
| Lista de comprobación | Cambiar a modo matriz → `body('Select')` |
| Tipo de vista previa | `checklist` |

Para pegar la matriz en *Lista de comprobación*: en el ícono de la esquina del
campo, cambia a **Entrada completa de matriz** y pon `body('Select')`.

---

## Flujo de limpieza (armarlo ahora, no después)

Este flujo **no es idempotente**: cada ejecución crea todo de nuevo. Y una
ejecución que falla a la mitad deja tareas a medio crear. Borrarlas a mano son
horas; con tres acciones son dos minutos:

1. *Desencadenar manualmente este flujo*
2. **Planner → Enumerar tareas** (Id. de grupo, Id. de plan)
3. **Aplicar a cada uno** sobre `value`, simultaneidad = 1 →
   **Planner → Eliminar una tarea**, Id. de tarea = `items('Apply_to_each')?['id']`

Guárdalo como *Calendario — limpiar plan*. Se usa en cada recarga y después de
cada prueba fallida.

---

## Parte 3 — Probar antes de soltarlo

**No corras las 172 de una.** Primero:

1. En *List rows*, agrega temporalmente el campo **Filtrar consulta**:
   `tarea eq '[BORRADOR] F29 — Declaración y pago de IVA — período enero 2026'`
   o más simple, **Recuento máximo = 3**.
2. Guarda y ejecuta.
3. Anda a Planner y revisa las 3 tareas: ¿bucket correcto? ¿fecha en el día
   correcto? ¿checklist con sus ítems? ¿descripción?
4. Borra esas 3 tareas, quita el límite y corre completo.

Toma ~15 minutos con la simultaneidad en 1. Es lo esperable.

---

## Parte 4 — Después de la carga

1. **Las 16 tareas sin fecha** (rutinas y obligaciones de evento): ábrelas y
   márcales **Repetir** con la periodicidad que dice su descripción. Una vez.
2. **Al regenerar el calendario**: vuelve a subir el `.xlsx` y corre el flujo de
   nuevo. Ojo: **este flujo no es idempotente** — crea todo otra vez. Para
   recargas parciales, filtra en *List rows* solo lo que cambió, o borra en
   Planner lo que vas a recargar.

---

## La regla que evita la mitad de los errores

**Dentro del bucle, no uses los tokens de contenido dinámico: escribe la
expresión a mano.**

Los tokens son los que crean bucles fantasma —Power Automate envuelve la acción
en un `For each` cuando cree que el campo viene de otra colección— y los que
hacen que `Current item` apunte a algo distinto de lo que uno espera, según en
qué acción se inserte.

Siempre: `items('Apply_to_each')?['nombre_de_la_columna']`

---

## Errores frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `For_each` falla con `'body/sensitivityLabelInfo' is of type Null` | El bucle fantasma quedó iterando la etiqueta de confidencialidad del archivo de Excel, que viene vacía | Borrar el `For each` interno y mover las acciones directo dentro de `Apply to each` |
| Se creó un `For each` dentro del `Apply to each` | Un campo tomó dinámica de otra colección | Bórralo y usa `items('Apply_to_each')?['campo']` |
| `Filter array` sale verde pero las tareas quedan sin bucket | El lado derecho quedó en `Current item` (el objeto completo) en vez del campo | Usar `items('Apply_to_each')?['bucket']` |
| Solo cargó 256 tareas | Paginación apagada | Activarla, umbral 1000 |
| Falla a media carga con error 429 | Throttling de Planner | Simultaneidad = 1 |
| Las tareas quedaron sin bucket | Nombre distinto entre Planner y el YAML | Compararlos carácter por carácter |
| Las fechas aparecen un día antes | Se envió medianoche UTC | Usar `T12:00:00Z` |
| Falla en las filas sin fecha | Falta el `if(empty(...))` | Agregarlo en ambas fechas |
| El checklist llega vacío | Se usó `Update a task` en vez de `Update task details` | Cambiar la acción |
| `missing required property 'body/checklist/0/id'` | Los ítems del checklist no traen `id` | Agregar `"id": "@{guid()}"` al Map del `Select` |
| El checklist quedó con un solo ítem | Los `id` salieron repetidos, o el `split` no encontró el separador | Revisar la salida del `Select`: ids distintos y separador ` \| ` con espacios |
| `InvalidTemplate` en *Select* | Se usó `item()` en *Desde* | Usar `items('Apply_to_each')` |
