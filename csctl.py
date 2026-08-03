#!/usr/bin/env python3
"""csctl — CLI para conectar con Microsoft Copilot Studio (vía Dataverse Web API).

Permite crear y actualizar un agente conversacional de Copilot Studio desde
este repositorio: autenticación interactiva, creación del bot, carga de
tópicos definidos en YAML y publicación.

Uso típico:
    python csctl.py login --env-url https://TUORG.crm2.dynamics.com --auth browser
    python csctl.py create-agent
    python csctl.py push-topics
    python csctl.py list-topics
    python csctl.py publish
"""

import argparse
import json
import re
import sys
import uuid
from pathlib import Path

try:
    import msal
    import requests
    import yaml
except ImportError as e:
    sys.exit(f"Falta una dependencia: {e.name}. Instala con: pip install -r requirements.txt")

REPO_ROOT = Path(__file__).resolve().parent
STATE_DIR = REPO_ROOT / ".csctl"
CONFIG_FILE = STATE_DIR / "config.json"
TOKEN_CACHE_FILE = STATE_DIR / "token_cache.bin"
STATE_FILE = STATE_DIR / "state.json"
AGENT_CONFIG = REPO_ROOT / "agent" / "agent.yaml"
TOPICS_DIR = REPO_ROOT / "agent" / "topics"

API = "/api/data/v9.2"

# Client id público de Microsoft para Dataverse (usado en los ejemplos oficiales
# de la Web API). Es multi-tenant y ya está registrado por Microsoft, así que NO
# necesitas suscripción de Azure ni registrar una app propia.
DEFAULT_CLIENT_ID = "51f81489-12ee-4a9e-aaae-a2591f45987d"
# Alternativa: client id de Power Platform CLI (pac), por si tu tenant bloquea el anterior.
PAC_CLIENT_ID = "9cee029c-6210-4654-90bb-17e6e9d36617"

# componenttype 9 = Tópico (formato moderno YAML / "topic v2") en la tabla botcomponent
COMPONENT_TYPE_TOPIC = 9

DEFAULT_LANGUAGE = 1034  # español (Copilot Studio no acepta variantes regionales)
# LCIDs que acepta la tabla 'bot' de Dataverse.
ACCEPTED_LANGUAGES = {
    1033, 1034, 1046, 1036, 1043, 1044, 1030, 1053, 1040, 1031, 2052, 1028,
    1025, 1041, 1042, 1081, 1057, 1049, 1045, 1055, 1054, 1035, 1032, 1029,
    2057, 3084, 21514, 3081, 1037, 2070, 20490, 1038, 1058, 1063, 1048, 1062,
    1061, 1060, 1066, 1050, 2074, 1026, 1051, 1027, 3098, 1069, 1110, 1087,
    1086, 5129,
}


# ---------------------------------------------------------------- utilidades

def load_json(path: Path, default=None):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default if default is not None else {}


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_config():
    cfg = load_json(CONFIG_FILE)
    if not cfg.get("env_url") or not cfg.get("client_id"):
        sys.exit("No hay configuración. Ejecuta primero:\n"
                 "  python csctl.py login --env-url https://TUORG.crm2.dynamics.com")
    return cfg


def _try_device_flow(app, scopes):
    """Inicia el device code flow. Devuelve None si el tenant lo rechaza."""
    flow = app.initiate_device_flow(scopes=scopes)
    if "user_code" not in flow:
        print(f"No se pudo iniciar el device flow: {flow.get('error_description', flow)}")
        return None
    print("\n=== AUTENTICACIÓN REQUERIDA ===")
    print(flow["message"])  # contiene URL y código
    print("================================\n")
    return app.acquire_token_by_device_flow(flow)


