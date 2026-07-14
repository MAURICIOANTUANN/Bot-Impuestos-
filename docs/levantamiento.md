# Levantamiento inicial — Agente Tributario Corporativo

Objetivo: reunir en 1–2 semanas las 15–30 consultas más frecuentes del equipo
con sus **respuestas oficiales aprobadas**, para cargarlas al agente de
Copilot Studio. El entregable es la planilla `plantilla-faq.csv` completada.

---

## 1. Cómo obtener los datos (4 métodos, en orden de valor)

### A. Minería de canales existentes (el dato más objetivo)
Las preguntas reales ya están escritas en algún lado. Antes de preguntarle a
nadie, extrae 6–12 meses de historia de:

| Canal | Cómo extraer | Qué obtener |
|---|---|---|
| Buzón de correo del área tributaria | Exportar desde Outlook (archivo .pst o búsqueda por carpeta) | Asunto + primera línea de cada consulta |
| Tickets (ServiceNow, Jira, Freshdesk…) | Exportar a CSV filtrando por categoría/cola tributaria | Título, descripción, resolución, fecha |
| Canal de Teams del área | Revisar manualmente o exportar con Purview/eDiscovery | Preguntas repetidas |
| WhatsApp/consultas informales | Pedir a los analistas 10 ejemplos recientes cada uno | Preguntas literales |

Con el export puedo ayudarte: me pasas el CSV anonimizado y **yo clasifico y
cuento las categorías automáticamente** para armar el ranking de frecuencia.

### B. Encuesta corta al equipo consultante (Microsoft Forms, 5 min)
Enviar a todos los que hacen consultas (finanzas, compras, RRHH, comercial).
Preguntas sugeridas para el formulario:

1. ¿Qué consultas de impuestos hiciste en los últimos 3 meses? (texto libre, pedir literalidad)
2. ¿Con qué frecuencia consultas al equipo tributario? (semanal / mensual / trimestral / casi nunca)
3. ¿Dónde buscas la respuesta ANTES de preguntar? (intranet / correo antiguo / a un colega / no busco)
4. ¿Cuánto sueles esperar por una respuesta? (horas / 1 día / varios días)
5. ¿Qué respuesta te gustaría tener disponible al instante? (texto libre)
6. Área y país/entidad legal en que trabajas.

### C. Entrevistas con quienes responden hoy (30–45 min c/u, 3–5 personas)
El cuestionario detallado está en la sección 2. Grabar o tomar nota literal
de las preguntas frecuentes tal como las recibe cada analista.

### D. Taller de priorización (1 hora, al final)
Con el inventario consolidado, priorizar en una matriz:
- **Eje 1 — Frecuencia** (del ranking de A y B)
- **Eje 2 — Estabilidad/riesgo de la respuesta** (¿la respuesta es fija y
  segura, o depende del caso?)

Primera ola del bot = alta frecuencia + respuesta estable + bajo riesgo.

---

## 2. Cuestionario detallado

### Para el EQUIPO TRIBUTARIO (quienes responden)

**Inventario de consultas**
1. Dicta las 15–20 preguntas que más te repiten, con las palabras que usa la gente (no en lenguaje técnico).
2. ¿Cuántas consultas recibes por semana? ¿En qué canales?
3. ¿Qué meses o hitos concentran consultas? (cierres mensuales, declaración anual, operación renta, pago de dividendos…)
4. ¿Qué porcentaje de las consultas son "repetidas" vs casos únicos?

**Respuestas y fuentes de verdad**
5. Para cada pregunta frecuente: ¿cuál es la respuesta oficial exacta y dónde está documentada? (política interna, manual, circular, normativa, intranet)
6. ¿Hay respuestas que hoy NO están escritas en ningún lado? (esas hay que redactarlas durante el levantamiento)
7. ¿Quién es el dueño de cada respuesta y cada cuánto cambia? (tasas, fechas y topes cambian todos los años)

**Límites y escalamiento (crítico para un bot de impuestos)**
8. ¿Qué temas NUNCA debe responder el bot? (interpretación normativa, planificación tributaria, fiscalizaciones en curso, precios de transferencia, casos con montos altos…)
9. ¿Cuál es la regla de derivación? (ej.: "si involucra pagos al exterior → siempre humano")
10. ¿Qué canal oficial usará el bot para derivar y cuál es el SLA de respuesta?
11. ¿Qué disclaimer legal debe llevar cada respuesta? (validar con legal/compliance)

**Alcance**
12. ¿Qué países y entidades legales cubre? ¿Las respuestas difieren por entidad?
13. ¿En qué idioma(s) debe responder?

### Para los USUARIOS INTERNOS (quienes preguntan)
14. Cuéntame las últimas 3 consultas tributarias que hiciste, tal como las escribiste.
15. ¿Qué respuesta necesitas más rápido y por qué (qué proceso tuyo se bloquea esperando)?
16. ¿Dónde te gustaría usar el asistente? (Teams, intranet, otro)
17. ¿Qué formato de respuesta prefieres? (respuesta directa, paso a paso, enlace al documento)

### Contexto técnico y de sistemas
18. ¿Qué sistemas tocan estas consultas? (ERP, sistema de rendiciones, portal del organismo tributario)
19. ¿Existe SharePoint/intranet con la documentación tributaria? (se puede conectar como *fuente de conocimiento* del agente para respuestas generativas)
20. ¿Quién administra el tenant de Microsoft / Power Platform? (necesario para crear el agente y desplegarlo en Teams)

### Gobernanza y métricas de éxito
21. ¿Qué indicador definirá el éxito? (ej.: % de consultas resueltas sin humano, reducción de correos al buzón, tiempo de respuesta)
22. ¿Quién revisará las conversaciones del bot y con qué frecuencia para corregir respuestas?
23. ¿Proceso de actualización anual? (cada cambio normativo → quién actualiza el CSV → re-publicación)

---

## 3. Cómo registrar lo levantado

Completa `docs/plantilla-faq.csv`. Columnas:

| Columna | Qué poner |
|---|---|
| `id` | identificador corto (ej. `vencimiento-iva`) |
| `pregunta` | la pregunta principal, tal como la hace la gente |
| `variantes` | otras formas de preguntarla, separadas por `\|` |
| `respuesta_oficial` | respuesta aprobada por el equipo tributario |
| `fuente` | documento/enlace que la respalda |
| `dueno` | persona responsable de mantenerla vigente |
| `frecuencia_mensual` | estimado de veces que se pregunta al mes |
| `criticidad` | alta / media / baja |
| `requiere_escalamiento` | si/no — si el bot debe ofrecer derivar |
| `vigencia_revision` | fecha en que hay que revisarla |
| `estado` | `borrador` → `aprobada` (solo las aprobadas se cargan al bot) |

Cuando las filas estén en estado `aprobada`:

```bash
python faq_to_topics.py      # genera los tópicos YAML
python csctl.py push-topics  # los sube al agente
python csctl.py publish      # publica
```

## 4. Cronograma sugerido (2 semanas)

| Día | Actividad |
|---|---|
| 1–3 | Export de correos/tickets + envío de encuesta Forms |
| 4–6 | Clasificación y ranking (puedo automatizarlo con el export) |
| 5–8 | Entrevistas con el equipo tributario |
| 9 | Taller de priorización |
| 10–12 | Redacción y aprobación de respuestas oficiales en el CSV |
| 13–14 | Carga al agente, pruebas con 5 usuarios piloto y publicación |
