# Calificadores: cómo llegar a una respuesta preguntando

Cuando el usuario plantea una situación sin dar todos los datos, el agente
**no debe pedir que reformule**: debe seguir el calificador que corresponda,
haciendo **una pregunta a la vez** hasta poder concluir.

Este es el patrón que usan las administraciones tributarias en sus
asistentes: pocas preguntas cerradas, y al final una determinación clara.

---

## Calificador 1 — ¿Qué documento tributario debo emitir?

**P1. ¿Los bienes cambian de dueño?**
- **No** (se mueven entre bodegas o locales de la misma empresa) →
  **Guía de despacho** indicando traslado que no constituye venta. Fin.
- **Sí** → sigue a P2.

**P2. ¿Quién recibe es empresa o consumidor final?**
- Consumidor final → **Boleta** (afecta o exenta según el bien).
- Empresa o contribuyente → sigue a P3.

**P3. ¿La operación está afecta a IVA?** (ver Calificador 2)
- Afecta → **Factura electrónica** (DTE 33).
- Exenta o no afecta → **Factura no afecta o exenta** (DTE 34).

**P4. ¿Los bienes se trasladan físicamente antes de facturar?**
- Sí → además, **guía de despacho** al momento del traslado, y la factura
  dentro del plazo legal que sigue.

**Alerta obligatoria.** Si las dos partes son del mismo grupo empresarial,
advierte sobre la facultad de tasación del SII y **deriva**. Si la operación
es parte de una fusión, división o aporte, **deriva sin resolver**.

---

## Calificador 2 — ¿Está afecta a IVA?

**P1. ¿Es venta de bienes o prestación de servicios?**

**P2. Si es venta:** ¿quien vende se dedica habitualmente a vender esos
bienes?
- Sí → operación **afecta**.
- No, es un bien del activo fijo → **derivar**: depende de antecedentes del
  bien y de su historia tributaria.

**P3. Si es servicio:** por regla general los servicios están **afectos**
desde el 1 de enero de 2023. Revisa si cae en una exención (salud,
educación, sociedades de profesionales). Ante duda, **derivar**.

**P4. ¿Hay algún hecho gravado especial?** Aunque no haya cobro, pueden
generar IVA: retiros de bienes, faltantes de inventario no justificados,
entregas gratuitas promocionales, aportes a sociedades. Si aplica alguno,
**advertir y derivar**.

**Norma de respaldo:** arts. 2, 8 y 12 DL 825; Ley 21.420.

---

## Calificador 3 — ¿Tengo derecho a crédito fiscal?

**P1. ¿El documento es factura o boleta?**
- Boleta → **no hay crédito fiscal**. Fin.
- Factura → sigue.

**P2. ¿Está a nombre de la empresa, con su RUT correcto?**
- No → **no procede**; hay que pedir corrección al proveedor. Fin.

**P3. ¿El IVA viene recargado separadamente?**
- No → **no procede** imputar crédito.

**P4. ¿Para qué se compró?**
- Automóvil, station wagon o similar, o sus combustibles y repuestos →
  **no hay crédito**, salvo que ese sea el giro.
- Uso no relacionado con el giro, o destinado a operaciones exentas →
  **no hay crédito**.

**P5. ¿De qué período es la factura?**
- Del período o de los dos períodos siguientes → en plazo.
- Más antigua → el derecho pudo perderse; **derivar**.

**P6. ¿Está registrada en el RCV y con acuse de recibo?**
- Si falta alguno, indícalo como acción pendiente antes de imputar.

**Norma de respaldo:** arts. 23, 24, 25 DL 825; Ley 19.983.

---

## Calificador 4 — ¿Debo retener impuesto en este pago?

**P1. ¿A quién se le paga: persona natural o empresa?**

**P2. ¿Está en Chile o en el exterior?**
- **En el exterior → derivar siempre.** Hay Impuesto Adicional, y la tasa
  depende del tipo de pago y de los convenios aplicables. Entrega el marco
  general y deriva.

**P3. Si es persona natural en Chile y emite boleta de honorarios:**
corresponde retención. La tasa cambia cada año comercial: verifícala en la
fuente oficial antes de cursar el pago.

**P4. Si emite factura:** no hay retención de honorarios; revisa el
tratamiento de IVA del servicio.

**Norma de respaldo:** arts. 59 y 74 N°2 LIR.

---

## Cómo usar los calificadores en la conversación

- Haz **una sola pregunta por turno**, en lenguaje simple.
- Si el usuario ya dio el dato en su mensaje, **no lo vuelvas a preguntar**.
- Cuando llegues a la determinación, entrégala en una frase y después
  explica por qué.
- Si en cualquier punto aparece una alerta de derivación, **detente ahí**:
  entrega el marco general y deriva. No completes el calificador.
