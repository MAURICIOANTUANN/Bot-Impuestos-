# De tópicos rígidos a respuestas generativas

## El problema

Un tópico de Copilot Studio se activa por **coincidencia con sus frases de
activación**. Si el usuario redacta la pregunta de otra forma, no hay match y
el agente no responde. Por eso un agente hecho solo de tópicos se siente
"tonto": no razona, reconoce.

## La solución

Mover el contenido de **tópicos** a **fuentes de conocimiento**, y activar la
**orquestación generativa**. Con eso el modelo:

- entiende la consulta aunque esté redactada de otra forma;
- combina varios criterios para responder un caso concreto;
- pregunta lo que le falta antes de concluir;
- deriva cuando el tema no está en su base.

Los tópicos siguen siendo útiles, pero solo para lo que debe ser
**determinista** (la derivación al equipo humano), no para el contenido.

---

## Paso 1 — Activar la orquestación generativa

1. Abre el agente en https://copilotstudio.microsoft.com
2. **Configuración** → **Generative AI** (Orquestación / IA generativa).
3. Selecciona **Generativa** en lugar de "Clásica".
4. En **Instrucciones**, pega el campo `instructions` de `agent/agent.yaml`.
5. Guarda.

## Paso 2 — Cargar la base de conocimiento

Los ocho archivos de `kb/` son la base del agente. Genéralos con:

```powershell
python build_kb.py
```

Luego, en el agente: **Conocimiento** → **Agregar conocimiento** → **Archivos**,
y sube:

| Archivo | Qué aporta |
|---|---|
| `kb/00-capacidades.md` | Qué puede responder, para contestar "¿en qué me ayudas?" |
| `kb/01-criterios-tributarios.md` | Los 22 criterios aprobados, con su norma de respaldo |
| `kb/02-checklist-factura.md` | Reglas para evaluar una factura descrita por el usuario |
| `kb/03-alcance-y-derivacion.md` | Qué responde, qué deriva, y los temas sin criterio aprobado |
| `kb/04-documentos-tributarios.md` | Qué documento emitir en cada operación y por qué |
| `kb/05-casos-frecuentes.md` | Casos reales resueltos, como ejemplos de razonamiento |
| `kb/06-lenguaje-del-negocio.md` | Traduce cómo habla la gente del negocio al concepto tributario |
| `kb/07-calificadores.md` | Árboles de decisión: 3-5 preguntas cerradas → determinación |

`00`, `01` y `03` se generan desde la planilla. `02`, `04`, `05`, `06` y `07` se
mantienen a mano y son los que dan **cobertura para preguntas abiertas**: sin
ellos el agente solo sabe responder las 22 preguntas de la FAQ.

> Si el agente responde "Lo siento, no sé muy bien cómo ayudarle", la causa
> casi siempre es de configuración, no de contenido. Diagnóstico en
> [diagnostico-generativo.md](diagnostico-generativo.md).

> **Sube los `.docx` de `kb/docx/`, no los `.md`.** Copilot Studio no
> siempre acepta Markdown como fuente de conocimiento, y un archivo
> rechazado o sin indexar deja al agente sin base: el síntoma es que
> responde el fallback ante todo. `build_kb.py` genera ambas versiones con
> el mismo contenido; los `.md` son la fuente editable y versionada.

## Paso 3 — Ajustar el comportamiento

En **Configuración → Generative AI**:

- **Usar solo el conocimiento propio**: activado. Evita que el agente responda
  con conocimiento general del modelo, que es exactamente lo que no queremos
  en materia tributaria.
- **Moderación de contenido**: en el nivel más alto. Reduce respuestas
  especulativas.

## Paso 4 — Reducir los tópicos rígidos

Con el conocimiento cargado, los 22 tópicos generados desde la FAQ pasan a ser
redundantes y pueden competir con la respuesta generativa. Para retirarlos
dejando solo la derivación:

```powershell
python csctl.py push-topics --prune
```

(previo vaciado de `agent/topics/`, ver README). Los tópicos de sistema del
agente no se tocan.

---

## Conectar las circulares y oficios del SII

Hay tres caminos, de menor a mayor esfuerzo:

### A. Sitio público del SII como fuente (el más rápido)

En **Conocimiento** → **Agregar conocimiento** → **Sitio web público**, agrega
las secciones de normativa del SII (circulares, resoluciones, jurisprudencia
administrativa).

- **Ventaja**: se mantiene sola, sin descargar nada.
- **Límite importante**: la indexación de sitios públicos se apoya en un
  índice de búsqueda web, así que **no garantiza cobertura completa ni
  inmediata** de cada oficio. Sirve para orientar y citar, no para afirmar
  con certeza que una circular dice algo.
- Por eso las instrucciones del agente le prohíben inventar números de
  circular u oficio: si no lo tiene confirmado, deriva.

### B. SharePoint curado (el recomendado para producción)

1. Crear un sitio SharePoint **solo con normativa**: circulares, resoluciones y
   oficios en PDF, más los procedimientos internos aprobados.
2. Conectarlo como fuente de conocimiento del agente.

Tu levantamiento ya advierte por qué esto importa: indexar carpetas
operativas expone planillas con datos sensibles. Un sitio curado evita ese
riesgo y da control sobre qué versión de cada documento responde el agente.

### C. Azure AI Search (máximo control)

Descargar el corpus de circulares y oficios, indexarlo en Azure AI Search y
conectarlo al agente. Da búsqueda semántica sobre el texto completo, citas
exactas y control de versiones. Requiere suscripción de Azure e infraestructura,
por lo que corresponde a una ola posterior.

### Recomendación

Ola 1: **A** (sitio del SII) sumado a los archivos de `kb/`, que son la fuente
autorizada. Ola 2: migrar a **B** cuando exista el sitio SharePoint curado.

---

## Sobre analizar una factura adjunta

Que el usuario **suba** una factura y el agente la lea es un paso adicional:
el agente no interpreta un PDF o una imagen adjunta por sí solo.

- **Hoy, sin desarrollo**: el usuario describe la factura y el agente la evalúa
  con `kb/02-checklist-factura.md`, preguntando los datos que falten. Esto ya
  funciona y cubre la mayoría de los casos.
- **Con desarrollo**: un flujo de Power Automate con AI Builder o Azure
  Document Intelligence extrae los campos del documento (RUT, folio, fecha,
  neto, IVA, total) y se los entrega al agente, que aplica el mismo checklist.

La segunda opción es un proyecto en sí mismo. Conviene medir primero cuántas
consultas reales lo necesitan antes de construirlo.
