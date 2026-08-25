#!/usr/bin/env python3
"""Genera el calendario de cumplimiento tributario desde una fuente única.

Lee `calendario/obligaciones.yaml` (+ `calendario/feriados.yaml`) y produce los
tres consumidores del calendario:

    calendario/out/planner.csv                 → tareas para Planner (vía Power Automate)
    calendario/out/calendario-tributario.ics   → suscripción en Outlook/Google/teléfono
    kb/08-calendario-vencimientos.md           → base de conocimiento del agente

Regla de estado, igual que en build_kb.py: solo lo `aprobada` llega al agente.
Lo `borrador` sí llega a Planner y al .ics, marcado con [BORRADOR], para que el
equipo pueda trabajar con el calendario mientras lo depura.

Uso:
    python build_calendario.py                 # año del archivo, los tres destinos
    python build_calendario.py --anio 2027
    python build_calendario.py --solo ics
"""

import argparse
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("Falta PyYAML. Instala con: pip install -r requirements.txt")

REPO_ROOT = Path(__file__).resolve().parent
CAL_DIR = REPO_ROOT / "calendario"
OUT_DIR = CAL_DIR / "out"
KB_DIR = REPO_ROOT / "kb"

DIAS = {"lu": 0, "ma": 1, "mi": 2, "ju": 3, "vi": 4, "sa": 5, "do": 6}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


# --------------------------------------------------------------------------- 
# Días hábiles
# ---------------------------------------------------------------------------
class Calendario:
    def __init__(self, feriados_cfg, anio):
        self.fin_semana = feriados_cfg.get("sabados_y_domingos_inhabiles", True)
        self.dic31 = feriados_cfg.get("treinta_y_uno_diciembre_inhabil", True)
        self.feriados = set()
        for _anio, lista in (feriados_cfg.get("feriados") or {}).items():
            for f in lista:
                self.feriados.add(f["fecha"])
        if anio not in (feriados_cfg.get("feriados") or {}):
            print(f"  aviso: no hay feriados cargados para {anio}; "
                  f"agrégalos en calendario/feriados.yaml", file=sys.stderr)

    def es_habil(self, d):
        if self.fin_semana and d.weekday() >= 5:
            return False
        if self.dic31 and (d.month, d.day) == (12, 31):
            return False
        return d not in self.feriados

    def siguiente_habil(self, d):
        while not self.es_habil(d):
            d += timedelta(days=1)
        return d

    def restar_habiles(self, d, n):
        while n > 0:
            d -= timedelta(days=1)
            if self.es_habil(d):
                n -= 1
        return d

    def ajustar(self, d, modo):
        return self.siguiente_habil(d) if modo == "siguiente_habil" else d


# ---------------------------------------------------------------------------
# Expansión de vencimientos
# ---------------------------------------------------------------------------
def aplica(item, perfil):
    """Evalúa `aplica_si` contra el perfil del contribuyente."""
    expr = item.get("aplica_si")
    if not expr:
        return True
    try:
        return bool(eval(expr, {"__builtins__": {}}, {"perfil": _Perfil(perfil)}))
    except Exception as e:
        print(f"  aviso: no pude evaluar aplica_si de {item['id']} ({e}); se incluye",
              file=sys.stderr)
        return True


class _Perfil:
    def __init__(self, d):
        self._d = d

    def __getattr__(self, k):
        if k not in self._d:
            raise KeyError(f"perfil.{k} no existe")
        return self._d[k]


def ocurrencias(obl, cal, anio, por_id):
    """Devuelve [(fecha_vencimiento, etiqueta_periodo, detalle)] del año."""
    v = obl["vencimiento"]
    tipo = v["tipo"]
    ajuste = v.get("ajuste", "siguiente_habil")
    out = []

    if tipo == "referencia":
        base = por_id[v["ref"]]
        return ocurrencias(base, cal, anio, por_id)

    if tipo == "dia_del_mes":
        # Se itera por MES DE VENCIMIENTO, no por período: así el calendario de
        # un año incluye el período de diciembre anterior, que vence en enero.
        offset = v.get("mes_offset", 0)
        for mes in range(1, 13):
            p = mes - offset
            pa, pm = anio + (p - 1) // 12, (p - 1) % 12 + 1
            out.append((cal.ajustar(date(anio, mes, v["dia"]), ajuste),
                        f"período {MESES[pm - 1]} {pa}", ""))

    elif tipo == "fecha_fija":
        out.append((cal.ajustar(date(anio, v["mes"], v["dia"]), ajuste),
                    f"año {anio}", ""))

    elif tipo == "fechas":
        for f in v["fechas"]:
            d = f["fecha"]
            if d.year != anio:
                continue
            out.append((cal.ajustar(d, ajuste), f"año {anio}", f.get("detalle", "")))

    elif tipo == "evento":
        return []  # sin fecha de calendario: se listan aparte

    return out


