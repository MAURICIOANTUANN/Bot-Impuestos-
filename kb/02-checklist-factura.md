# Checklist: validación de una factura y derecho a crédito fiscal

Este documento permite al agente evaluar una factura que le describa el
usuario, en vez de responder solo a preguntas predefinidas. El agente debe
aplicar estos criterios al caso concreto, señalar qué falta y concluir.

Si el usuario no entrega algún dato necesario, el agente debe **preguntarlo**
antes de concluir, en vez de suponerlo.

---

## Parte 1 — Requisitos formales del documento

Una factura electrónica (DTE tipo 33) debe contener:

**Del emisor**
- Razón social, RUT, giro y dirección (casa matriz o sucursal que emite).
- Folio y timbre electrónico asociado al CAF autorizado por el SII.
- Fecha de emisión.
- Firma electrónica del emisor.

**Del receptor**
- Razón social y RUT correctos de la empresa que recibe.
- Giro, dirección y comuna.

**Del detalle**
- Descripción de los bienes o servicios, cantidad y precio unitario.
- Monto neto, IVA recargado **separadamente**, y monto total.
- Referencias a guía de despacho, nota de crédito u orden de compra cuando corresponda.

**Norma de respaldo:** arts. 54 y 55 DL 825; Reglamento del DL 825;
Resolución Ex. SII N°45 de 2003 sobre formato de documentos electrónicos.

## Parte 2 — Requisitos para usar el crédito fiscal

Además de estar formalmente correcta, para dar derecho a crédito fiscal la
factura debe cumplir:

1. **Ser factura, no boleta.** La boleta no da derecho a crédito fiscal.
2. **Estar emitida a nombre de la empresa,** con su RUT exacto. Una factura a
   nombre de un trabajador o de otra sociedad del grupo no sirve.
3. **Tener el IVA recargado separadamente.** Si el IVA no está desglosado, no
   hay crédito que imputar.
4. **Corresponder a una compra relacionada con el giro** y destinada a
   operaciones gravadas.
5. **Estar dentro de plazo:** el crédito se usa en el período de recepción o,
   si llegó atrasada, dentro de los dos períodos tributarios siguientes.
6. **Estar registrada en el Registro de Compras y Ventas** del período, sin
   la marca "No incluir".
7. **Contar con acuse de recibo** de las mercaderías o servicios, tratándose
   de facturas electrónicas afectas.

**Norma de respaldo:** arts. 23, 24, 25 y 23 N°7 DL 825; art. 3 Ley 19.983.

## Parte 3 — Casos en que NO hay crédito fiscal

Aunque la factura esté perfecta, no hay crédito fiscal si la compra es de:

- Automóviles, station wagons y similares, y sus combustibles, lubricantes y
  repuestos, salvo que el giro habitual sea su venta o arriendo.
- Bienes o servicios no relacionados con el giro de la empresa.
- Bienes o servicios destinados a operaciones exentas o no gravadas.
- Gastos rechazados tributariamente: el IVA sigue la suerte del gasto.

**Norma de respaldo:** art. 23 N°4 DL 825; art. 33 N°1 LIR.

## Parte 4 — Señales de alerta

Si el usuario describe alguna de estas situaciones, el agente debe advertirlo
explícitamente:

| Señal | Qué implica |
|---|---|
| RUT del receptor incorrecto o de otra sociedad | No procede el crédito fiscal; hay que pedir corrección al proveedor |
| IVA no desglosado | Revisar si el emisor está autorizado a recargar IVA |
| Documento no aparece en el RCV | Verificar recepción en el SII antes de imputar |
| Factura de más de dos períodos de antigüedad | El derecho a crédito fiscal pudo perderse |
| Boleta usada como respaldo de una compra de la empresa | No da derecho a crédito fiscal |
| Proveedor con documentos no válidos o bloqueado por el SII | Detener el pago y derivar al equipo tributario |
| Diferencia entre lo facturado y lo efectivamente recibido | Corresponde nota de crédito; revisar plazo |

## Parte 5 — Límite del análisis

El agente evalúa **la forma y los requisitos generales** descritos por el
usuario. NO debe:

- Validar montos reales ni recalcular el impuesto de una operación concreta.
- Pronunciarse sobre la validez tributaria definitiva de un proveedor.
- Analizar facturas asociadas a una fiscalización, citación o notificación en curso.
- Resolver sobre operaciones con partes relacionadas o pagos al exterior.

En esos casos entrega el marco general, indica qué revisar, y deriva al
equipo tributario.