def get_token(cfg, interactive=False, auth_mode="auto"):
    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_FILE.exists():
        cache.deserialize(TOKEN_CACHE_FILE.read_text(encoding="utf-8"))

    app = msal.PublicClientApplication(
        cfg["client_id"],
        authority=f"https://login.microsoftonline.com/{cfg.get('tenant', 'organizations')}",
        token_cache=cache,
    )
    scopes = [cfg["env_url"].rstrip("/") + "/.default"]

    result = None
    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(scopes, account=accounts[0])

    if not result and interactive:
        if auth_mode in ("device", "auto"):
            result = _try_device_flow(app, scopes)
            # Muchos tenants bloquean el device code flow por Acceso Condicional.
            # En ese caso el navegador local suele sí cumplir la política.
            if auth_mode == "auto" and (not result or "access_token" not in result):
                print("\nEl flujo de código de dispositivo fue rechazado "
                      "(política de tu organización).")
                print("Reintentando con el navegador local...\n")
                result = app.acquire_token_interactive(scopes=scopes)
        else:
            # Abre el navegador local; el client id público ya tiene http://localhost registrado.
            result = app.acquire_token_interactive(scopes=scopes)

    if not result or "access_token" not in result:
        detail = result.get("error_description", "sin sesión guardada") if result else "sin sesión guardada"
        hint = "Ejecuta: python csctl.py login"
        if interactive:
            hint = ("Alternativas, en orden:\n"
                    "  1) python csctl.py login --env-url ... --auth browser\n"
                    f"  2) python csctl.py login --env-url ... --client-id {PAC_CLIENT_ID} --auth browser\n"
                    "  3) Registrar tu propia app (ver docs/configuracion-acceso.md)\n"
                    "  4) Sin CLI: crear el agente desde la web (ver docs/plan-b-manual.md)\n"
                    "\nSi el mensaje habla de políticas o permisos del administrador, es\n"
                    "Acceso Condicional de tu organización: revisa docs/acceso-condicional.md")
        sys.exit(f"No hay token válido ({detail}).\n{hint}")

    if cache.has_state_changed:
        TOKEN_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        TOKEN_CACHE_FILE.write_text(cache.serialize(), encoding="utf-8")
    return result["access_token"]


def api_call(cfg, method, path, payload=None):
    token = get_token(cfg)
    url = cfg["env_url"].rstrip("/") + API + path
    headers = {
        "Authorization": f"Bearer {token}",
        "OData-MaxVersion": "4.0",
        "OData-Version": "4.0",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
    }
    resp = requests.request(method, url, headers=headers, json=payload, timeout=60)
    if resp.status_code >= 400:
        sys.exit(f"Error {resp.status_code} en {method} {path}:\n{resp.text}")
    return resp


