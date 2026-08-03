# Levantamiento inicial — Agente Tributario Corporativo
## Respuestas al cuestionario + definición del MVP publicable

**Alcance definido:** solo **consultas técnicas tributarias de carácter general** (normativa pública: DL 825, LIR, Código Tributario, resoluciones y circulares del SII).
**Exclusión explícita:** ningún dato confidencial. El agente no contiene ni expone: sociedades, RUT, montos, proveedores, clientes, cuentas contables, rutas de red, planillas internas, casos en fiscalización ni criterios de planificación.

---

## 1. Cómo obtener los datos — decisión para el MVP

| Método | Decisión para la ola 1 | Justificación |
|---|---|---|
| **A. Minería de canales** | **Se hace, pero solo para el ranking de frecuencia** — se extrae asunto/primera línea y se **anonimiza antes de clasificar** (sin RUT, montos ni nombres) | Es el dato más objetivo, pero la mina contiene información sensible; se usa para *contar temas*, no para redactar respuestas |
| **B. Encuesta Forms** | **Se envía** a las áreas consultantes con las 6 preguntas propuestas, agregando: *"no incluyas datos de operaciones específicas"* | Captura el lenguaje real del usuario, que es lo que alimenta la columna `variantes` |
| **C. Entrevistas** | **3 a 5 entrevistas de 30–45 min** con quienes responden hoy (IVA, Renta, Impuesto Adicional/F50, Activo Fijo) | Aquí se define la **respuesta oficial**, que es el cuello de botella real del proyecto |
| **D. Taller de priorización** | **1 hora al cierre**, matriz Frecuencia × Estabilidad de la respuesta | Define qué entra en la ola 1 |

**Regla de oro del MVP:** entra a la ola 1 solo lo que es **alta frecuencia + respuesta estable + bajo riesgo** = preguntas cuya respuesta está en la ley o en una instrucción del SII y no depende del caso.

---

## 2. Respuestas al cuestionario

### Para el equipo tributario (quienes responden)

**1. Las 15–30 preguntas que más se repiten**
Ya están cargadas en `plantilla-faq.csv` (34 filas), agrupadas en cinco bloques:
- **IVA / F29 (13):** vencimientos, plazo y requisitos del crédito fiscal, IVA no recuperable, acuse de recibo, notas de crédito, IVA a los servicios, remanente, postergación, documentos "No incluir" en el RCV, ILA, guías de despacho, folios/CAF.
- **Renta / RLI (9):** tasa IDPC, gastos rechazados, depreciación acelerada y DDAN, vida útil, corrección monetaria, registros RAI/DDAN/REX/SAC, pérdida tributaria, PPM y su suspensión.
- **Impuesto Adicional / F50 (7):** tasas por tipo de servicio, software estándar, royalties, intereses, respaldo de convenios, vencimiento, DJ anuales.
- **Cumplimiento general (4):** multas e intereses, prescripción, rectificatorias, retención de honorarios.
- **Gobierno del agente (1):** cuándo escalar.

**2. Volumen y canales**
A completar con la extracción del método A. Estructura sugerida de reporte: *consultas/semana* × *canal* (correo del buzón tributario, Teams, llamada) × *tema*. La sola cuantificación de correos del buzón ya entrega el 80% del ranking.

**3. Hitos que concentran consultas**
- Días 1 a 5 y 10 a 12 de cada mes: cierre contable, provisión y declaración de IVA/PPM.
- Semanal: ciclo de pagos al exterior (retenciones).
- Enero a marzo: Declaraciones Juradas.
- Abril: Operación Renta (F22).
- Cierre anual: activo fijo, corrección monetaria, capital propio tributario.
- Hitos normativos puntuales (ej. entrada en vigencia de nuevos requisitos de guías de despacho el **1 de noviembre de 2026**).

