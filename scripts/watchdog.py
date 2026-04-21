import time
import requests
import subprocess
import os
import json
from datetime import datetime
from pathlib import Path

# Configuración
BASE = Path(__file__).parent.parent
CONFIG_FILE = BASE / "config.env"
CHECK_INTERVAL = 30 # Más frecuente para V2.2
STORE_URL = "http://localhost:8080"
TUNNEL_URL = "https://neo-essentials-2026.loca.lt"

def load_env():
    env = {}
    if CONFIG_FILE.exists():
        for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env

def telegram_alert(msg):
    env = load_env()
    token = env.get("TELEGRAM_BOT_TOKEN")
    chat_id = env.get("TELEGRAM_CHAT_ID")
    if token and chat_id and "PENDIENTE" not in token:
        try:
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage", 
                          json={"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"})
        except:
            pass

def log(msg):
    print(f"[{datetime.now()}] [GUARD] {msg}")

def is_running(url):
    try:
        response = requests.get(url, timeout=5)
        # Algunos túneles dan 200 pero muestran una página de 'Bypass'. 
        # Verificamos si el contenido tiene algo de nuestra marca.
        return response.status_code == 200 and "NeoEssentials" in response.text
    except:
        return False

def restart_server():
    log("⚠️ Servidor caído. Reiniciando...")
    telegram_alert("🚨 *NeoEssentials Watchdog:* He detectado una caída en el servidor central. Reiniciando sistemas...")
    subprocess.Popen(["python", "server.py"], cwd=BASE, creationflags=subprocess.CREATE_NEW_CONSOLE)

def restart_tunnel():
    log("⚠️ Túnel caído. Reiniciando Servidor para refrescar NGROK...")
    # En esta versión, el servidor gestiona su propio túnel NGROK
    restart_server()

def main():
    log("=== INFRASTRUCTURE GUARD V2.2 (NGROK) ACTIVADO ===")
    while True:
        # 1. Verificar si el servidor local está vivo
        server_ok = is_running(STORE_URL)
        if not server_ok:
            restart_server()
            time.sleep(20) # Dar tiempo a NGROK
        
        # 2. El servidor ya levanta su propio túnel. 
        # Podríamos verificar la URL pública aquí si quisiéramos.
            
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
