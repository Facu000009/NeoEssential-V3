"""
NeoEssentials V2.0 — Fábrica de Contenido Viral
Genera textos, guiones y hashtags para TikTok/IG.
Deposita los archivos en el Escritorio listos para subir.
"""
import json, datetime, os
from pathlib import Path

BASE        = Path(__file__).parent.parent
DESKTOP     = Path(os.path.expanduser("~")) / "Desktop" / "NeoEssentials_Contenido" / "listos_para_subir"
DESKTOP.mkdir(parents=True, exist_ok=True)

TOKEN   = "8778811394:AAGuz5kLN4IR-_CyK_CMw_hU8u2y_o_2GjM"
CHAT_ID = "8276575189"

CONTENIDO = [
    {
        "producto": "Masajeador Facial LED Pro",
        "precio": "€24.99",
        "hooks": [
            "POV: encontré el secreto de las coreanas por menos de €25 🤯",
            "Gasté €250 en cremas y luego descubrí ESTO 😤",
            "Mi piel en 7 días con este gadget viral 💆"
        ],
        "hashtags": "#masajeador #skincare #belleza #rutinabelleza #gadgets #españa #cuidadopiel #viral #fyp #parati",
        "cta": "🔗 Link en bio · Envío gratis a España 🇪🇸"
    },
    {
        "producto": "Organizador Cables Magnético",
        "precio": "€12.99",
        "hooks": [
            "El caos de cables en tu escritorio acaba HOY 🧲",
            "Setup de €12 que cambia tu vida 💻",
            "Compré esto por €13 y no puedo vivir sin ello ✅"
        ],
        "hashtags": "#setup #gaming #organizacion #escritorio #techgadgets #productividad #viral #fyp #españa #gadgets",
        "cta": "🔗 Link en bio · Solo €12.99 con envío gratis 📦"
    },
    {
        "producto": "Mini Proyector Portátil HD",
        "precio": "€59.99",
        "hooks": [
            "Mi plan de fin de semana por €60 🎬🍿",
            "Cine en casa sin pagar 1000€ de TV 📺",
            "Convierte tu pared en Netflix por €59 😱"
        ],
        "hashtags": "#proyector #cineencasa #hogar #techlife #gadgets #viral #fyp #españa #peliculas #setup",
        "cta": "🔗 Link en bio · Proyector HD €59.99 · Envío incluido 🚀"
    }
]

import itertools
_ciclo = itertools.cycle(CONTENIDO)

def generar_post():
    item = next(_ciclo)
    hora = datetime.datetime.now()
    idx  = hora.hour % len(item["hooks"])
    hook = item["hooks"][idx]

    guion = f"""
╔══════════════════════════════════╗
  NEOESSENTIALS — POST VIRAL
  {hora.strftime('%d/%m/%Y %H:%M')}
╚══════════════════════════════════╝

PRODUCTO: {item['producto']} ({item['precio']})

🎬 HOOK (primera frase):
"{hook}"

📝 DESCRIPCIÓN COMPLETA:
{hook}

¿Tú también lo necesitabas? 👇

✅ Calidad premium garantizada
📦 Envío rápido a toda España
🔒 Pago 100% seguro
↩️ Devolución gratuita 30 días

{item['cta']}

📌 HASHTAGS:
{item['hashtags']}

══════════════════════════════════
🎥 INSTRUCCIONES DE VÍDEO:
1. Graba 3-5 segundos mostrando el producto
2. Añade texto con el hook en los primeros 2 segundos
3. Música trending (busca "viral sounds" en TikTok)
4. Duración óptima: 15-30 segundos
5. Publicar en horario: 08:00, 14:00 o 20:00
══════════════════════════════════
"""
    nombre = f"post_{item['producto'].replace(' ','_')}_{hora.strftime('%H%M')}.txt"
    ruta = DESKTOP / nombre
    ruta.write_text(guion, encoding="utf-8")
    print(f"[CONTENIDO] Guardado: {ruta}")
    return str(ruta), item["producto"]

def notificar_telegram(ruta, producto):
    import urllib.request
    msg = (
        f"📱 *Jefe, contenido listo para subir!*\n\n"
        f"Producto: *{producto}*\n"
        f"Archivo: `NeoEssentials_Contenido/listos_para_subir/`\n\n"
        f"Abre la carpeta en tu Escritorio, copia el texto y súbelo a TikTok e Instagram.\n\n"
        f"⏱ Horario óptimo: 08:00, 14:00 o 20:00"
    )
    data = json.dumps({"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"}).encode()
    req  = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data=data, headers={"Content-Type":"application/json"}
    )
    urllib.request.urlopen(req)

if __name__ == "__main__":
    print("Generando contenido viral para NeoEssentials...")
    for _ in range(3):  # Genera 1 post por producto
        ruta, prod = generar_post()
        notificar_telegram(ruta, prod)
    print(f"\nListo! Revisa tu Escritorio → NeoEssentials_Contenido → listos_para_subir")
