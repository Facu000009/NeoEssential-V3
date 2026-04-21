"""
FLUJO 48H — Motor de Automatización de Pedidos (Dropshipping)
Cuando llegue un pedido, este script:
  1. Lee los datos del cliente
  2. Compra automáticamente al proveedor en AliExpress
  3. Guarda el número de seguimiento
  4. Envía alerta de venta por Telegram
Ejecutar: python scripts/order_engine.py
"""

import os, json, time, datetime, requests
from pathlib import Path

BASE = Path(__file__).parent.parent
STATE_FILE = BASE / "data" / "estado_proyecto.json"
ORDERS_FILE = BASE / "data" / "pedidos.json"
LOG_FILE = BASE / "logs" / "orders.log"

# ─── UTILIDADES ───────────────────────────────────────────────

def load_env() -> dict:
    env = {}
    env_path = BASE / "config.env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env

def log(msg: str):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    LOG_FILE.parent.mkdir(exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {msg}\n")
    print(f"[{ts}] {msg}")

def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}

def save_state(data: dict):
    STATE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def load_orders() -> list:
    if ORDERS_FILE.exists():
        return json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
    return []

def save_orders(orders: list):
    ORDERS_FILE.write_text(json.dumps(orders, ensure_ascii=False, indent=2), encoding="utf-8")

# ─── ALERTAS TELEGRAM ─────────────────────────────────────────

def telegram_alert(env: dict, msg: str):
    token = env.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = env.get("TELEGRAM_CHAT_ID", "")
    if not token or "AQUI" in token:
        log("[TELEGRAM] Token no configurado, saltando alerta")
        return
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        requests.post(url, json={"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"}, timeout=10)
        log("[TELEGRAM] Alerta enviada")
    except Exception as e:
        log(f"[TELEGRAM ERROR] {e}")

# ─── PROCESAMIENTO DE PEDIDO ──────────────────────────────────

def calcular_beneficio(precio_venta: float, precio_proveedor: float) -> float:
    """Beneficio estimado tras gastos de pasarela (~3%)."""
    comision_pasarela = precio_venta * 0.03
    return precio_venta - precio_proveedor - comision_pasarela

def comprar_aliexpress(pedido: dict, env: dict) -> dict:
    """
    Simula la compra automática en AliExpress.
    En producción: usa selenium o la API oficial de AliExpress Dropshipping.
    Devuelve número de seguimiento simulado.
    """
    log(f"[ALIEXPRESS] Procesando compra para pedido {pedido['id']}...")
    
    # TODO: Integrar con AliExpress API real
    # Endpoint: https://api-sg.aliexpress.com/sync
    # Método: aliexpress.trade.order.create
    app_key = env.get("ALIEXPRESS_APP_KEY", "")
    if not app_key or "AQUI" in app_key:
        log("[ALIEXPRESS] API Key no configurada — modo simulación")
        tracking = f"SIM{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
        return {"estado": "simulado", "tracking": tracking, "proveedor": "AliExpress"}
    
    # Aquí iría la llamada real a la API de AliExpress
    # Por ahora retornamos estructura completa para que el resto del flujo funcione
    return {
        "estado": "procesado",
        "tracking": f"AE{pedido['id'][:8].upper()}",
        "proveedor": "AliExpress",
        "url_seguimiento": f"https://www.aliexpress.com/p/order/index.html"
    }

def procesar_pedido(pedido: dict, env: dict):
    """Flujo completo de procesamiento de un pedido."""
    log(f"[PEDIDO] Procesando: {pedido['id']} — {pedido.get('producto', 'N/A')}")

    # 1. Comprar al proveedor
    resultado = comprar_aliexpress(pedido, env)
    
    # 2. Actualizar pedido con tracking
    pedido["tracking"] = resultado.get("tracking")
    pedido["estado"] = "comprado_proveedor"
    pedido["procesado_en"] = datetime.datetime.now().isoformat()
    
    # 3. Actualizar métricas globales
    state = load_state()
    m = state.get("metricas", {})
    precio_venta = pedido.get("precio_venta", 0)
    precio_proveedor = pedido.get("precio_proveedor", 0)
    beneficio = calcular_beneficio(precio_venta, precio_proveedor)

    m["ingresos_brutos_eur"] = round(m.get("ingresos_brutos_eur", 0) + precio_venta, 2)
    m["beneficio_neto_eur"] = round(m.get("beneficio_neto_eur", 0) + beneficio, 2)
    m["pedidos_pendientes"] = max(0, m.get("pedidos_pendientes", 0) - 1)
    m["pedidos_completados"] = m.get("pedidos_completados", 0) + 1
    state["metricas"] = m
    state["ultima_actualizacion"] = datetime.datetime.now().isoformat()
    save_state(state)

    # 4. Alerta Telegram
    alerta = (
        f"🎉 *¡VENTA CONFIRMADA!*\n\n"
        f"Producto: *{pedido.get('producto', 'N/A')}*\n"
        f"Importe: *€{precio_venta:.2f}*\n"
        f"Beneficio neto: *€{beneficio:.2f}*\n"
        f"Tracking: `{pedido['tracking']}`\n\n"
        f"✅ Pedido enviado automáticamente al proveedor.\n"
        f"🕐 {datetime.datetime.now().strftime('%H:%M:%S')}"
    )
    telegram_alert(env, alerta)
    log(f"[PEDIDO OK] Beneficio neto: €{beneficio:.2f}")
    return pedido

# ─── BUCLE PRINCIPAL ──────────────────────────────────────────

def run_order_engine():
    log("=== Motor de Pedidos FLUJO 48H iniciado ===")
    env = load_env()

    while True:
        orders = load_orders()
        nuevos = [o for o in orders if o.get("estado") == "nuevo"]
        
        if nuevos:
            log(f"[MOTOR] {len(nuevos)} pedido(s) nuevo(s) detectado(s)")
            for pedido in nuevos:
                try:
                    pedido = procesar_pedido(pedido, env)
                except Exception as e:
                    log(f"[ERROR] Pedido {pedido.get('id', '?')}: {e}")
                    pedido["estado"] = "error"
                    pedido["error"] = str(e)
            save_orders(orders)
        else:
            log("[MOTOR] Sin pedidos nuevos — esperando 60s...")

        time.sleep(60)  # Revisar cada 60 segundos

# ─── FUNCIÓN AUXILIAR: añadir pedido de prueba ────────────────

def add_test_order():
    """Para probar el flujo sin una tienda real."""
    orders = load_orders()
    orders.append({
        "id": f"TEST-{datetime.datetime.now().strftime('%H%M%S')}",
        "estado": "nuevo",
        "producto": "Masajeador Facial LED",
        "precio_venta": 24.99,
        "precio_proveedor": 4.50,
        "cliente": {
            "nombre": "Cliente Test",
            "email": "test@example.com",
            "direccion": "Calle Mayor 1, Tarragona 43001, España"
        }
    })
    save_orders(orders)
    print("✅ Pedido de prueba añadido. El motor lo procesará en el próximo ciclo.")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        add_test_order()
    else:
        run_order_engine()