**4. Repetidas vs. únicas**
Hipótesis a validar: **60–70% repetidas** (plazos, tasas, procedimiento, "¿esto lleva IVA?", "¿cuánto retengo?") y 30–40% casos únicos. El agente ataca el primer grupo; el segundo se deriva.

**5. Respuesta oficial y dónde está documentada**
Cada fila del CSV trae la columna `fuente` con la norma o instrucción que la respalda (artículo del DL 825 / LIR / Código Tributario, circular o resolución del SII). Esa es la fuente de verdad pública, verificable y estable.

**6. Respuestas que hoy no están escritas**
Sí las hay, y son las 12 filas marcadas como `borrador`: notas de crédito, postergación de IVA, documentos "No incluir" del RCV, folios/CAF, PPUA, intereses al exterior, respaldo de convenios, vencimiento F50, DJ por pagos al exterior, rectificatorias, patente municipal y la política de escalamiento. **Redactarlas y aprobarlas es el trabajo real de los días 10 a 12 del cronograma.**

**7. Dueño y periodicidad de cambio**
Dueño por especialidad (IVA, Renta, Impuesto Adicional, Activo Fijo, Cumplimiento), no por persona nominada, para que el agente sobreviva a rotaciones. Todas las filas llevan `vigencia_revision`: **31-01-2027** como revisión anual estándar, y **31-12-2026** para las dos filas con vigencia normativa próxima.

**8. Temas que el bot NUNCA debe responder**
- Interpretación de normas sin respuesta oficial documentada.
- Planificación tributaria y reorganizaciones societarias.
- Precios de transferencia y operaciones con partes relacionadas.
- Fiscalizaciones, citaciones, notificaciones o requerimientos del SII en curso.
- Determinación concreta de un impuesto sobre datos reales de una operación.
- Cualquier consulta que requiera acceder a datos de sociedades, montos, contratos o proveedores.

**9. Regla de derivación (propuesta)**
> Deriva a humano si la consulta: (a) involucra un pago o remesa al exterior; (b) menciona una notificación, citación o fiscalización; (c) pide calcular o validar un monto real; (d) refiere a una operación con parte relacionada; (e) no tiene coincidencia con confianza suficiente en la base de FAQ. En todos estos casos el agente responde el marco general **y** ofrece derivar.

**10. Canal de derivación y SLA (propuesta a validar)**
Canal único: buzón del área tributaria (o formulario que genere ticket), con acuse automático. SLA sugerido: **24 h hábiles** para consultas estándar y **4 h hábiles** para bloqueos de pago o vencimiento del mismo día.

**11. Disclaimer legal (a validar con Legal/Compliance)**
> *"Respuesta referencial de uso interno, basada en normativa vigente a la fecha de última revisión. No constituye asesoría tributaria ni sustituye el análisis del caso concreto. Ante operaciones específicas, contacta a Impuestos Corporativo."*
Ya viene incorporado al final de cada `respuesta_oficial` del CSV.

**12. Países y entidades legales**
Ola 1: **solo Chile**, respuestas a nivel normativo general, **sin diferenciar por entidad legal** (esa diferenciación es precisamente lo que genera riesgo y confidencialidad). Regionalización a otros países en olas posteriores, con FAQ separadas por país.

**13. Idioma**
Español (Chile) en la ola 1. Inglés solo si se suma la audiencia regional o casa matriz.

### Para los usuarios internos (quienes preguntan)

**14–15.** Se levanta con la encuesta Forms; la expectativa es que las tres consultas más repetidas sean *"¿esta factura da derecho a crédito fiscal?"*, *"¿cuánto se retiene a este proveedor del exterior?"* y *"¿hasta cuándo tengo plazo?"*. El proceso que más se bloquea esperando respuesta es la **liberación de pagos** (facturas bloqueadas a la espera de calificación tributaria).

**16. Dónde usarlo:** Microsoft Teams como canal principal (el equipo ya trabaja ahí), con opción de publicarlo después en la intranet.

