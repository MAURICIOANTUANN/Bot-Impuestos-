# Qué hacen otros asistentes tributarios

Revisión de asistentes tributarios públicos y de lo que las firmas de
auditoría han comunicado sobre los suyos, para tomar prestado lo que
funciona.

**Advertencia sobre las fuentes:** los bots internos de las auditoras y de
las empresas de retail **no son públicos**. Lo que se puede consultar de
ellos es comunicación corporativa, no su catálogo de preguntas. En cambio,
los asistentes de las administraciones tributarias sí están abiertos y son
la mejor fuente de patrones de diseño. Este documento distingue con claridad
lo verificado de lo inferido.

---

## 1. Agencia Tributaria de España (AEAT) — el modelo más útil

Es el caso público mejor documentado y el que más vale la pena copiar. Opera
desde 2018 y no tiene un solo bot, sino **varios asistentes especializados**:

| Asistente | Qué resuelve |
|---|---|
| Asistente Virtual de IVA | Dudas generales de IVA |
| **Localizador de entrega de bienes** | Dónde tributa una entrega y quién declara |
| **Localizador de prestación de servicios** | Dónde tributa un servicio |
| **Calificador inmobiliario** | Tratamiento de operaciones sobre inmuebles |
| Asistente de facturación | Requisitos de facturación y sistemas de emisión |
| Ayuda para modelos 303 / 390 | Cómo completar la declaración |

### El patrón a copiar: calificadores y localizadores

Lo valioso no es el chat: es que **cada asistente hace 3 a 5 preguntas
cerradas y entrega una calificación**. No espera que el usuario sepa formular
la duda en términos técnicos; lo guía.

Traducido a nuestro caso, los calificadores que corresponden son:

1. **¿Esta operación está afecta a IVA?**
2. **¿Qué documento tributario debo emitir?**
3. **¿Tengo derecho a crédito fiscal por esta compra?**
4. **¿Debo retener impuesto en este pago?**

Están implementados en `kb/07-calificadores.md`.

## 2. SII de Chile

El SII estructura su ayuda como un **árbol de preguntas frecuentes** por
materia: Renta, IVA, boletas de honorarios, factura electrónica. La
navegación es por tema, no conversacional.

**Qué tomar:** la taxonomía de materias, que coincide con la que ya usa
nuestra planilla. **Qué no tomar:** el formato de árbol, que es justamente
el que obliga al usuario a saber dónde buscar.

## 3. Firmas de auditoría (EY, Deloitte, PwC, KPMG)

Lo que está publicado es el despliegue, no el contenido:

- **PwC**: asistente interno para analizar estados financieros, resumir
  documentos e interpretar legislación.
- **Deloitte**: DARTbot y PairD, asistentes internos para consultas técnicas
  de contabilidad y auditoría.
- **EY**: agentes de EY.ai para recolección de datos, revisión documental y
  cumplimiento tributario.
- **KPMG**: Workbench, con agentes conectados sobre Microsoft.

**Lo transferible** son tres decisiones de diseño que todas comparten:

1. **Asistente interno, no de cara al cliente.** El riesgo de una respuesta
   tributaria equivocada frente a un tercero es demasiado alto.
2. **Anclado a documentación propia**, no al conocimiento general del modelo.
3. **El especialista humano sigue en el circuito** para el caso concreto.

Las tres ya están en el diseño de este agente. No hay un catálogo de
preguntas que copiar de aquí.

## 4. Consultas propias del retail

Inferidas del giro y de la normativa aplicable, **no de un bot específico**.
Requieren validación del especialista antes de publicarse:

- Mermas y pérdidas de inventario, y su documentación.
- Promociones: 2x1, descuentos, productos de regalo con la compra.
- Gift cards y tarjetas de regalo: cuándo se devenga el impuesto.
- Devoluciones de clientes y notas de crédito.
- Venta a consumidor final con despacho a domicilio.
- Traslados entre tiendas, centros de distribución y bodegas.
- Ventas por canal digital y marketplaces.
- Liquidación de mercadería y baja de inventario obsoleto.

Están incorporadas como bloque de retail en `kb/05-casos-frecuentes.md`,
marcadas como pendientes de validación.

---

## Conclusión operativa

De todo lo revisado, lo que más mejora este agente es el **patrón de
calificador**: en vez de esperar la pregunta perfecta, hacer 3 preguntas
cerradas y entregar una determinación. Es exactamente lo que necesita gente
de negocio que no domina la materia.

Fuentes consultadas:
- Agencia Tributaria de España — herramientas de asistencia virtual:
  https://sede.agenciatributaria.gob.es/Sede/ayuda/herramientas-asistencia-virtual.html
- Asistente Virtual de IVA (AEAT):
  https://www2.agenciatributaria.gob.es/wlpl/AVAC-CALC/AsistenteIVA
- SII Chile — preguntas frecuentes:
  https://www.sii.cl/preguntas_frecuentes/preguntasfrecuentes.htm
- Deloitte — DARTbot (comunicado):
  https://www.deloitte.com/us/en/about/press-room/deloitte-launches-innovative-dartbot-internal-chatbot.html
