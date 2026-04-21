"""
FLUJO 48H v2 — CEREBRO IA (AI Agent Orchestrator)
El núcleo operativo autónomo del sistema.

Responsabilidades:
  - Analizar tendencias y decidir qué publicar
  - Detectar problemas de stock y reaccionar
  - Optimizar precios y márgenes
  - Coordinar todos los módulos vía N8N
  - Resolver errores sin intervención humana
  - Reportar a Telegram en tiempo real

Ejecutar: python scripts/ai_agent.py
"""

import os, json, time, datetime, requests, traceback
from pathlib import Path

BASE       = Path(__file__).parent.parent
STATE_FILE = BASE / "data" / "estado_proyecto.json"
LOG_FILE   = BASE / "logs" / "ai_agent.log"
ORDERS     = BASE / "data" / "pedidos.json"

# ─── UTILIDADES ───────────────────────────────────────────────

def load_env() -> dict:
    env = {}
    p = BASE / "config.env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env

def log(msg: str, level: str = "INFO"):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}][{level}] {msg}"
    LOG_FILE.parent.mkdir(exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line)

def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}

def save_state(s: dict):
    STATE_FILE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")

def registrar_decision(state: dict, decision: str, resultado: str):
    entry = {
        "timestamp": datetime.datetime.now().isoformat(),
        "decision": decision,
        "resultado": resultado
    }
    state.setdefault("historial_decisiones_ia", []).insert(0, entry)
    state["historial_decisiones_ia"] = state["historial_decisiones_ia"][:50]
    state["metricas"]["decisiones_ia"] = state["metricas"].get("decisiones_ia", 0) + 1
    state["ia_estado"]["decisiones_hoy"].append(decision)
    log(f"[DECISIÓN IA] {decision} → {resultado}")

# ─── TELEGRAM ─────────────────────────────────────────────────

def telegram(env: dict, msg: str):
    token   = env.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = env.get("TELEGRAM_CHAT_ID", "")
    if not token or "AQUI" in token:
        log("[TELEGRAM] Token no configurado", "WARN")
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"},
            timeout=10
        )
    except Exception as e:
        log(f"[TELEGRAM ERROR] {e}", "ERROR")

# ─── ANÁLISIS CON LLM (Google Gemini — Ilimitado) ───────────

import google.generativeai as genai

def analizar_con_ia(prompt: str, env: dict) -> str:
    """Llama a Google Gemini (Ilimitado y Gratis) para tomar decisiones."""
    api_key = env.get("GEMINI_API_KEY", "")
    if not api_key:
        # Intentar obtener de la ruta global si no está en config.env
        global_env = Path(os.path.expanduser("~")) / ".gemini" / "antigravity" / "scratch" / ".env"
        if global_env.exists():
            for line in global_env.read_text().splitlines():
                if "GEMINI_API_KEY=" in line:
                    api_key = line.split("=")[1].strip()

    if not api_key:
        log("[IA] No se encontró clave Gemini. Usando reglas básicas.", "WARN")
        return _decision_por_reglas(prompt)

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            system_instruction=(
                "Eres el CEO de NeoEssentials, una tienda de dropshipping de lujo en España. "
                "Tu objetivo es maximizar el beneficio neto. Sé proactivo, analítico y directo. "
                "Toma decisiones basadas en márgenes (60% min) y tendencias de marketing."
            )
        )
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        log(f"[GEMINI ERROR] {e}", "ERROR")
        return _decision_por_reglas(prompt)

def _decision_por_reglas(contexto: str) -> str:
    """Lógica de respaldo sin API externa."""
    if "stock" in contexto.lower():
        return "Pausar producto afectado y buscar proveedor alternativo en AliExpress Plaza."
    if "venta" in contexto.lower() or "pedido" in contexto.lower():
        return "Procesar pedido automáticamente y notificar al cliente por email."
    if "tendencia" in contexto.lower():
        return "Priorizar publicaciones del producto con mayor margen hoy."
    return "Mantener operaciones normales. Revisar métricas en 1 hora."

# ─── MÓDULOS DEL CEREBRO IA ───────────────────────────────────

def analizar_tendencias(state: dict, env: dict):
    """Decide qué producto priorizar hoy."""
    productos = state.get("productos", [])
    activos = [p for p in productos if p.get("stock_activo")]
    if not activos:
        log("[TENDENCIAS] Sin productos activos", "WARN")
        return

    prompt = (
        f"Tengo {len(activos)} productos activos en mi tienda ES:\n"
        + "\n".join([f"- {p['nombre']} (margen {p['margen_bruto_pct']}%, €{p['precio_venta_eur']})" for p in activos])
        + "\n¿Cuál debo priorizar en publicaciones hoy y por qué? Sé muy breve."
    )
    decision = analizar_con_ia(prompt, env)
    registrar_decision(state, "Análisis de tendencias diario", decision)

def monitorizar_stock(state: dict, env: dict):
    """Verifica el estado del stock y reacciona si hay problemas."""
    productos = state.get("productos", [])
    for p in productos:
        if not p.get("stock_activo", True):
            decision = analizar_con_ia(
                f"El producto '{p['nombre']}' se ha quedado sin stock. ¿Qué hago?", env
            )
            registrar_decision(state, f"Problema de stock: {p['nombre']}", decision)
            telegram(env,
                f"⚠️ *ALERTA STOCK*\n\n"
                f"Producto: *{p['nombre']}*\n"
                f"Estado: Sin stock\n"
                f"Acción IA: {decision}"
            )
            state["metricas"]["problemas_resueltos_ia"] = state["metricas"].get("problemas_resueltos_ia", 0) + 1

