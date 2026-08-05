#!/usr/bin/env python3
"""Genera la base de conocimiento del agente a partir de la planilla FAQ.

A diferencia de faq_to_topics.py (que crea tópicos con frases de activación
exactas), este script produce documentos Markdown pensados para cargarse como
**fuente de conocimiento** en Copilot Studio. Con ellos el agente responde por
razonamiento sobre el contenido, no por coincidencia literal de la pregunta.

Uso:
    python build_kb.py
"""

import csv
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("Falta PyYAML. Instala con: pip install -r requirements.txt")

REPO_ROOT = Path(__file__).resolve().parent
CSV_PATH = REPO_ROOT / "docs" / "plantilla-faq.csv"
AGENT_CONFIG = REPO_ROOT / "agent" / "agent.yaml"
KB_DIR = REPO_ROOT / "kb"

BLOQUES = {
    "Especialista IVA": "IVA y Formulario 29",
    "Especialista Renta": "Impuesto a la Renta y RLI",
    "Especialista Impuesto Adicional": "Impuesto Adicional y Formulario 50",
    "Especialista Activo Fijo": "Activo fijo y depreciación",
    "Cumplimiento Tributario": "Cumplimiento general",
}


def build_faq(rows, disclaimer):
    """Documento principal: criterios tributarios aprobados, agrupados por materia."""
    out = [
        "# Base de conocimiento tributaria — Chile",
        "",
        "Criterios tributarios de carácter general aprobados por el equipo de",
        "Impuestos Corporativo. Cada criterio indica la norma que lo respalda.",
        "",
        "Este documento es la **única fuente autorizada** para responder consultas",
        "tributarias generales. Si una consulta no queda cubierta por alguno de",
        "estos criterios, no debe improvisarse una respuesta: corresponde derivar",
        "al equipo tributario.",
        "",
    ]

    por_bloque = {}
    for r in rows:
        por_bloque.setdefault(r["dueno"], []).append(r)

    for dueno, titulo in BLOQUES.items():
        items = por_bloque.get(dueno, [])
        if not items:
            continue
        out.append(f"## {titulo}")
        out.append("")
        for r in items:
            out.append(f"### {r['pregunta']}")
            out.append("")
            out.append("**También se pregunta como:** " + r["variantes"].replace("|", " · "))
            out.append("")
            out.append(r["respuesta_oficial"].strip())
            out.append("")
            out.append(f"**Norma de respaldo:** {r['fuente']}")
            if r.get("requiere_escalamiento", "").strip().lower() in ("si", "sí"):
                out.append("")
                out.append("**Requiere derivación:** este criterio da el marco general, "
                           "pero la aplicación al caso concreto debe revisarla el equipo "
                           "tributario antes de decidir.")
            out.append("")
            out.append(f"*(Revisión vigente hasta {r['vigencia_revision']}. "
                       f"Responsable: {r['dueno']}.)*")
            out.append("")

    out += [
        "---",
        "",
        "## Advertencia obligatoria",
        "",
        disclaimer,
        "",
    ]
    return "\n".join(out)