**17. Formato de respuesta:** respuesta directa en 3–5 líneas + norma de respaldo + botón de derivación. Nada de respuestas largas: la columna `respuesta_oficial` está redactada con ese formato.

### Contexto técnico y de sistemas

**18. Sistemas que tocan estas consultas:** ERP (SAP), software de cumplimiento de IVA, plataforma de emisión de DTE y portal del SII. **En el MVP el agente no se conecta a ninguno**: responde solo desde la base de FAQ. Sin integraciones, sin datos, sin riesgo.

**19. Fuente de conocimiento:** existe documentación tributaria en SharePoint. Recomendación: **no conectarla en la ola 1**. Un índice generativo sobre carpetas operativas expone planillas con datos sensibles. Primero se publica un sitio SharePoint curado, solo con documentos normativos y procedimientos aprobados, y recién ahí se conecta como fuente de conocimiento para respuestas generativas.

**20. Administración del tenant:** el despliegue en Teams y la publicación del agente requieren la aprobación del administrador de Power Platform / M365 y las licencias correspondientes de Copilot Studio. Este es el **primer bloqueo a destrabar**, en paralelo al levantamiento, porque no depende del contenido.

### Gobernanza y métricas

**21. Indicadores de éxito (propuesta)**
| Indicador | Meta ola 1 |
|---|---|
| Consultas resueltas sin intervención humana | ≥ 50% de las consultas del top 20 |
| Reducción de correos al buzón tributario | −25% en 3 meses |
| Tiempo de respuesta percibido | de horas/días a inmediato en consultas cubiertas |
| Tasa de derivación correcta | 100% de los temas de la lista de exclusión derivados |
| Cobertura | ≥ 80% de las consultas entrantes con una FAQ que matchea |

**22. Revisión de conversaciones:** revisión **quincenal** los dos primeros meses y luego **mensual**, a cargo del dueño de cada bloque temático. Se revisan: consultas sin match, respuestas con feedback negativo y derivaciones. Cada revisión produce filas nuevas o correcciones al CSV.

**23. Proceso de actualización:** cambio normativo → el dueño del bloque edita la fila y actualiza `vigencia_revision` → visado de la subgerencia → `estado = aprobada` → `faq_to_topics.py` → `push-topics` → `publish`. Revisión completa obligatoria en **enero de cada año** (tasas, topes y fechas cambian) y revisión inmediata ante cualquier circular o resolución que afecte una fila.

---

## 3. Estado de la planilla entregada

`plantilla-faq.csv` — **34 filas**:
- **22 en estado `aprobada`** (respuestas ancladas directamente en el texto legal o en instrucciones publicadas del SII) → son las que cargan al agente en la ola 1.
- **12 en estado `borrador`** → requieren validación del especialista antes de publicarse, porque dependen de un criterio interno, de una fecha del año en curso o de una instrucción que hay que confirmar.

Cada fila incluye: pregunta en lenguaje del usuario, 3 variantes, respuesta con disclaimer incorporado, norma de respaldo, dueño por rol, frecuencia estimada, criticidad, marca de escalamiento y fecha de revisión.

---

## 4. Cronograma ajustado (2 semanas)

| Día | Actividad | Cambio respecto del plan original |
|---|---|---|
| 1–3 | Export de correos/tickets + envío de Forms + **solicitud de licencias y permisos de Power Platform** | Se adelanta el trámite del tenant, que suele ser el camino crítico |
| 4–6 | Clasificación y ranking sobre el export anonimizado | — |
| 5–8 | Entrevistas con los 4 especialistas (IVA, Renta, F50, Activo Fijo) | Foco en cerrar las 12 filas en borrador |
| 9 | Taller de priorización + **firma de la lista de temas excluidos y del disclaimer** | Se incorpora la validación de Legal/Compliance al taller |
| 10–12 | Redacción y aprobación de respuestas → `estado = aprobada` | — |
| 13–14 | Carga, pruebas con 5 usuarios piloto y publicación en Teams | — |
