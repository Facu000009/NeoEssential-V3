"""
FLUJO 48H — Bot de Telegram
Reporte en tiempo real de ventas + alertas automáticas
Ejecutar: python scripts/telegram_bot.py
"""

import os, json, time, datetime
from pathlib import Path

# --- Intentar cargar python-telegram-bot ---
try:
    from telegram import Update
    from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
    TELEGRAM_OK = True
except ImportError:
    TELEGRAM_OK = False
    print("[AVISO] Instala dependencias: pip install python-telegram-bot requests")

# --- Rutas ---
BASE = Path(__file__).parent.parent
STATE_FILE = BASE / "data" / "estado_proyecto.json"
LOG_FILE   = BASE / "logs" / "bot.log"

def load_state() -> dict:
    if STATE_FILE.exists():
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_state(data: dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def log(msg: str):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    LOG_FILE.parent.mkdir(exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {msg}\n")
    print(f"[{ts}] {msg}")

# ─── RESPUESTAS DEL BOT ───────────────────────────────────────

def resumen_ventas(state: dict) -> str:
    m = state.get("metricas", {})
    return (
        "📊 *RESUMEN DE VENTAS — FLUJO 48H*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💶 Ingresos brutos: *€{m.get('ingresos_brutos_eur', 0):.2f}*\n"
        f"📈 Beneficio neto: *€{m.get('beneficio_neto_eur', 0):.2f}*\n"
        f"📦 Pedidos pendientes: *{m.get('pedidos_pendientes', 0)}*\n"
        f"✅ Pedidos completados: *{m.get('pedidos_completados', 0)}*\n"
        f"📱 Publicaciones hoy: *{m.get('publicaciones_realizadas', 0)}*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🕐 Actualizado: {datetime.datetime.now().strftime('%H:%M:%S')}"
    )

def resumen_productos(state: dict) -> str:
    prods = state.get("productos", [])
    lines = ["🏆 *PRODUCTOS ACTIVOS*\n"]
    for p in prods:
        lines.append(
            f"• *{p['nombre']}*\n"
            f"  Venta: €{p['precio_venta_eur']} | Margen: {p['margen_bruto_pct']}%\n"
            f"  Envío: {p['tiempo_envio_esp']}\n"
        )
    return "\n".join(lines)

HELP_MSG = (
    "🤖 *Comandos disponibles:*\n\n"
    "/ventas — Ver ingresos y beneficio\n"
    "/productos — Ver productos activos\n"
    "/estado — Estado completo del sistema\n"
    "/alertas — Activar/desactivar alertas\n\n"
    "💬 También puedes escribir directamente:\n"
    "  'cómo van las ventas'\n"
    "  'cuántos pedidos hay'\n"
    "  'qué productos tengo'"
)

# ─── HANDLERS ────────────────────────────────────────────────

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "⚡ *FLUJO 48H activo* — Sistema de comercio autónomo en marcha.\n\n"
        "Escribe /help para ver los comandos disponibles.",
        parse_mode="Markdown"
    )
    log(f"START recibido de {update.effective_user.id}")

async def cmd_ventas(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    state = load_state()
    await update.message.reply_text(resumen_ventas(state), parse_mode="Markdown")
    log("Consulta de ventas recibida")

async def cmd_productos(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    state = load_state()
    await update.message.reply_text(resumen_productos(state), parse_mode="Markdown")

async def cmd_estado(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    state = load_state()
    msg = (
        f"🔧 *Estado del sistema*\n\n"
        f"Versión: {state.get('version', 'N/A')}\n"
        f"Fase: {state.get('fase_actual', 'N/A')}\n"
        f"Progreso: {state.get('porcentaje_completado', 0)}%\n\n"
        f"{resumen_ventas(state)}"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")

async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_MSG, parse_mode="Markdown")

async def handle_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text.lower()
    state = load_state()

    if any(w in txt for w in ["venta", "ingreso", "beneficio", "dinero", "cuánto"]):
        await update.message.reply_text(resumen_ventas(state), parse_mode="Markdown")
    elif any(w in txt for w in ["producto", "artículo", "tienda"]):
        await update.message.reply_text(resumen_productos(state), parse_mode="Markdown")
    elif any(w in txt for w in ["pedido", "envío", "paquete"]):
        m = state.get("metricas", {})
        await update.message.reply_text(
            f"📦 Pedidos pendientes: *{m.get('pedidos_pendientes', 0)}*\n"
            f"✅ Completados: *{m.get('pedidos_completados', 0)}*",
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text(
            "No entendí la consulta. Usa /help para ver comandos.",
            parse_mode="Markdown"
        )

# ─── FUNCIÓN: Enviar alerta de venta ─────────────────────────

def send_sale_alert(bot_token: str, chat_id: str, producto: str, precio: float, beneficio: float):
    """Llamar esta función desde el motor de pedidos cuando llegue una venta."""
    import requests
    msg = (
        f"🎉 *¡VENTA CONFIRMADA!*\n\n"
        f"Producto: *{producto}*\n"
        f"Precio cobrado: *€{precio:.2f}*\n"
        f"Beneficio neto: *€{beneficio:.2f}*\n\n"
        f"✅ Pedido al proveedor enviado automáticamente.\n"
        f"🕐 {datetime.datetime.now().strftime('%H:%M:%S')}"
    )
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    requests.post(url, json={"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"})
    log(f"Alerta de venta enviada: {producto} €{precio}")

# ─── MAIN ────────────────────────────────────────────────────

def main():
    if not TELEGRAM_OK:
        print("❌ Instala dependencias primero:\n   pip install python-telegram-bot requests")
        return

    # Leer config
    env_path = BASE / "config.env"
    token = ""
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.startswith("TELEGRAM_BOT_TOKEN=") and "AQUI" not in line:
                token = line.split("=", 1)[1].strip()

    if not token:
        print("❌ TOKEN no configurado.\n"
              "   Abre config.env y rellena TELEGRAM_BOT_TOKEN con tu token de @BotFather")
        return

    print("⚡ Iniciando bot de Telegram FLUJO 48H...")
    log("Bot iniciado")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("ventas", cmd_ventas))
    app.add_handler(CommandHandler("productos", cmd_productos))
    app.add_handler(CommandHandler("estado", cmd_estado))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    print("✅ Bot activo. Envía /start en Telegram.")
    app.run_polling()

if __name__ == "__main__":
    main()
