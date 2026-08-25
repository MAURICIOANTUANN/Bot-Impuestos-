#!/usr/bin/env python3
"""plannerctl — CLI para cargar el calendario de cumplimiento en Microsoft Planner.

Toma `calendario/out/planner.csv` (generado por build_calendario.py) y crea en un
plan de Planner los buckets, las tareas, sus fechas y sus checklists, vía
Microsoft Graph. Sigue el mismo patrón que csctl.py: autenticación interactiva
con un client id público de Microsoft, sin necesidad de suscripción de Azure ni
de registrar una app propia.

Uso típico:
    python plannerctl.py login                      # inicia sesión por navegador
    python plannerctl.py plans                      # opcional: busca el grupo y su plan
    python plannerctl.py init-plan --plan-id XXX    # crea los buckets
    python plannerctl.py push --plan-id XXX --dry-run   # tareas con fecha
    python plannerctl.py push --plan-id XXX
    python plannerctl.py push-recurrentes --plan-id XXX  # rutinas y obligaciones de evento

`--dry-run` funciona sin red: imprime exactamente lo que se enviaría. Úsalo para
revisar el resultado antes de tocar el plan real.
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path

try:
    import msal
    import requests
    import yaml
except ImportError as e:
    sys.exit(f"Falta una dependencia: {e.name}. Instala con: pip install -r requirements.txt")

REPO_ROOT = Path(__file__).resolve().parent
STATE_DIR = REPO_ROOT / ".plannerctl"
TOKEN_CACHE_FILE = STATE_DIR / "token_cache.bin"
CSV_PATH = REPO_ROOT / "calendario" / "out" / "planner.csv"
ASIGNACIONES = REPO_ROOT / "calendario" / "asignaciones.yaml"

GRAPH = "https://graph.microsoft.com/v1.0"
AUTHORITY = "https://login.microsoftonline.com/organizations"
# Client id público de Microsoft ("Microsoft Graph Command Line Tools"). Es
# multi-tenant y ya está registrado por Microsoft: no requiere Azure propio.
# Si el tenant lo bloquea, pasar otro con --client-id.
DEFAULT_CLIENT_ID = "14d82eec-204b-4c2f-b7e8-296a70dab67e"
# Alternativa por si la política restringe apps concretas: client id de Azure CLI,
# también público y aprobado en la mayoría de los tenants.
AZ_CLIENT_ID = "04b07795-8ddb-461a-bbee-02f9e1bf7b46"
# Permisos mínimos: los dos los puede consentir el propio usuario, sin
# aprobación de administrador. Son delegados: el CLI no puede hacer nada en
# Planner que la persona no pueda hacer a mano.
SCOPES = ["Tasks.ReadWrite", "User.Read"]
# Solo para `plans` (recorrer los grupos del usuario buscando planes). Suele
# requerir consentimiento de administrador; por eso es opcional: el id del plan
# también se saca de la URL de Planner en el navegador.
SCOPES_GRUPOS = SCOPES + ["GroupMember.Read.All"]

# criticidad del YAML -> priority de Planner (1 urgente, 3 importante, 5 media, 9 baja)
PRIORIDAD = {"alta": 3, "media": 5, "baja": 9}
MAX_CHECKLIST = 20          # límite duro de Planner
MAX_CATEGORIAS = 25         # category1..category25


# ----------------------------------------------------------------- auth/HTTP

def _app(client_id):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_FILE.exists():
        cache.deserialize(TOKEN_CACHE_FILE.read_text(encoding="utf-8"))
    app = msal.PublicClientApplication(client_id, authority=AUTHORITY, token_cache=cache)
    return app, cache


def _persist(cache):
    if cache.has_state_changed:
        TOKEN_CACHE_FILE.write_text(cache.serialize(), encoding="utf-8")
        TOKEN_CACHE_FILE.chmod(0o600)


def _device_flow(app, scopes):
    """Muchos tenants lo bloquean por Acceso Condicional: es vector de phishing."""
    flow = app.initiate_device_flow(scopes=scopes)
    if "user_code" not in flow:
        print(f"  device code no disponible: {flow.get('error_description', '')[:200]}")
        return None
    print("\n" + flow["message"] + "\n")
    return app.acquire_token_by_device_flow(flow)


def login(client_id, interactive=True, scopes=None, auth_mode="browser"):
    """auth_mode: browser (por defecto), device, o auto (device y si falla, browser).

    El default es `browser` porque el flujo de código de dispositivo suele estar
    bloqueado por Acceso Condicional. Ver docs/acceso-condicional.md.
    """
    scopes = scopes or SCOPES
    app, cache = _app(client_id)
    accounts = app.get_accounts()
    res = app.acquire_token_silent(scopes, account=accounts[0]) if accounts else None

    if not res and interactive:
        if auth_mode in ("device", "auto"):
            res = _device_flow(app, scopes)
        if auth_mode == "browser" or (auth_mode == "auto" and (not res or "access_token" not in res)):
            if auth_mode == "auto":
                print("  el device code no pasó; abriendo el navegador…")
            print("  Se abrirá tu navegador para iniciar sesión.")
            res = app.acquire_token_interactive(scopes=scopes, prompt="select_account")

    _persist(cache)
    if not res or "access_token" not in res:
        detalle = (res or {}).get("error_description", "")
        if interactive:
            sys.exit(
                "No se pudo autenticar.\n"
                f"{detalle[:400]}\n\n"
                "Si dice que no cumples los criterios para acceder al recurso, es una\n"
                "política de Acceso Condicional del tenant, no un error del CLI. Prueba:\n"
                "  1) python plannerctl.py login --auth browser\n"
                f"  2) python plannerctl.py login --auth browser --client-id {AZ_CLIENT_ID}\n"
                "  3) ver docs/acceso-condicional.md (incluye el texto para pedirlo a TI)")
        sys.exit("No hay sesión. Ejecuta: python plannerctl.py login")
    return res["access_token"]


class Graph:
    def __init__(self, token, dry_run=False):
        self.token = token
        self.dry_run = dry_run
        self.s = requests.Session()

    def _h(self, extra=None):
        h = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        h.update(extra or {})
        return h

    def req(self, method, path, body=None, etag=None, mutating=True):
        if self.dry_run and mutating:
            print(f"  [dry-run] {method} {path}")
            if body:
                print("            " + json.dumps(body, ensure_ascii=False)[:300])
            return {"id": f"dry-{abs(hash(json.dumps(body, sort_keys=True, default=str))) % 10**8}",
                    "@odata.etag": "dry-etag"}
        extra = {"If-Match": etag} if etag else {}
        for intento in range(4):
            r = self.s.request(method, f"{GRAPH}{path}", headers=self._h(extra),
                               json=body, timeout=60)
            if r.status_code == 429:                       # throttling de Planner
                espera = int(r.headers.get("Retry-After", 2 ** (intento + 1)))
                print(f"  throttling de Graph, esperando {espera}s…")
                time.sleep(espera)
                continue
            if r.status_code >= 400:
                sys.exit(f"Error {r.status_code} en {method} {path}\n{r.text[:600]}")
            return r.json() if r.content else {}
        sys.exit("Graph sigue respondiendo 429 tras varios reintentos.")

    def get(self, path):
        return self.req("GET", path, mutating=False)


# --------------------------------------------------------------- asignaciones

def cargar_asignaciones(g):
    """rol -> id de usuario en Entra. Sin el archivo, las tareas quedan sin asignar."""
    if not ASIGNACIONES.exists():
        print("  aviso: no existe calendario/asignaciones.yaml; las tareas se crean sin asignar.")
        return {}
    mapa = yaml.safe_load(ASIGNACIONES.read_text(encoding="utf-8")).get("roles", {})
    out = {}
    for rol, upn in mapa.items():
        if not upn or str(upn).startswith("<"):
            continue
        try:
            out[rol] = g.get(f"/users/{upn}")["id"]
        except SystemExit:
            print(f"  aviso: no pude resolver {upn} para el rol {rol}; queda sin asignar.")
    return out


# ---------------------------------------------------------------- comandos

def cmd_plans(g):
    """Opcional. El id del plan también se lee de la URL de Planner en el navegador."""
    yo = g.get("/me")
    print(f"Conectado como {yo.get('displayName')} <{yo.get('userPrincipalName')}>\n")
    grupos = g.get("/me/memberOf?$select=id,displayName&$top=100").get("value", [])
    for gr in grupos:
        if gr.get("displayName") is None:
            continue
        try:
            planes = g.get(f"/groups/{gr['id']}/planner/plans").get("value", [])
        except SystemExit:
            continue
        for p in planes:
            print(f"  plan: {p['title']}\n    id: {p['id']}\n    grupo: {gr['displayName']}")


def cmd_init_plan(g, plan_id, filas):
    """Crea los buckets del plan y registra las etiquetas como categorías."""
    existentes = {b["name"]: b["id"] for b in g.get(f"/planner/buckets?$filter=planId eq '{plan_id}'").get("value", [])} \
        if not g.dry_run else {}
    buckets = []
    for f in filas:
        if f["bucket"] and f["bucket"] not in buckets:
            buckets.append(f["bucket"])
    for nombre in buckets:
        if nombre in existentes:
            print(f"  bucket ya existe: {nombre}")
            continue
        g.req("POST", "/planner/buckets", {"name": nombre, "planId": plan_id, "orderHint": " !"})
        print(f"  bucket creado: {nombre}")

    etiquetas = []
    for f in filas:
        for t in (f["etiquetas"] or "").split(","):
            if t and t not in etiquetas:
                etiquetas.append(t)
    etiquetas = etiquetas[:MAX_CATEGORIAS]
    det = g.get(f"/planner/plans/{plan_id}/details") if not g.dry_run else {"@odata.etag": "dry"}
    g.req("PATCH", f"/planner/plans/{plan_id}/details",
          {"categoryDescriptions": {f"category{i+1}": t for i, t in enumerate(etiquetas)}},
          etag=det["@odata.etag"])
    print(f"  {len(etiquetas)} etiquetas registradas como categorías del plan")
    return etiquetas


def _fecha(iso):
    """Planner espera datetime. Se usa mediodía UTC para que no se corra de día en Chile."""
    return f"{iso}T12:00:00Z" if iso else None


def cmd_push(g, plan_id, filas, etiquetas, solo_rutinas=False, limite=None):
    buckets = {b["name"]: b["id"] for b in
               g.get(f"/planner/buckets?$filter=planId eq '{plan_id}'").get("value", [])} \
        if not g.dry_run else {}
    ya_existen = {t["title"] for t in
                  g.get(f"/planner/plans/{plan_id}/tasks?$select=title").get("value", [])} \
        if not g.dry_run else set()
    usuarios = cargar_asignaciones(g)
    cat_idx = {t: f"category{i+1}" for i, t in enumerate(etiquetas)}

    creadas = omitidas = 0
    for f in filas:
        es_rutina = bool(f["recurrencia"])
        if solo_rutinas != es_rutina:
            continue
        if f["tarea"] in ya_existen:
            omitidas += 1
            continue
        if limite and creadas >= limite:
            break

        cuerpo = {"planId": plan_id, "title": f["tarea"][:255],
                  "priority": PRIORIDAD.get(f["prioridad"], 5)}
        if buckets.get(f["bucket"]):
            cuerpo["bucketId"] = buckets[f["bucket"]]
        if f["vencimiento"]:
            cuerpo["dueDateTime"] = _fecha(f["vencimiento"])
        if f["inicio"]:
            cuerpo["startDateTime"] = _fecha(f["inicio"])
        cats = {cat_idx[t]: True for t in (f["etiquetas"] or "").split(",") if t in cat_idx}
        if cats:
            cuerpo["appliedCategories"] = cats
        uid = usuarios.get(f["rol_responsable"])
        if uid:
            cuerpo["assignments"] = {uid: {"@odata.type": "#microsoft.graph.plannerAssignment",
                                           "orderHint": " !"}}
        tarea = g.req("POST", "/planner/tasks", cuerpo)
        creadas += 1

        # Detalle: descripción y checklist (Planner admite hasta 20 ítems).
        items = [i.strip() for i in (f["checklist"] or "").split("|") if i.strip()]
        if len(items) > MAX_CHECKLIST:
            print(f"  aviso: '{f['tarea'][:50]}…' tiene {len(items)} ítems; "
                  f"se cargan los primeros {MAX_CHECKLIST}.")
            items = items[:MAX_CHECKLIST]
        desc = []
        if f["notas"]:
            desc.append(f["notas"])
        if f["recurrencia"]:
            desc.append(f"Recurrencia a configurar en Planner: {f['recurrencia']}")
        if f["rol_revisor"]:
            desc.append(f"Revisor: {f['rol_revisor']}")
        if f["estado"] != "aprobada":
            desc.append("Obligación en BORRADOR: pendiente de visado del especialista tributario.")
        if items or desc:
            detalle = g.get(f"/planner/tasks/{tarea['id']}/details") if not g.dry_run \
                else {"@odata.etag": "dry"}
            g.req("PATCH", f"/planner/tasks/{tarea['id']}/details",
                  {"description": "\n\n".join(desc),
                   "previewType": "checklist" if items else "description",
                   "checklist": {f"{i}": {"@odata.type": "#microsoft.graph.plannerChecklistItem",
                                          "title": txt[:255], "isChecked": False,
                                          "orderHint": " !"}
                                 for i, txt in enumerate(items)}},
                  etag=detalle["@odata.etag"])

    print(f"\n  {creadas} tareas creadas, {omitidas} ya existían.")
    if solo_rutinas and creadas:
        print("  Son las rutinas periódicas y las obligaciones de evento: se crearon como\n"
              "  tareas normales y en Planner hay que marcarles 'Repetir' con la periodicidad\n"
              "  que indica su descripción (Graph v1.0 no expone la recurrencia de Planner).")


def main():
    ap = argparse.ArgumentParser(description="Carga el calendario de cumplimiento en Planner.")
    ap.add_argument("comando", choices=["login", "plans", "init-plan", "push", "push-recurrentes"])
    ap.add_argument("--plan-id")
    ap.add_argument("--client-id", default=DEFAULT_CLIENT_ID)
    ap.add_argument("--auth", choices=["browser", "device", "auto"], default="browser",
                    help="Cómo iniciar sesión. browser (por defecto) evita el device code, "
                         "que suele estar bloqueado por Acceso Condicional.")
    ap.add_argument("--dry-run", action="store_true", help="No escribe nada: solo imprime.")
    ap.add_argument("--limite", type=int, help="Crear como máximo N tareas (para probar).")
    ap.add_argument("--csv", type=Path, default=CSV_PATH)
    ap.add_argument("--con-grupos", action="store_true",
                    help="Pide también permiso para listar grupos (necesario solo para `plans`; "
                         "suele requerir consentimiento de administrador).")
    args = ap.parse_args()

    if args.comando == "login":
        login(args.client_id, scopes=SCOPES_GRUPOS if args.con_grupos else SCOPES,
              auth_mode=args.auth)
        print("Sesión guardada en .plannerctl/token_cache.bin")
        return

    if not args.csv.exists():
        sys.exit(f"No existe {args.csv}. Genera el calendario con: python build_calendario.py")
    with args.csv.open(encoding="utf-8") as fh:
        filas = list(csv.DictReader(fh))

    token = "dry-run" if args.dry_run else login(
        args.client_id, interactive=False,
        scopes=SCOPES_GRUPOS if args.comando == "plans" else SCOPES)
    g = Graph(token, dry_run=args.dry_run)

    if args.comando == "plans":
        if args.dry_run:
            sys.exit("`plans` necesita conexión real: no tiene sentido en dry-run.")
        cmd_plans(g)
        return

    if not args.plan_id and not args.dry_run:
        sys.exit("Falta --plan-id. Obtenlo con: python plannerctl.py plans")
    plan_id = args.plan_id or "DRY-PLAN-ID"

    if args.comando == "init-plan":
        cmd_init_plan(g, plan_id, filas)
    else:
        etiquetas = cmd_init_plan(g, plan_id, filas) if args.dry_run else [
            v for v in (g.get(f"/planner/plans/{plan_id}/details")
                        .get("categoryDescriptions") or {}).values() if v]
        cmd_push(g, plan_id, filas, etiquetas,
                 solo_rutinas=(args.comando == "push-recurrentes"), limite=args.limite)


if __name__ == "__main__":
    main()