def load_agent_config():
    if not AGENT_CONFIG.exists():
        sys.exit(f"No existe {AGENT_CONFIG}")
    return yaml.safe_load(AGENT_CONFIG.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ comandos

def cmd_login(args):
    cfg = {"env_url": args.env_url.rstrip("/"), "client_id": args.client_id or DEFAULT_CLIENT_ID,
           "tenant": args.tenant or "organizations"}
    save_json(CONFIG_FILE, cfg)
    if not args.client_id:
        print("Usando el client id público de Microsoft para Dataverse (no requiere Azure).")
    get_token(cfg, interactive=True, auth_mode=args.auth)
    print("Sesión iniciada y guardada en .csctl/")


def cmd_whoami(args):
    cfg = load_config()
    data = api_call(cfg, "GET", "/WhoAmI").json()
    print(json.dumps(data, indent=2))


def cmd_list_agents(args):
    cfg = load_config()
    data = api_call(cfg, "GET", "/bots?$select=botid,name,schemaname,statecode&$orderby=name").json()
    for bot in data.get("value", []):
        print(f"{bot['botid']}  {bot['name']}  ({bot['schemaname']})")
    if not data.get("value"):
        print("No hay agentes en este entorno.")


def cmd_create_agent(args):
    cfg = load_config()
    agent = load_agent_config()
    lang = agent.get("language", DEFAULT_LANGUAGE)
    if lang not in ACCEPTED_LANGUAGES:
        sys.exit(f"El idioma {lang} no es válido para Copilot Studio. "
                 f"Para español usa 1034 (no acepta variantes regionales).")

    existing = api_call(cfg, "GET",
                        f"/bots?$select=botid,name&$filter=schemaname eq '{agent['schemaName']}'"
                        ).json().get("value", [])
    if existing and not args.force:
        sys.exit(f"Ya existe un agente con schemaname '{agent['schemaName']}' "
                 f"(botid={existing[0]['botid']}).\n"
                 "Usa ese id con --bot-id en push-topics, o crea otro cambiando "
                 "schemaName en agent/agent.yaml, o repite con --force.")

    payload = {
        "name": agent["name"],
        "schemaname": agent["schemaName"],
        "language": lang,
    }
    resp = api_call(cfg, "POST", "/bots", payload)
    # El id viene en el header OData-EntityId: .../bots(<guid>)
    entity_id = resp.headers.get("OData-EntityId", "")
    bot_id = entity_id.split("(")[-1].rstrip(")")
    state = load_json(STATE_FILE)
    state["bot_id"] = bot_id
    save_json(STATE_FILE, state)
    print(f"Agente creado: {agent['name']} (botid={bot_id})")
    print("Ahora ejecuta: python csctl.py push-topics")


def _parent_bot_navprop(cfg):
    """Descubre el nombre real de la propiedad de navegación botcomponent -> bot.

    El nombre varía entre versiones del entorno, así que se consulta a los
    metadatos en vez de asumirlo. El resultado se cachea en .csctl/state.json.
    """
    state = load_json(STATE_FILE)
    if state.get("parent_navprop"):
        return state["parent_navprop"]

    q = ("/EntityDefinitions(LogicalName='botcomponent')/ManyToOneRelationships"
         "?$select=ReferencingAttribute,ReferencedEntity,ReferencingEntityNavigationPropertyName")
    rels = api_call(cfg, "GET", q).json().get("value", [])
    match = next((r for r in rels
                  if r.get("ReferencedEntity") == "bot"
                  and r.get("ReferencingAttribute") == "parentbotid"), None)
    if not match:
        candidates = [r for r in rels if r.get("ReferencedEntity") == "bot"]
        sys.exit("No se encontró la relación botcomponent->bot en los metadatos.\n"
                 f"Candidatas: {json.dumps(candidates, indent=2)}")

    navprop = match["ReferencingEntityNavigationPropertyName"]
    state["parent_navprop"] = navprop
    save_json(STATE_FILE, state)
    print(f"Propiedad de navegación detectada: {navprop}")
    return navprop


def _find_topic(cfg, bot_id, schema_name):
    q = (f"/botcomponents?$select=botcomponentid&$filter=_parentbotid_value eq {bot_id} "
         f"and schemaname eq '{schema_name}'")
    rows = api_call(cfg, "GET", q).json().get("value", [])
    return rows[0]["botcomponentid"] if rows else None


def cmd_push_topics(args):
    cfg = load_config()
    agent = load_agent_config()
    state = load_json(STATE_FILE)
    bot_id = args.bot_id or state.get("bot_id")
    if not bot_id:
        sys.exit("No conozco el bot. Usa --bot-id o ejecuta create-agent primero.")

    files = sorted(TOPICS_DIR.glob("*.yaml"))
    if not files:
        sys.exit(f"No hay tópicos en {TOPICS_DIR}")

    navprop = _parent_bot_navprop(cfg)
    prefix = agent["schemaName"].split("_")[0]
    locales = set()
    for f in files:
        topic = yaml.safe_load(f.read_text(encoding="utf-8"))
        schema_name = f"{prefix}_topic_{topic['schemaSuffix']}"
        payload = {
            "name": topic["name"],
            "componenttype": COMPONENT_TYPE_TOPIC,
            "data": topic["definition"],
            "language": agent.get("language", DEFAULT_LANGUAGE),
        }
        existing = _find_topic(cfg, bot_id, schema_name)
        if existing:
            api_call(cfg, "PATCH", f"/botcomponents({existing})", payload)
            print(f"Actualizado: {topic['name']}")
        else:
            payload["schemaname"] = schema_name
            payload["botcomponentid"] = str(uuid.uuid4())
            payload[f"{navprop}@odata.bind"] = f"/bots({bot_id})"
            api_call(cfg, "POST", "/botcomponents", payload)
            print(f"Creado: {topic['name']}")
        locales.add(schema_name)

    if args.prune:
        # Solo toca los componentes que gestiona este repo ({prefix}_topic_*).
        # Los tópicos de sistema usan otro patrón y nunca se borran.
        q = (f"/botcomponents?$select=botcomponentid,name,schemaname"
             f"&$filter=_parentbotid_value eq {bot_id} and componenttype eq {COMPONENT_TYPE_TOPIC}")
        for r in api_call(cfg, "GET", q).json().get("value", []):
            sn = r.get("schemaname") or ""
            if sn.startswith(f"{prefix}_topic_") and sn not in locales:
                api_call(cfg, "DELETE", f"/botcomponents({r['botcomponentid']})")
                print(f"Eliminado (ya no está en el repo): {r['name']}")

    print("Tópicos sincronizados. Ejecuta: python csctl.py publish")


def _auth_attributes(cfg):
    """Atributos de autenticación de la tabla bot, descubiertos desde metadatos."""
    q = ("/EntityDefinitions(LogicalName='bot')/Attributes"
         "?$select=LogicalName,AttributeType&$filter=contains(LogicalName,'auth')")
    return api_call(cfg, "GET", q).json().get("value", [])


def _picklist_options(cfg, attr):
    q = (f"/EntityDefinitions(LogicalName='bot')/Attributes(LogicalName='{attr}')"
         "/Microsoft.Dynamics.CRM.PicklistAttributeMetadata?$expand=OptionSet($select=Options)")
    try:
        meta = api_call(cfg, "GET", q).json()
    except SystemExit:
        return []
    opts = (meta.get("OptionSet") or {}).get("Options") or []
    salida = []
    for o in opts:
        etiqueta = (((o.get("Label") or {}).get("UserLocalizedLabel") or {}).get("Label")
                    or str(o.get("Value")))
        salida.append((o.get("Value"), etiqueta))
    return salida


def cmd_auth(args):
    """Inspecciona o fija la configuración de autenticación del agente.

    Un agente creado por la Web API queda sin esta configuración y el panel
    de pruebas falla con AuthenticationNotConfigured.
    """
    cfg = load_config()
    state = load_json(STATE_FILE)
    bot_id = args.bot_id or state.get("bot_id")
    if not bot_id:
        sys.exit("No conozco el bot. Usa --bot-id o ejecuta create-agent primero.")

    attrs = [a["LogicalName"] for a in _auth_attributes(cfg)]
    if not attrs:
        sys.exit("No se encontraron atributos de autenticación en la tabla bot.")

    if args.set is None:
        print("Atributos de autenticación de la tabla 'bot':")
        for a in attrs:
            print(f"  - {a}")
        actual = api_call(cfg, "GET",
                          f"/bots({bot_id})?$select={','.join(attrs)}").json()
        print(f"\nValores actuales del agente {bot_id}:")
        for a in attrs:
            print(f"  {a} = {actual.get(a)!r}")
        for a in attrs:
            opciones = _picklist_options(cfg, a)
            if opciones:
                print(f"\nOpciones válidas de {a}:")
                for val, etiqueta in opciones:
                    print(f"  {val} = {etiqueta}")
        print(f"\nPara fijarlo:  python csctl.py auth --attr {attrs[0]} --set <valor>")
        print("Después publica de nuevo: python csctl.py publish")
        return

    attr = args.attr or "authenticationmode"
    api_call(cfg, "PATCH", f"/bots({bot_id})", {attr: args.set})
    print(f"{attr} = {args.set} aplicado al agente {bot_id}.")
    print("Publica de nuevo para que tome efecto: python csctl.py publish")


def cmd_list_topics(args):
    """Solo lectura: muestra los componentes de un agente sin modificarlo."""
    cfg = load_config()
    state = load_json(STATE_FILE)
    bot_id = args.bot_id or state.get("bot_id")
    if not bot_id:
        sys.exit("No conozco el bot. Usa --bot-id o ejecuta create-agent primero.")

    q = (f"/botcomponents?$select=name,schemaname,componenttype"
         f"&$filter=_parentbotid_value eq {bot_id}&$orderby=name")
    rows = api_call(cfg, "GET", q).json().get("value", [])
    if not rows:
        print("Este agente no tiene componentes.")
        return
    for r in rows:
        tipo = "tópico" if r.get("componenttype") == COMPONENT_TYPE_TOPIC else f"tipo {r.get('componenttype')}"
        print(f"[{tipo}] {r['name']}  ({r['schemaname']})")
    print(f"\nTotal: {len(rows)} componente(s).")

    if args.dump:
        dump_dir = REPO_ROOT / "dump" / bot_id
        dump_dir.mkdir(parents=True, exist_ok=True)
        full = api_call(cfg, "GET", f"/botcomponents?$filter=_parentbotid_value eq {bot_id}").json()
        for r in full.get("value", []):
            name = re.sub(r"[^A-Za-z0-9_.-]", "_", r.get("schemaname") or r["botcomponentid"])
            (dump_dir / f"{name}.yaml").write_text(r.get("data") or "", encoding="utf-8")
        print(f"Contenido volcado en {dump_dir}")


def cmd_publish(args):
    cfg = load_config()
    state = load_json(STATE_FILE)
    bot_id = args.bot_id or state.get("bot_id")
    if not bot_id:
        sys.exit("No conozco el bot. Usa --bot-id o ejecuta create-agent primero.")
    try:
        api_call(cfg, "POST", f"/bots({bot_id})/Microsoft.Dynamics.CRM.PvaPublish", {})
    except SystemExit as e:
        if "409" in str(e) or "Conflict" in str(e):
            print(str(e), file=sys.stderr)
            sys.exit(
                "\nUn 409 al publicar suele significar que el agente todavía no tiene\n"
                "contenido publicable, o que su aprovisionamiento no ha terminado.\n"
                "Qué hacer:\n"
                "  1) Ejecuta primero push-topics y reintenta.\n"
                "  2) Espera 1-2 minutos tras crear el agente (el aprovisionamiento\n"
                "     es asíncrono) y reintenta.\n"
                "  3) Abre el agente en https://copilotstudio.microsoft.com y publica\n"
                "     desde ahí una primera vez; después el CLI suele funcionar."
            )
        raise
    print("Publicación iniciada. Revisa el estado en Copilot Studio.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("login", help="Autenticarse contra el entorno")
    sp.add_argument("--env-url", required=True, help="URL Dataverse, p.ej. https://org.crm2.dynamics.com")
    sp.add_argument("--client-id", help=f"Client id propio (por defecto usa el público {DEFAULT_CLIENT_ID})")
    sp.add_argument("--auth", choices=["auto", "device", "browser"], default="auto",
                    help="auto: intenta device code y cae al navegador si el tenant lo bloquea "
                         "(por defecto). device: solo código. browser: solo navegador local.")
    sp.add_argument("--tenant", help="Tenant ID (opcional)")
    sp.set_defaults(func=cmd_login)

    sub.add_parser("whoami", help="Verificar la sesión").set_defaults(func=cmd_whoami)
    sub.add_parser("list-agents", help="Listar agentes del entorno").set_defaults(func=cmd_list_agents)
    sp = sub.add_parser("create-agent", help="Crear el agente definido en agent/agent.yaml")
    sp.add_argument("--force", action="store_true", help="Crear aunque ya exista uno con ese schemaname")
    sp.set_defaults(func=cmd_create_agent)

    sp = sub.add_parser("push-topics", help="Crear/actualizar tópicos desde agent/topics/")
    sp.add_argument("--bot-id", help="Bot id si no usaste create-agent")
    sp.add_argument("--prune", action="store_true",
                    help="Eliminar del agente los tópicos gestionados por el repo "
                         "que ya no existen localmente (no toca los de sistema)")
    sp.set_defaults(func=cmd_push_topics)

    sp = sub.add_parser("auth", help="Ver o fijar la configuración de autenticación del agente")
    sp.add_argument("--bot-id", help="Bot id si no usaste create-agent")
    sp.add_argument("--attr", help="Atributo a modificar (por defecto authenticationmode)")
    sp.add_argument("--set", type=int, help="Valor a fijar; sin este flag solo muestra")
    sp.set_defaults(func=cmd_auth)

    sp = sub.add_parser("list-topics", help="Ver los componentes de un agente (solo lectura)")
    sp.add_argument("--bot-id", help="Bot id a inspeccionar")
    sp.add_argument("--dump", action="store_true", help="Guardar el contenido en dump/<botid>/")
    sp.set_defaults(func=cmd_list_topics)

    sp = sub.add_parser("publish", help="Publicar el agente")
    sp.add_argument("--bot-id", help="Bot id si no usaste create-agent")
    sp.set_defaults(func=cmd_publish)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
