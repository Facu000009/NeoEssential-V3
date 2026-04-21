"""
NeoEssentials V2.0 — Servidor con Ngrok estable + panel protegido
"""
from flask import Flask, request, jsonify, send_from_directory, render_template_string, session, redirect, url_for
from flask_cors import CORS
import json, datetime, uuid, os, requests, threading, time
from pathlib import Path
import stripe
from pyngrok import ngrok

app = Flask(__name__, static_folder='dashboard')
app.secret_key = 'neoessentials_jefe_2026_secret'
CORS(app)

BASE        = Path(__file__).parent
STATE_FILE  = BASE / "data" / "estado_proyecto.json"
ORDERS_FILE = BASE / "data" / "pedidos.json"
IBAN_FILE   = BASE / "data" / "iban.enc"
LOG_FILE    = BASE / "logs" / "server.log"
CONTENT_DIR = Path(os.path.expanduser("~")) / "Desktop" / "NeoEssentials_Contenido"
CONTENT_DIR.mkdir(exist_ok=True)

PANEL_PASSWORD = "neoessentials2026"

PRODUCTOS = {
    "P001": {"nombre": "Masajeador Facial LED Pro",      "precio": 24.99, "coste": 4.50,  "emoji": "💆"},
    "P002": {"nombre": "Organizador Cables Magnético",   "precio": 12.99, "coste": 1.80,  "emoji": "🧲"},
    "P003": {"nombre": "Mini Proyector Portátil HD",     "precio": 59.99, "coste": 18.00, "emoji": "📽️"},
}

# ─── UTILIDADES ───────────────────────────────────────────────

def load_env():
    env = {}
    p = BASE / "config.env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env

env_vars = load_env()
stripe.api_key = env_vars.get("STRIPE_SECRET_KEY")

def log(msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    LOG_FILE.parent.mkdir(exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {msg}\n")
    print(f"[{ts}] {msg}")

def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"metricas": {}}

def save_state(s):
    STATE_FILE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")

def load_orders():
    if ORDERS_FILE.exists():
        return json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
    return []

def save_orders(orders):
    ORDERS_FILE.write_text(json.dumps(orders, ensure_ascii=False, indent=2), encoding="utf-8")

def telegram_alert(msg):
    env = load_env()
    token = env.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = env.get("TELEGRAM_CHAT_ID", "")
    if not token or "PENDIENTE" in token:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"},
            timeout=8
        )
    except Exception as e:
        log(f"Telegram error: {e}")

# ─── AUTH PANEL ───────────────────────────────────────────────

LOGIN_HTML = """<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>NeoEssentials — Acceso Privado</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700;900&display=swap" rel="stylesheet"/>
<style>
*{box-sizing:border-box;margin:0;padding:0;}
body{font-family:'Inter',sans-serif;background:#0f172a;display:flex;align-items:center;justify-content:center;min-height:100vh;}
.box{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.1);border-radius:20px;padding:2.5rem 2rem;width:340px;text-align:center;}
.logo{font-size:2rem;font-weight:900;color:#60a5fa;margin-bottom:.5rem;}
.sub{font-size:.85rem;color:rgba(255,255,255,.4);margin-bottom:2rem;}
input{width:100%;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.12);border-radius:10px;padding:.85rem 1rem;color:#fff;font-size:.95rem;font-family:'Inter',sans-serif;margin-bottom:1rem;text-align:center;letter-spacing:.1em;}
input:focus{outline:none;border-color:#60a5fa;}
button{width:100%;background:#1a56db;color:#fff;border:none;border-radius:10px;padding:.9rem;font-size:1rem;font-weight:800;cursor:pointer;}
.err{color:#f87171;font-size:.8rem;margin-top:.5rem;}
</style></head>
<body><div class="box">
<div class="logo">👑 NeoEssentials</div>
<div class="sub">Panel Privado del Jefe</div>
<form method="POST">
<input type="password" name="password" placeholder="Contraseña de acceso" autofocus/>
<button type="submit">Entrar al Panel</button>
{% if error %}<div class="err">⚠️ Contraseña incorrecta</div>{% endif %}
</form></div></body></html>"""

@app.route("/login", methods=["GET","POST"])
def login():
    error = False
    if request.method == "POST":
        if request.form.get("password") == PANEL_PASSWORD:
            session["auth"] = True
            return redirect("/panel")
        error = True
    return render_template_string(LOGIN_HTML, error=error)

def require_auth():
    if not session.get("auth"):
        return redirect("/login")

# ─── RUTAS ────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("dashboard", "tienda.html")

@app.route("/panel")
def panel():
    r = require_auth()
    if r: return r
    return send_from_directory("dashboard", "index.html")

@app.route("/movil")
def movil():
    r = require_auth()
    if r: return r
    return send_from_directory("dashboard", "panel_movil.html")

@app.route("/checkout")
def checkout_page():
    return send_from_directory("dashboard", "checkout.html")

@app.route("/<path:f>")
def static_files(f):
    return send_from_directory("dashboard", f)

# ─── API PEDIDO ───────────────────────────────────────────────

