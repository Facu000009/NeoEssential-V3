from instagrapi import Client
import os
from pathlib import Path

# Configuración
BASE = Path(__file__).parent.parent
CONFIG_FILE = BASE / "config.env"

def load_env():
    env = {}
    if CONFIG_FILE.exists():
        for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env

def main():
    env = load_env()
    username = "neoessentials.es"
    password = "NeoE2026!#" # La que usamos en el registro
    
    cl = Client()
    print(f"Intentando login para {username}...")
    try:
        cl.login(username, password)
        print("DONE: Login exitoso!")
        session_id = cl.session_id
        print(f"SessionID obtenido: {session_id}")
    except Exception as e:
        print(f"ERROR: Error de login: {e}")
        if "challenge" in str(e).lower():
            print("ALERT: Instagram requiere verificacion (2FA/Codigo).")

if __name__ == "__main__":
    main()
