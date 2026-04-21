from instagrapi import Client
import os
from pathlib import Path

# Configuración
BASE = Path(__file__).parent.parent
CONFIG_FILE = BASE / "config.env"
ASSETS_DIR = Path(r"C:\Users\zahra\Desktop\NeoEssentials_Contenido")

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
    session_id = env.get("INSTAGRAM_SESSION_ID")
    
    cl = Client()
    print("Iniciando sesión en Instagram...")
    cl.login_by_sessionid(session_id)
    
    photo_path = ASSETS_DIR / "masajeador_1.png"
    caption = "NeoEssentials: Masajeador Facial LED Pro. Ingeniería de lujo para tu piel. #NeoEssentials #TechLuxury"
    
    print(f"Subiendo foto: {photo_path}...")
    try:
        media = cl.photo_upload(photo_path, caption)
        print(f"DONE: Foto subida con éxito! ID: {media.pk}")
    except Exception as e:
        print(f"ERROR: Fallo al subir foto: {e}")

if __name__ == "__main__":
    main()