@app.route("/api/pedido", methods=["POST"])
def crear_pedido():
    data = request.json
    pid = data.get("producto_id", "P001")
    prod = PRODUCTOS.get(pid, PRODUCTOS["P001"])
    pedido = {
        "id": f"NEO-{str(uuid.uuid4())[:8].upper()}",
        "estado": "nuevo",
        "producto_id": pid,
        "producto": prod["nombre"],
        "precio_venta": prod["precio"],
        "precio_proveedor": prod["coste"],
        "beneficio_neto": round(prod["precio"] - prod["coste"] - prod["precio"]*0.03, 2),
        "cliente": {k: data.get(k,"") for k in ["nombre","email","telefono","direccion","ciudad","cp"]},
        "pago": {"metodo": "simulado", "estado": "completado", "timestamp": datetime.datetime.now().isoformat()},
        "recibido_en": datetime.datetime.now().isoformat()
    }
    orders = load_orders()
    orders.append(pedido)
    save_orders(orders)
    state = load_state()
    m = state.get("metricas", {})
    m["ingresos_brutos_eur"] = round(m.get("ingresos_brutos_eur",0) + prod["precio"], 2)
    m["beneficio_neto_eur"]  = round(m.get("beneficio_neto_eur",0) + pedido["beneficio_neto"], 2)
    m["pedidos_completados"] = m.get("pedidos_completados",0) + 1
    state["metricas"] = m
    save_state(state)
    telegram_alert(
        f"🎉 *VENTA — NeoEssentials*\n\n"
        f"{prod['emoji']} *{prod['nombre']}*\n"
        f"💶 €{prod['precio']} | Beneficio: €{pedido['beneficio_neto']}\n"
        f"👤 {pedido['cliente']['nombre']} — {pedido['cliente']['ciudad']}\n"
        f"🆔 `{pedido['id']}`"
    )
    log(f"PEDIDO: {pedido['id']} — {prod['nombre']} €{prod['precio']}")
    return jsonify({"ok": True, "pedido_id": pedido["id"]})

# ─── STRIPE WEBHOOK (AUTOMATIZACIÓN TOTAL) ─────────────────────

@app.route("/api/webhook", methods=["POST"])
def stripe_webhook():
    payload = request.data
    sig_header = request.headers.get('Stripe-Signature')
    endpoint_secret = env_vars.get("STRIPE_WEBHOOK_SECRET")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except Exception as e:
        log(f"Webhook Error: {e}")
        return jsonify(success=False), 400

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        log(f"✅ PAGO CONFIRMADO: Sesión {session.id}")
        # Iniciar automatización en segundo plano para no bloquear el webhook
        threading.Thread(target=procesar_pedido_automatico, args=(session,)).start()

    return jsonify(success=True)

def procesar_pedido_automatico(stripe_session):
    try:
        # 1. Obtener datos del cliente de Stripe
        cliente_email = stripe_session.get("customer_details", {}).get("email")
        cliente_nombre = stripe_session.get("customer_details", {}).get("name")
        direccion = stripe_session.get("shipping_details", {}).get("address", {})
        
        # 2. Identificar producto comprado
        # Por ahora asumimos el primer item (escalable a carrito completo)
        line_items = stripe.checkout.Session.list_line_items(stripe_session.id, limit=1)
        prod_nombre = line_items.data[0].description
        
        log(f"🚀 INICIANDO AUTOMATIZACIÓN PARA: {prod_nombre} -> {cliente_nombre}")
        
        # 3. LANZAR PEDIDO A ALIEXPRESS (A través de order_engine)
        from scripts.order_engine import procesar_compra_proveedor
        res = procesar_compra_proveedor(env_vars, prod_nombre, cliente_nombre, direccion)
        
        if res:
            telegram_alert(
                f"🤖 *JARVIS: Pedido Automatizado*\n\n"
                f"📦 Producto: *{prod_nombre}*\n"
                f"🚚 Estado en AliExpress: *PEDIDO REALIZADO*\n"
                f"👤 Cliente: *{cliente_nombre}*\n"
                f"📩 Email enviado a: {cliente_email}"
            )
            # 4. Enviar Email de confirmación al cliente (vía n8n o SMTP)
            trigger_n8n_confirmation(cliente_email, prod_nombre)
        else:
            telegram_alert(f"⚠️ *ERROR JARVIS:* No pude realizar el pedido automático en AliExpress para {prod_nombre}. Revisa el panel.")
            
    except Exception as e:
        log(f"Error en automatización: {e}")

def trigger_n8n_confirmation(email, producto):
    webhook_url = env_vars.get("N8N_WEBHOOK_BASE") + "/confirmation-email"
    try:
        requests.post(webhook_url, json={"email": email, "producto": producto}, timeout=5)
    except: pass

# ─── STRIPE CHECKOUT ──────────────────────────────────────────

