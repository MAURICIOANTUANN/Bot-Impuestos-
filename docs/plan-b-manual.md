# Plan B — crear el agente a mano en Copilot Studio

Si el CLI no puede autenticarse (restricciones del tenant), el agente se crea
igual desde la interfaz web. El contenido es el mismo que está versionado en
`agent/`.

## 1. Crear el agente

1. Entra a https://copilotstudio.microsoft.com con tu cuenta corporativa.
2. Selecciona el entorno **org47911704** (arriba a la derecha).
3. **Crear** → **Nuevo agente** → **Omitir para configurar** (evita el asistente
   generativo si prefieres control total).
4. Rellena con los valores de `agent/agent.yaml`:
   - **Nombre**: Asistente Tributario Corporativo
   - **Idioma**: el que corresponda a tu país
   - **Descripción** e **Instrucciones**: copia los campos `description` e
     `instructions` del mismo archivo.

## 2. Cargar los tópicos

Por cada archivo de `agent/topics/*.yaml`:

1. En el agente: **Temas** → **+ Agregar un tema** → **Desde cero**.
2. Ponle el `name` del archivo.
3. En **Frases desencadenadoras**, pega las líneas de `triggerQueries`.
4. Agrega un nodo **Enviar un mensaje** y pega el texto de `activity`.
5. Reemplaza los bloques `[COMPLETAR EN LEVANTAMIENTO]` con la respuesta
   oficial aprobada por el equipo.

> Atajo: el editor de temas tiene una vista **Código** (icono `</>` arriba a la
> derecha del lienzo). Ahí puedes pegar directamente el bloque `definition`
> completo del YAML, sin construir los nodos a mano.

## 3. Publicar y desplegar

1. **Publicar** (botón arriba a la derecha).
2. **Canales** → **Microsoft Teams** → activar, para que el equipo lo use
   desde Teams.
3. Comparte el agente con el grupo de usuarios piloto.

## 4. Mantener la sincronía con el repo

Si creas los temas a mano, mantén igualmente actualizado `docs/plantilla-faq.csv`
y `agent/topics/`: son la fuente de verdad versionada, la que permite auditar
qué responde el bot y quién aprobó cada respuesta.