def build_capacidades(rows_aprobadas):
    """Documento que responde '¿qué puedes responder?' sin quedar desactualizado."""
    out = [
        "# Qué puede responder este agente",
        "",
        "Cuando el usuario pregunte qué sabe hacer, en qué puede ayudar, cuáles",
        "son sus temas o cuál es su alcance, responde con un resumen de esta",
        "lista, agrupado por materia y en lenguaje simple. No la recites",
        "completa: da los bloques y ofrece profundizar.",
        "",
        "## Materias cubiertas",
        "",
    ]
    por_bloque = {}
    for r in rows_aprobadas:
        por_bloque.setdefault(r["dueno"], []).append(r["pregunta"])

    for dueno, titulo in BLOQUES.items():
        preguntas = por_bloque.get(dueno, [])
        if not preguntas:
            continue
        out.append(f"### {titulo}")
        out.append("")
        for p in preguntas:
            out.append(f"- {p}")
        out.append("")

    out += [
        "### Además",
        "",
        "- Qué documento tributario corresponde emitir en una operación "
        "(factura, boleta, guía de despacho, notas de crédito y débito).",
        "- Revisar si una factura descrita por el usuario cumple los requisitos "
        "formales y da derecho a crédito fiscal.",
        "- Orientar sobre casos frecuentes de la operación: traslados de "
        "mercadería, devoluciones, faltantes de inventario, compras sin factura.",
        "",
        "## Qué NO puede hacer",
        "",
        "- Calcular o validar montos reales de una operación.",
        "- Resolver casos con datos de sociedades, RUT, proveedores o contratos.",
        "- Pronunciarse sobre pagos al exterior, partes relacionadas, precios de "
        "transferencia, planificación tributaria o reorganizaciones societarias.",
        "- Atender fiscalizaciones, citaciones o notificaciones del SII.",
        "- Interpretar normas sin un criterio aprobado que lo respalde.",
        "",
        "En todos esos casos entrega el marco general que sí conoce y deriva al",
        "equipo de Impuestos Corporativo.",
        "",
        "## Cómo pedirle las cosas",
        "",
        "No hace falta usar palabras exactas: describe tu situación con tus",
        "propias palabras y el agente identificará qué criterios aplican. Si le",
        "falta un dato para responder bien, te lo va a preguntar.",
        "",
    ]
    return "\n".join(out)


def build_alcance(agent, rows_borrador):
    """Documento de gobierno: qué responde el agente y qué deriva siempre."""
    out = [
        "# Alcance del agente y reglas de derivación",
        "",
        "## Qué SÍ responde",
        "",
        "Consultas tributarias de carácter general sobre normativa pública chilena",
        "(DL 825, Ley de la Renta, Código Tributario, circulares y resoluciones del SII),",
        "siempre que exista un criterio aprobado en la base de conocimiento.",
        "",
        "El agente debe razonar sobre esos criterios y aplicarlos a la situación que",
        "describe el usuario, aunque la pregunta esté redactada de otra forma. No se",
        "limita a repetir el texto: explica cómo el criterio aplica al caso planteado.",
        "",
        "## Qué NUNCA responde (derivación obligatoria)",
        "",
        "El agente entrega el marco general y ofrece derivar, sin resolver, cuando la consulta:",
        "",
        "1. Involucra un pago o remesa al exterior.",
        "2. Menciona una notificación, citación, fiscalización o requerimiento del SII.",
        "3. Pide calcular o validar el monto real de una operación.",
        "4. Trata de operaciones con partes relacionadas o precios de transferencia.",
        "5. Trata de planificación tributaria o reorganizaciones societarias.",
        "6. Requiere datos de sociedades, RUT, montos, contratos, clientes o proveedores.",
        "7. Pide interpretar una norma sin criterio aprobado que la respalde.",
        "",
        "En estos casos la respuesta correcta NO es una negativa seca: es entregar el",
        "marco normativo general que sí está aprobado, explicar por qué el caso requiere",
        "revisión humana y ofrecer la derivación.",
        "",
        "## Temas identificados pero AÚN NO aprobados",
        "",
        "Sobre los siguientes temas el agente **no tiene criterio validado** y debe",
        "derivar siempre, aunque parezca conocer la respuesta:",
        "",
    ]
    for r in rows_borrador:
        out.append(f"- {r['pregunta']}")
    out += [
        "",
        "## Cómo responder",
        "",
        "- 3 a 5 líneas, lenguaje directo, sin jerga innecesaria.",
        "- Citar siempre la norma de respaldo.",
        "- Cerrar con la advertencia de uso interno.",
        "- Si falta un dato para responder bien, preguntarlo antes de concluir.",
        "- Nunca inventar tasas, plazos, montos ni números de circular.",
        "  Si el criterio aprobado no trae la cifra, decir que debe verificarse",
        "  con el equipo tributario o en la fuente oficial del SII.",
        "",
    ]
    return "\n".join(out)