# ---------------------------------------------------------------------------
# Salidas
# ---------------------------------------------------------------------------
def marca(obl):
    return "[BORRADOR] " if obl.get("estado") != "aprobada" else ""


def escribir_planner(datos, cal, anio, por_id):
    """CSV que consume el flujo de Power Automate que crea las tareas."""
    perfil = datos["perfil"]
    roles = datos["roles"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ruta = OUT_DIR / "planner.csv"
    cols = ["tarea", "bucket", "rol_responsable", "rol_revisor", "inicio", "vencimiento",
            "recurrencia", "prioridad", "etiquetas", "checklist", "notas", "estado"]
    filas = []

    for obl in datos["obligaciones"]:
        if not aplica(obl, perfil):
            continue
        bucket = roles.get(obl.get("responsable_rol"), {}).get("bucket", "Sin bucket")
        chk = " | ".join(obl.get("checklist", []))
        notas = " ".join((obl.get("notas_retail") or "").split())
        if obl["vencimiento"]["tipo"] == "evento":
            ev = obl["vencimiento"]
            filas.append({
                "tarea": f"{marca(obl)}{obl['nombre']}",
                "bucket": bucket, "rol_responsable": obl.get("responsable_rol", ""),
                "rol_revisor": obl.get("revisor_rol", ""), "inicio": "", "vencimiento": "",
                "recurrencia": f"evento: {ev['hecho']} ({ev['plazo']} {ev['unidad']} {ev['sentido']})",
                "prioridad": obl.get("criticidad", ""), "etiquetas": ",".join(obl.get("tags", [])),
                "checklist": chk, "notas": notas, "estado": obl.get("estado", ""),
            })
            continue

        for venc, periodo, detalle in ocurrencias(obl, cal, anio, por_id):
            nombre = f"{marca(obl)}{obl['nombre']} — {periodo}"
            if detalle:
                nombre += f" ({detalle})"
            inicio = cal.restar_habiles(venc, max(obl.get("alerta_dias_antes", [5])))
            filas.append({
                "tarea": nombre, "bucket": bucket,
                "rol_responsable": obl.get("responsable_rol", ""),
                "rol_revisor": obl.get("revisor_rol", ""),
                "inicio": inicio.isoformat(), "vencimiento": venc.isoformat(),
                "recurrencia": "", "prioridad": obl.get("criticidad", ""),
                "etiquetas": ",".join(obl.get("tags", [])),
                "checklist": chk, "notas": notas, "estado": obl.get("estado", ""),
            })
            for h in obl.get("hitos", []):
                filas.append({
                    "tarea": f"{marca(obl)}{h['nombre']} — {periodo}",
                    "bucket": roles.get(h.get("responsable_rol"), {}).get("bucket", bucket),
                    "rol_responsable": h.get("responsable_rol", ""), "rol_revisor": "",
                    "inicio": "", "vencimiento": cal.restar_habiles(venc, h["dias_antes"]).isoformat(),
                    "recurrencia": "", "prioridad": "media",
                    "etiquetas": ",".join(obl.get("tags", []) + ["hito"]),
                    "checklist": "", "notas": f"Hito previo de: {obl['nombre']}",
                    "estado": obl.get("estado", ""),
                })

    # Las rutinas NO se expanden: se cargan una vez en Planner como periódicas.
    for rut in datos["rutinas"]:
        if not aplica(rut, perfil):
            continue
        p = rut["periodicidad"]
        if p == "diaria":
            rec = "diaria: " + ",".join(rut.get("dias", []))
        elif p == "semanal":
            rec = f"semanal: {rut.get('dia_semana', '')}"
        else:
            vt = rut.get("ventana", {})
            rec = f"mensual: días {vt.get('desde_dia', 1)}-{vt.get('hasta_dia', 5)}"
        filas.append({
            "tarea": f"{marca(rut)}{rut['nombre']}",
            "bucket": roles.get(rut.get("responsable_rol"), {}).get("bucket", "Sin bucket"),
            "rol_responsable": rut.get("responsable_rol", ""), "rol_revisor": "",
            "inicio": "", "vencimiento": "", "recurrencia": rec,
            "prioridad": rut.get("criticidad", ""),
            "etiquetas": ",".join(rut.get("tags", []) + ["rutina"]),
            "checklist": " | ".join(rut.get("checklist", [])),
            "notas": " ".join((rut.get("notas_retail") or "").split()),
            "estado": rut.get("estado", ""),
        })

    with ruta.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(filas)
    return ruta, len(filas)


def _esc(t):
    return (t.replace("\\", "\\\\").replace(";", r"\;")
             .replace(",", r"\,").replace("\n", r"\n"))


def escribir_xlsx(ruta_csv):
    """Misma tabla del CSV, como tabla de Excel con nombre.

    Power Automate lee tablas de Excel de forma nativa ("Enumerar filas presentes
    en una tabla"), sin parsear texto: es el formato que necesita el camino que
    no requiere consentimiento de administrador.
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
        from openpyxl.worksheet.table import Table, TableStyleInfo
    except ImportError:
        print("  aviso: falta openpyxl, no se genera el .xlsx "
              "(pip install -r requirements.txt)", file=sys.stderr)
        return None, 0

    with ruta_csv.open(encoding="utf-8") as fh:
        filas = list(csv.reader(fh))

    wb = Workbook()
    ws = wb.active
    ws.title = "Calendario"
    for fila in filas:
        ws.append(fila)

    ref = f"A1:{chr(64 + len(filas[0]))}{len(filas)}"
    tabla = Table(displayName="Calendario", ref=ref)
    tabla.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws.add_table(tabla)

    for celda in ws[1]:
        celda.font = Font(name="Arial", size=10, bold=True)
    for fila in ws.iter_rows(min_row=2):
        for celda in fila:
            celda.font = Font(name="Arial", size=10)
            celda.alignment = Alignment(vertical="top")
    for col, ancho in zip("ABCDEFGHIJKL", (60, 22, 22, 18, 12, 14, 34, 12, 26, 60, 60, 12)):
        ws.column_dimensions[col].width = ancho
    ws.freeze_panes = "A2"

    ruta = OUT_DIR / "planner.xlsx"
    wb.save(ruta)
    return ruta, len(filas) - 1


def escribir_ics(datos, cal, anio, por_id):
    perfil = datos["perfil"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ruta = OUT_DIR / "calendario-tributario.ics"
    L = ["BEGIN:VCALENDAR", "VERSION:2.0",
         "PRODID:-//Impuestos Corporativo//Calendario Tributario//ES",
         "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
         f"X-WR-CALNAME:Calendario tributario {anio}",
         "X-WR-TIMEZONE:America/Santiago"]
    n = 0
    for obl in datos["obligaciones"]:
        if not aplica(obl, perfil) or obl["vencimiento"]["tipo"] == "evento":
            continue
        for venc, periodo, detalle in ocurrencias(obl, cal, anio, por_id):
            titulo = f"{marca(obl)}{obl['nombre']} — {periodo}"
            if detalle:
                titulo += f" ({detalle})"
            desc = [f"Organismo: {obl.get('organismo', '')}",
                    f"Responsable: {obl.get('responsable_rol', '')}",
                    f"Fundamento: {obl.get('fundamento', 'por confirmar')}"]
            if obl.get("checklist"):
                desc.append("Checklist: " + "; ".join(obl["checklist"]))
            L += ["BEGIN:VEVENT",
                  f"UID:{obl['id']}-{venc.isoformat()}@impuestos-corporativo",
                  f"DTSTAMP:{date.today().strftime('%Y%m%d')}T000000Z",
                  f"DTSTART;VALUE=DATE:{venc.strftime('%Y%m%d')}",
                  f"DTEND;VALUE=DATE:{(venc + timedelta(days=1)).strftime('%Y%m%d')}",
                  f"SUMMARY:{_esc(titulo)}",
                  f"DESCRIPTION:{_esc(chr(10).join(desc))}",
                  "TRANSP:TRANSPARENT"]
            for dias in obl.get("alerta_dias_antes", []):
                L += ["BEGIN:VALARM", "ACTION:DISPLAY",
                      f"TRIGGER:-P{dias}D",
                      f"DESCRIPTION:{_esc(titulo)}", "END:VALARM"]
            L.append("END:VEVENT")
            n += 1
    L.append("END:VCALENDAR")
    ruta.write_text("\r\n".join(L) + "\r\n", encoding="utf-8")
    return ruta, n


def escribir_kb(datos, cal, anio, por_id):
    """Solo obligaciones aprobadas y con bot.publicar: el agente no repite borradores."""
    perfil = datos["perfil"]
    pub = [o for o in datos["obligaciones"]
           if o.get("estado") == "aprobada"
           and (o.get("bot") or {}).get("publicar")
           and aplica(o, perfil)]
    KB_DIR.mkdir(parents=True, exist_ok=True)
    ruta = KB_DIR / "08-calendario-vencimientos.md"
    L = ["# Calendario de vencimientos tributarios", "",
         "Fechas de vencimiento vigentes. Generado desde",
         "`calendario/obligaciones.yaml` por `build_calendario.py`: **no editar a mano**.", ""]
    if not pub:
        L += ["> Todavía no hay obligaciones aprobadas por el especialista tributario.",
              "> Mientras esta sección esté vacía, el agente debe derivar toda consulta",
              "> sobre fechas de vencimiento al equipo de Impuestos Corporativo.", ""]
    for o in pub:
        L += [f"## {o['nombre']}", ""]
        if o["vencimiento"]["tipo"] == "evento":
            ev = o["vencimiento"]
            L.append(f"Plazo: {ev['plazo']} {ev['unidad'].replace('_', ' ')} "
                     f"{ev['sentido']} de: {ev['hecho'].lower()}.")
        else:
            fechas = [f"- **{v.strftime('%d-%m-%Y')}** ({p}{': ' + d if d else ''})"
                      for v, p, d in ocurrencias(o, cal, anio, por_id)]
            L += ["Vencimientos del año:", ""] + fechas
        L += [""]
        if o.get("fundamento"):
            L += [f"**Norma de respaldo:** {o['fundamento']}", ""]
        if o.get("sancion"):
            L += [f"**Si se declara fuera de plazo:** {o['sancion']}", ""]
        alias = (o.get("bot") or {}).get("alias") or []
        if alias:
            L += ["Se pregunta también como: " + "; ".join(f'"{a}"' for a in alias), ""]
        L.append("---")
        L.append("")
    ruta.write_text("\n".join(L), encoding="utf-8")
    return ruta, len(pub)


def main():
    ap = argparse.ArgumentParser(description="Genera el calendario de cumplimiento tributario.")
    ap.add_argument("--anio", type=int, help="Año a generar (por defecto, periodo_vigencia del YAML).")
    ap.add_argument("--solo", choices=["planner", "ics", "kb"], help="Generar un solo destino.")
    args = ap.parse_args()

    datos = yaml.safe_load((CAL_DIR / "obligaciones.yaml").read_text(encoding="utf-8"))
    anio = args.anio or datos["periodo_vigencia"]
    cal = Calendario(yaml.safe_load((CAL_DIR / "feriados.yaml").read_text(encoding="utf-8")), anio)
    por_id = {o["id"]: o for o in datos["obligaciones"]}

    print(f"Calendario tributario {anio} — rubro {datos['rubro']}")
    if not args.solo or args.solo == "planner":
        r, n = escribir_planner(datos, cal, anio, por_id)
        print(f"  {r.relative_to(REPO_ROOT)}: {n} tareas")
        rx, nx = escribir_xlsx(r)
        if rx:
            print(f"  {rx.relative_to(REPO_ROOT)}: {nx} filas (tabla 'Calendario' para Power Automate)")
    if not args.solo or args.solo == "ics":
        r, n = escribir_ics(datos, cal, anio, por_id)
        print(f"  {r.relative_to(REPO_ROOT)}: {n} eventos")
    if not args.solo or args.solo == "kb":
        r, n = escribir_kb(datos, cal, anio, por_id)
        print(f"  {r.relative_to(REPO_ROOT)}: {n} obligaciones aprobadas")

    borradores = sum(1 for o in datos["obligaciones"] if o.get("estado") != "aprobada")
    if borradores:
        print(f"\n  {borradores} obligaciones en borrador: no llegan al agente y "
              f"aparecen como [BORRADOR] en Planner y en el .ics.")


if __name__ == "__main__":
    main()