def optimizar_precios(state: dict, env: dict):
    """Analiza márgenes y sugiere ajustes de precio."""
    productos = state.get("productos", [])
    margen_min = state.get("configuracion", {}).get("margen_minimo_aceptable_pct", 60)

    for p in productos:
        if p.get("margen_bruto_pct", 100) < margen_min:
            nuevo_precio = round(p["precio_proveedor_eur"] / (1 - margen_min / 100), 2)
            decision = f"Subir precio de €{p['precio_venta_eur']} a €{nuevo_precio} para mantener margen >{margen_min}%"
            registrar_decision(state, f"Optimización precio: {p['nombre']}", decision)
            telegram(env,
                f"📊 *AJUSTE DE PRECIO SUGERIDO*\n\n"
                f"Producto: *{p['nombre']}*\n"
                f"Precio actual: €{p['precio_venta_eur']}\n"
                f"Precio recomendado: €{nuevo_precio}\n"
                f"⚠️ Requiere tu aprobación (tu 5%)"
            )

def generar_reporte_diario(state: dict, env: dict):
    """Envía reporte completo a Telegram cada día."""
    m = state.get("metricas", {})
    obj_sem = state.get("configuracion", {}).get("objetivo_semanal_eur", 1500)
    beneficio = m.get("beneficio_neto_eur", 0)
    progreso_pct = round((beneficio / obj_sem) * 100, 1) if obj_sem else 0

    decisiones_hoy = state.get("ia_estado", {}).get("decisiones_hoy", [])

    reporte = (
        "📊 *REPORTE DIARIO — FLUJO 48H*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💶 Ingresos: *€{m.get('ingresos_brutos_eur', 0):.2f}*\n"
        f"📈 Beneficio neto: *€{beneficio:.2f}*\n"
        f"🎯 Objetivo semanal: {progreso_pct}% (€{obj_sem})\n"
        f"📦 Pedidos completados: *{m.get('pedidos_completados', 0)}*\n"
        f"📱 Publicaciones hoy: *{m.get('publicaciones_realizadas', 0)}*\n"
        f"🤖 Decisiones IA hoy: *{len(decisiones_hoy)}*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🕐 {datetime.datetime.now().strftime('%H:%M')} | Sistema activo ✅"
    )
    telegram(env, reporte)
    log("[REPORTE] Reporte diario enviado por Telegram")

    # Reset decisiones del día
    state["ia_estado"]["decisiones_hoy"] = []

# ─── CONEXIÓN N8N ─────────────────────────────────────────────

def trigger_n8n_workflow(workflow_name: str, payload: dict, env: dict):
    """Dispara un workflow de N8N vía webhook."""
    n8n_url = env.get("N8N_WEBHOOK_BASE", "http://localhost:5678/webhook")
    url = f"{n8n_url}/{workflow_name}"
    try:
        resp = requests.post(url, json=payload, timeout=10)
        log(f"[N8N] Workflow '{workflow_name}' disparado → HTTP {resp.status_code}")
        return resp.status_code == 200
    except Exception as e:
        log(f"[N8N ERROR] {e}", "WARN")
        return False

def notificar_nueva_venta_n8n(pedido: dict, env: dict):
    """Cuando llega una venta, N8N gestiona el flujo completo."""
    trigger_n8n_workflow("nueva-venta", {
        "producto": pedido.get("producto"),
        "precio": pedido.get("precio_venta"),
        "cliente_email": pedido.get("cliente", {}).get("email"),
        "timestamp": datetime.datetime.now().isoformat()
    }, env)

# ─── CICLO PRINCIPAL DEL CEREBRO IA ──────────────────────────

def ciclo_ia():
    """Bucle autónomo del agente. Se ejecuta cada 5 minutos."""
    log("=" * 55)
    log("  ⚡ CEREBRO IA FLUJO 48H — ACTIVADO")
    log("=" * 55)

    env = load_env()
    ciclo_num = 0
    ultimo_reporte = None

    while True:
        ciclo_num += 1
        ahora = datetime.datetime.now()
        log(f"--- Ciclo #{ciclo_num} | {ahora.strftime('%H:%M:%S')} ---")

        try:
            state = load_state()
            state["ia_estado"]["activa"] = True
            state["ia_estado"]["modo"] = "activo"
            state["ia_estado"]["ultimo_analisis"] = ahora.isoformat()

            # 1. Monitorizar stock
            monitorizar_stock(state, env)

            # 2. Análisis de tendencias (1x al día, a las 07:30)
            if ahora.hour == 7 and ahora.minute < 10:
                analizar_tendencias(state, env)

            # 3. Optimizar precios (1x al día, a las 09:00)
            if ahora.hour == 9 and ahora.minute < 10:
                optimizar_precios(state, env)

            # 4. Reporte diario (cada día a las 21:00)
            fecha_hoy = ahora.date()
            if ahora.hour == 21 and ahora.minute < 10:
                if ultimo_reporte != fecha_hoy:
                    generar_reporte_diario(state, env)
                    ultimo_reporte = fecha_hoy

            save_state(state)

        except Exception as e:
            log(f"[ERROR en ciclo] {e}", "ERROR")
            log(traceback.format_exc(), "ERROR")

        # Esperar 5 minutos
        log("Siguiente ciclo en 5 minutos...")
        time.sleep(300)

if __name__ == "__main__":
    ciclo_ia()
