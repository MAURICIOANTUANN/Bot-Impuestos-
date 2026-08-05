# El bot responde "Lo siento, no sé muy bien cómo ayudarle"

Ese mensaje es el tópico de sistema **Alternativa (Fallback)**. Se dispara
cuando **ningún tópico coincidió y la respuesta generativa no se activó**.

Si la orquestación generativa estuviera funcionando, el agente respondería
desde el conocimiento o diría explícitamente que ese tema no está cubierto.
Que caiga en el fallback es señal de configuración, no de contenido.

Revisa en este orden. Cada punto es una causa suficiente por sí sola.

---

## 1. ¿Está activada la orquestación generativa?

**Configuración → Generative AI** (o *IA generativa*). Debe estar en
**Generativa**, no en *Clásica*. Guarda y **vuelve a publicar**: los cambios
de configuración no aplican hasta publicar.

Esta es la causa más frecuente.

## 2. ¿Hay conocimiento cargado y terminó de indexarse?

**Conocimiento** → deben aparecer los archivos de `kb/`, y cada uno con
estado **Listo** (no *En proceso*). La indexación tarda algunos minutos
después de subir.

Un agente en modo generativo **sin conocimiento** cae en fallback ante
cualquier pregunta: no tiene de dónde responder.

## 3. ¿Está permitido usar el conocimiento en las respuestas?

En **Configuración → Generative AI**, además de activar la orquestación,
debe estar habilitado el uso de conocimiento para responder. Si activaste
"usar solo el conocimiento propio" **antes** de subir los archivos, el
agente queda sin ninguna fuente autorizada y responde con el fallback.

## 4. ¿Las funciones de IA están habilitadas en el entorno?

**Este punto es específico de tu caso.** El entorno está en la región de
Sudamérica (`crm2`). En varias regiones fuera de Estados Unidos, las
funciones generativas de Copilot Studio requieren que el administrador
habilite el **movimiento de datos entre regiones** en el Centro de
administración de Power Platform.

Si esa opción está desactivada, la orquestación generativa no funciona
aunque la configures en el agente, y el síntoma es exactamente este:
respuestas de fallback ante todo.

Cómo verificarlo: Centro de administración de Power Platform → el entorno →
configuración de características de IA generativa. Si aparece bloqueado o
pide consentimiento del administrador, ese es el bloqueo.

## 5. ¿Existe el tópico "Aumento conversacional"?

**Esta fue la causa real en este proyecto.**

Las respuestas generativas sobre el conocimiento no las ejecuta la
configuración por sí sola: las ejecuta un tópico de sistema llamado
**Aumento conversacional** (*Conversational boosting*). Si ese tópico no
existe, el agente puede tener la orquestación en "Generativa" y el
conocimiento en estado "Listo", y aun así **nada consulta esa base**: toda
consulta sin tópico coincidente cae al Fallback.

Un agente creado desde la **Web API** no recibe ese tópico. La interfaz de
Copilot Studio sí lo provisiona al crear un agente.

Cómo verificarlo:

```powershell
python csctl.py list-topics
```

Si en la lista aparecen "Saludo", "Despedida", "Alternativa", "Lección 1/2/3"
pero **no** aparece "Aumento conversacional", ese es el problema.

### Solución A — recrear el agente desde la interfaz (recomendada)

1. En https://copilotstudio.microsoft.com, **Crear → Nuevo agente**, con el
   mismo nombre e idioma que `agent/agent.yaml`.
2. Copia el `botid` nuevo desde la URL o con `python csctl.py list-agents`.
3. Carga el contenido con el CLI apuntando al agente nuevo:

```powershell
python csctl.py push-topics --bot-id <NUEVO_BOTID>
python csctl.py publish --bot-id <NUEVO_BOTID>
```

4. Vuelve a subir los archivos de `kb/docx/` como conocimiento y activa la
   orquestación generativa.

El agente creado por la interfaz trae el juego completo de tópicos de
sistema. El CLI sigue sirviendo para todo lo demás: cargar contenido,
versionarlo y publicar.

### Solución B — agregar el nodo generativo al Fallback

Si prefieres no recrear el agente, se puede editar el tópico **Alternativa
(Fallback)** y agregarle un nodo de **respuestas generativas** que consulte
las fuentes de conocimiento. Se hace desde el editor de tópicos, agregando
un nodo de tipo *Crear respuestas generativas*.

Para prepararlo desde el repo, primero exporta el tópico actual:

```powershell
python csctl.py list-topics --dump
```

Eso deja el YAML de cada tópico en `dump/<botid>/`. El archivo
`...topic.Fallback.yaml` es el que hay que modificar.

## 6. ¿Publicaste después de cambiar la configuración?

El panel de pruebas usa la versión publicada. Tras cualquier cambio:

```powershell
python csctl.py publish
```

o el botón **Publicar** en la interfaz.

---

## Cómo confirmar que quedó resuelto

Prueba con estas tres preguntas, en este orden:

1. **"¿en qué me puedes ayudar?"**
   Debe enumerar las materias que cubre. Si responde el fallback, sigue mal
   configurado.

2. **"quiero traspasar inventario de una sociedad a otra, ¿qué documento
   emito?"**
   Debe explicar que hay transferencia de dominio, que corresponde factura
   más guía de despacho, y derivar por el tema de partes relacionadas.

3. **"me llegó una boleta de un proveedor, ¿puedo usar el IVA?"**
   Debe responder que la boleta no da derecho a crédito fiscal, aunque esa
   frase exacta no esté en la base.

Si la 1 funciona pero la 2 no, el problema es cobertura de conocimiento, no
configuración: falta material en `kb/`.

## Si el generativo no se puede habilitar

Si el administrador no autoriza las funciones generativas en el entorno, el
agente queda limitado al modo clásico por tópicos, con sus limitaciones de
redacción exacta. En ese escenario:

- Mantén los tópicos cargados (`faq_to_topics.py` + `push-topics`).
- Amplía las frases de activación de cada tópico con las variantes reales
  que aparezcan en el levantamiento.
- Asume que la cobertura será menor y que el volumen de derivaciones al
  equipo tributario será mayor.

Es una diferencia de producto relevante: conviene resolver la habilitación
antes de presentar el agente al equipo.
