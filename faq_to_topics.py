#!/usr/bin/env python3
"""Convierte el CSV del levantamiento (docs/plantilla-faq.csv) en tópicos YAML.

Cada fila del CSV con estado "aprobada" se convierte en un archivo dentro de
agent/topics/, listo para subirse al agente con `python csctl.py push-topics`.

Uso:
    python faq_to_topics.py [ruta_al_csv]
"""

import csv
import re
import sys
import unicodedata
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("Falta PyYAML. Instala con: pip install -r requirements.txt")

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_CSV = REPO_ROOT / "docs" / "plantilla-faq.csv"
TOPICS_DIR = REPO_ROOT / "agent" / "topics"
AGENT_CONFIG = REPO_ROOT / "agent" / "agent.yaml"


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")
    return text[:40]


def yaml_quote_list(items):
    return "\n".join(f'        - "{i.strip().replace(chr(34), chr(39))}"' for i in items if i.strip())


def indent_block(text: str, spaces: int) -> str:
    pad = " " * spaces
    return "\n".join(pad + line for line in text.splitlines())


def main():
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV
    if not csv_path.exists():
        sys.exit(f"No existe {csv_path}")

    TOPICS_DIR.mkdir(parents=True, exist_ok=True)
    generated = 0
    omitidas = 0

    # El disclaimer vive en agent.yaml: fuente única para todos los tópicos.
    disclaimer = ""
    if AGENT_CONFIG.exists():
        disclaimer = (yaml.safe_load(AGENT_CONFIG.read_text(encoding="utf-8"))
                      .get("disclaimer", "") or "").strip()

    with csv_path.open(newline="", encoding="utf-8-sig") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=1):
            if row.get("estado", "").strip().lower() != "aprobada":
                omitidas += 1
                continue
            pregunta = row["pregunta"].strip()
            variantes = [pregunta] + [v for v in row.get("variantes", "").split("|") if v.strip()]
            respuesta = row["respuesta_oficial"].strip()
            fuente = row.get("fuente", "").strip()
            escala = row.get("requiere_escalamiento", "").strip().lower() in ("si", "sí", "true", "1")

            cuerpo = respuesta
            if fuente:
                cuerpo += f"\n\n📎 Fuente: {fuente}"
            if escala:
                cuerpo += ("\n\n⚠️ Este tema requiere revisión caso a caso. "
                           "Contacta al equipo tributario antes de decidir.")
            if disclaimer:
                cuerpo += f"\n\n_{disclaimer}_"

            slug = slugify(row.get("id") or pregunta)
            topic_yaml = f"""name: {pregunta.replace(':', ' -')}
schemaSuffix: faq_{slug}
definition: |
  kind: AdaptiveDialog
  beginDialog:
    kind: OnRecognizedIntent
    id: main
    intent:
      triggerQueries:
{yaml_quote_list(variantes)}
    actions:
      - kind: SendActivity
        id: sendActivity_1
        activity: |-
{indent_block(cuerpo, 10)}
"""
            out = TOPICS_DIR / f"faq-{i:02d}-{slug}.yaml"
            out.write_text(topic_yaml, encoding="utf-8")
            generated += 1
            print(f"Generado: {out.relative_to(REPO_ROOT)}")

    if generated == 0:
        print("Ninguna fila con estado 'aprobada'. Revisa la columna 'estado' del CSV.")
    else:
        print(f"\n{generated} tópico(s) generados, {omitidas} fila(s) en borrador omitidas.")
        print("Súbelos con: python csctl.py push-topics --prune")


if __name__ == "__main__":
    main()