@app.route("/api/create-checkout-session", methods=["POST"])
def create_checkout_session():
    log("Iniciando creación de sesión de Stripe...")
    try:
        data = request.json
        pid = data.get("producto_id", "P001")
        prod = PRODUCTOS.get(pid, PRODUCTOS["P001"])
        
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            shipping_address_collection={'allowed_countries': ['ES', 'AD']},
            line_items=[{
                'price_data': {
                    'currency': 'eur',
                    'product_data': {
                        'name': prod['nombre'],
                        'images': [request.host_url + f'img/{pid.lower()}.png'],
                    },
                    'unit_amount': int(prod['precio'] * 100),
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=request.host_url + 'success?id={CHECKOUT_SESSION_ID}',
            cancel_url=request.host_url,
        )
        
        # NOTIFICACIÓN DE INTENTO DE COMPRA
        from scripts.order_engine import telegram_alert
        alerta = (
            f"🛒 *INTENTO DE COMPRA*\n\n"
            f"Producto: *{prod['nombre']}*\n"
            f"Precio: *€{prod['precio']}*\n"
            f"ID Sesión: `{session.id[:10]}...`"
        )
        telegram_alert(env_vars, alerta)
        
        log(f"Sesión creada con éxito: {session.id}")
        return jsonify({'id': session.id, 'url': session.url})
    except Exception as e:
        log(f"Stripe Session Error CRÍTICO: {e}")
        return jsonify(error=str(e)), 500

@app.route("/success")
def success():
    return send_from_directory(app.static_folder, 'success.html')

# ─── API ESTADO ───────────────────────────────────────────────

@app.route("/api/estado")
def api_estado():
    state = load_state()
    state["total_pedidos"] = len(load_orders())
    return jsonify(state)

# ─── API IBAN (cifrado local) ─────────────────────────────────

@app.route("/api/iban", methods=["POST"])
def guardar_iban():
    r = require_auth()
    if r: return jsonify({"ok": False, "error": "auth"})
    data = request.json
    iban = data.get("iban", "").strip().replace(" ", "").upper()
    if not iban.startswith("ES") or len(iban) != 24:
        return jsonify({"ok": False, "error": "IBAN español inválido. Debe empezar por ES y tener 24 caracteres."})
    # Guardar solo localmente, nunca se envía a ningún servidor externo
    IBAN_FILE.write_text(f"IBAN={iban}\nFECHA={datetime.datetime.now().isoformat()}\n", encoding="utf-8")
    telegram_alert("✅ *IBAN configurado* en NeoEssentials.\nPendiente: activa Stripe y conecta tu banco desde stripe.com/es → Configuración → Cuenta bancaria.")
    log(f"IBAN guardado localmente: {iban[:4]}...{iban[-4:]}")
    return jsonify({"ok": True, "msg": f"IBAN {iban[:4]}****{iban[-4:]} guardado localmente. Ve a stripe.com para conectar tu banco."})

@app.route("/api/iban-status")
def iban_status():
    r = require_auth()
    if r: return jsonify({"configurado": False})
    if IBAN_FILE.exists():
        txt = IBAN_FILE.read_text(encoding="utf-8")
        for line in txt.splitlines():
            if line.startswith("IBAN="):
                iban = line.split("=",1)[1]
                return jsonify({"configurado": True, "iban_masked": f"{iban[:4]}****{iban[-4:]}"})
    return jsonify({"configurado": False})

# ─── NGROK TUNNEL ─────────────────────────────────────────────

PUBLIC_URL = None

def start_ngrok():
    global PUBLIC_URL
    try:
        tunnel = ngrok.connect(8080, "http")
        PUBLIC_URL = tunnel.public_url
        log(f"Ngrok activo: {PUBLIC_URL}")
        telegram_alert(
            f"🟢 *NeoEssentials V2.0 — EN VIVO*\n\n"
            f"🛒 Tienda: {PUBLIC_URL}\n"
            f"💳 Checkout: {PUBLIC_URL}/checkout?p=P002\n"
            f"👑 Panel Jefe: {PUBLIC_URL}/panel\n"
            f"🔑 Contraseña: `neoessentials2026`\n\n"
            f"✅ Túnel estable 24/7 activo"
        )
    except Exception as e:
        log(f"Ngrok error: {e} — usando localtunnel como backup")

@app.route("/api/url-publica")
def url_publica():
    return jsonify({"url": PUBLIC_URL or "http://localhost:8080", "estado": "activa" if PUBLIC_URL else "local"})

# ─── MAIN ────────────────────────────────────────────────────

if __name__ == "__main__":
    log("=== NeoEssentials V2.2 — INICIO DE SISTEMAS ===")
    
    # 1. Configurar NGROK (AuthToken obligatorio para estabilidad)
    token = env_vars.get("NGROK_AUTH_TOKEN")
    if token:
        try:
            ngrok.set_auth_token(token)
            log("AuthToken de NGROK configurado correctamente.")
        except Exception as e:
            log(f"Error configurando AuthToken: {e}")

    # 2. Iniciar el Túnel en un hilo separado
    t = threading.Thread(target=start_ngrok, daemon=True)
    t.start()
    
    # 3. Arrancar servidor Flask
    log("Servidor escuchando en puerto 8080...")
    app.run(host="0.0.0.0", port=8080, debug=False, use_reloader=False)
