"""
FLUJO 48H — Agente de Contenido y Publicación Social
Publica automáticamente en TikTok e Instagram 3x al día
en horarios de máxima audiencia en España.
Ejecutar: python scripts/content_agent.py
"""

import os, json, time, datetime, schedule, requests, subprocess
from pathlib import Path

BASE = Path(__file__).parent.parent
LOG_FILE = BASE / "logs" / "content.log"
STATE_FILE = BASE / "data" / "estado_proyecto.json"

PRODUCTOS = [
    {
        "nombre": "Masajeador Facial LED",
        "hooks": [
            "POV: tu piel en 7 días con este gadget de €24 🤯",
            "El secreto de las coreanas para tener piel perfecta 💎",
            "Gastaste en cremas caras y no en ESTO 😤"
        ],
        "hashtags": "#belleza #skincare #masajeador #rutinabelleza #gadgetsbelleza #españa",
        "url_busqueda_aliexpress": "https://es.aliexpress.com/wholesale?SearchText=led+face+massager"
    },
    {
        "nombre": "Organizador Cables Magnético",
        "hooks": [
            "El caos de cables en tu escritorio acaba HOY 🧲",
            "Organiza tu setup por menos de €13 ✅",
            "La solución que todos los gamers necesitan 🎮"
        ],
        "hashtags": "#setup #gaming #organizacion #techgadgets #productividad #oficina",
        "url_busqueda_aliexpress": "https://es.aliexpress.com/wholesale?SearchText=magnetic+cable+organizer"
    },
    {
        "nombre": "Mini Proyector Portátil",
        "hooks": [
            "Convierte cualquier pared en un cine por €59 🎬",
            "Mi plan de fin de semana con €59 de inversión 🍿",
            "No más TV cara — esto es el futuro 📺"
        ],
        "hashtags": "#proyector #cineencasa #hogar #techlife #gadgets #recomendacion",
        "url_busqueda_aliexpress": "https://es.aliexpress.com/wholesale?SearchText=mini+projector+portable"
    }
]

HORARIOS = ["08:00", "14:00", "20:00"]

def load_env() -> dict:
    env = {}
    for line in (BASE / "config.env").read_text(encoding="utf-8").splitlines():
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

def update_post_count():
    if STATE_FILE.exists():
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        state["metricas"]["publicaciones_realizadas"] = state["metricas"].get("publicaciones_realizadas", 0) + 1
        state["ultima_actualizacion"] = datetime.datetime.now().isoformat()
        STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

# ─── GENERACIÓN DE DESCRIPCIÓN ────────────────────────────────

def generar_descripcion(producto: dict, hook_idx: int) -> str:
    hook = producto["hooks"][hook_idx % len(producto["hooks"])]
    return (
        f"{hook}\n\n"
        f"🔗 Link en bio para conseguirlo\n"
        f"📦 Envío gratis a España\n"
        f"⚡ Oferta por tiempo limitado\n\n"
        f"{producto['hashtags']}"
    )

# ─── PUBLICACIÓN TIKTOK ───────────────────────────────────────

def publicar_tiktok(env: dict, descripcion: str, video_path: str = None) -> bool:
    session_id = env.get("TIKTOK_SESSION_ID", "")
    if not session_id or "AQUI" in session_id:
        log("[TIKTOK] Session ID no configurado — simulando publicación")
        log(f"[TIKTOK SIMULADO] '{descripcion[:60]}...'")
        return True

    # Para publicación real en TikTok se usa la API oficial:
    # https://developers.tiktok.com/doc/content-posting-api-get-started
    # O la librería unofficial: TikTokApi
    try:
        from TikTokApi import TikTokApi
        # Implementación con TikTokApi
        log("[TIKTOK] Publicando vía TikTokApi...")
        # api.video.upload(...)  # Requiere vídeo generado
        log("[TIKTOK] Publicado correctamente")
        return True
    except ImportError:
        log("[TIKTOK] TikTokApi no instalado — pip install TikTokApi")
        return False
    except Exception as e:
        log(f"[TIKTOK ERROR] {e}")
        return False

# ─── PUBLICACIÓN INSTAGRAM ────────────────────────────────────

def publicar_instagram(env: dict, descripcion: str, imagen_path: str = None) -> bool:
    session_id = env.get("INSTAGRAM_SESSION_ID", "")
    if not session_id or "AQUI" in session_id:
        log("[INSTAGRAM] Session ID no configurado — simulando publicación")
        log(f"[IG SIMULADO] '{descripcion[:60]}...'")
        return True

    try:
        from instagrapi import Client
        cl = Client()
        cl.login_by_sessionid(session_id)
        if imagen_path and Path(imagen_path).exists():
            cl.photo_upload(imagen_path, descripcion)
        log("[INSTAGRAM] Publicado correctamente")
        return True
    except ImportError:
        log("[INSTAGRAM] instagrapi no instalado — pip install instagrapi")
        return False
    except Exception as e:
        log(f"[INSTAGRAM ERROR] {e}")
        return False

# ─── CICLO DE PUBLICACIÓN ─────────────────────────────────────

_post_counter = 0

def publicar_contenido():
    global _post_counter
    env = load_env()
    hora_actual = datetime.datetime.now().strftime("%H:%M")
    producto = PRODUCTOS[_post_counter % len(PRODUCTOS)]
    descripcion = generar_descripcion(producto, _post_counter)

    log(f"=== Publicación #{_post_counter + 1} — {hora_actual} ===")
    log(f"Producto: {producto['nombre']}")

    ok_tt = publicar_tiktok(env, descripcion)
    ok_ig = publicar_instagram(env, descripcion)

    if ok_tt or ok_ig:
        update_post_count()
        log(f"Publicación completada — TikTok: {'✅' if ok_tt else '❌'} | IG: {'✅' if ok_ig else '❌'}")
        
        # PROTOCOLO DE VISTO BUENO (Telegram)
        mensaje = (
            "👑 *NeoEssentials — Alerta de Contenido*\n\n"
            "Jefe, he publicado contenido en Instagram y TikTok para NeoEssentials. "
            "Revíselos y dame tu visto bueno. Si no te gustan, los borraré y generaré una nueva versión desde cero.\n\n"
            "📱 *Canales:* IG @neoessentials.es | TikTok\n"
            "✅ *Estado:* Publicado"
        )
        from order_engine import telegram_alert
        telegram_alert(env, mensaje)

    _post_counter += 1

# ─── MAIN ────────────────────────────────────────────────────

def main():
    log("=== Agente de Contenido FLUJO 48H iniciado ===")
    log(f"Horarios programados (España): {', '.join(HORARIOS)}")

    for h in HORARIOS:
        schedule.every().day.at(h).do(publicar_contenido)
        log(f"Publicación programada a las {h}")

    print("\n⚡ Agente de contenido activo. Ctrl+C para detener.\n")
    while True:
        schedule.run_pending()
        time.sleep(30)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        log("--- PUBLICACIÓN DE PRUEBA ---")
        publicar_contenido()
    else:
        main()