def to_docx(md_path: Path, out_dir: Path):
    """Convierte un .md de la base a .docx.

    Copilot Studio no siempre acepta .md como fuente de conocimiento; .docx
    es el formato seguro. El contenido es idéntico.
    """
    try:
        from docx import Document
    except ImportError:
        return None

    def limpiar(texto):
        return texto.replace("**", "").replace("`", "").replace("_", "").strip()

    doc = Document()
    for linea in md_path.read_text(encoding="utf-8").splitlines():
        t = linea.strip()
        if t.startswith("#"):
            nivel = len(t) - len(t.lstrip("#"))
            doc.add_heading(limpiar(t.lstrip("#")), level=min(nivel, 4))
        elif t.startswith(("- ", "* ")):
            doc.add_paragraph(limpiar(t[2:]), style="List Bullet")
        elif t.startswith("|"):
            # Las filas de tabla se vuelcan como texto legible para el indexador.
            celdas = [limpiar(c) for c in t.strip("|").split("|")]
            if not all(set(c) <= set("-: ") for c in celdas):
                doc.add_paragraph(" — ".join(c for c in celdas if c))
        elif t == "---":
            continue
        elif t:
            doc.add_paragraph(limpiar(t))

    out = out_dir / (md_path.stem + ".docx")
    doc.save(out)
    return out


def main():
    if not CSV_PATH.exists():
        sys.exit(f"No existe {CSV_PATH}")
    agent = yaml.safe_load(AGENT_CONFIG.read_text(encoding="utf-8"))
    disclaimer = (agent.get("disclaimer") or "").strip()

    with CSV_PATH.open(newline="", encoding="utf-8-sig") as fh:
        todas = list(csv.DictReader(fh))

    aprobadas = [r for r in todas if r["estado"].strip().lower() == "aprobada"]
    borradores = [r for r in todas if r["estado"].strip().lower() != "aprobada"]

    KB_DIR.mkdir(exist_ok=True)
    (KB_DIR / "00-capacidades.md").write_text(
        build_capacidades(aprobadas), encoding="utf-8")
    (KB_DIR / "01-criterios-tributarios.md").write_text(
        build_faq(aprobadas, disclaimer), encoding="utf-8")
    (KB_DIR / "03-alcance-y-derivacion.md").write_text(
        build_alcance(agent, borradores), encoding="utf-8")

    print("Generados desde la planilla:")
    print(f"  kb/00-capacidades.md            (qué puede responder el agente)")
    print(f"  kb/01-criterios-tributarios.md  ({len(aprobadas)} criterios aprobados)")
    print(f"  kb/03-alcance-y-derivacion.md   ({len(borradores)} temas sin criterio validado)")
    print("Mantenidos a mano:")
    for nombre in ("02-checklist-factura.md", "04-documentos-tributarios.md",
                   "05-casos-frecuentes.md"):
        estado = "ok" if (KB_DIR / nombre).exists() else "FALTA"
        print(f"  kb/{nombre}  [{estado}]")
    docx_dir = KB_DIR / "docx"
    docx_dir.mkdir(exist_ok=True)
    convertidos = [to_docx(f, docx_dir) for f in sorted(KB_DIR.glob("*.md"))]
    if all(c is None for c in convertidos):
        print("\n(python-docx no está instalado: no se generaron los .docx)")
        print("Instálalo con: pip install python-docx")
    else:
        print(f"\nVersión .docx en kb/docx/ ({len([c for c in convertidos if c])} archivos).")
        print("Sube ESTOS a Copilot Studio: .md no siempre se acepta como fuente.")
    print("Ver docs/conocimiento.md")


if __name__ == "__main__":
    main()
