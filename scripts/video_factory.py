import os
import numpy as np
from moviepy.editor import ImageClip, VideoClip, CompositeVideoClip
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

# Configuración
ASSETS_DIR = Path(r"C:\Users\zahra\Desktop\NeoEssentials_Contenido")
OUTPUT_DIR = Path(r"C:\Users\zahra\Desktop\NeoEssentials_Contenido\Videos")
OUTPUT_DIR.mkdir(exist_ok=True)

def create_text_image(text, size):
    # Crear una imagen con Pillow para el texto
    img = Image.new('RGBA', size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Intentar cargar una fuente, si no, usar la por defecto
    try:
        font = ImageFont.truetype("arial.ttf", 60)
    except:
        font = ImageFont.load_default()
        
    # Dibujar fondo semitransparente para legibilidad
    # Calculamos el tamaño del texto aproximado
    w, h = size
    # Dibujar rectángulo en el tercio inferior
    draw.rectangle([w*0.05, h*0.7, w*0.95, h*0.9], fill=(0,0,0,180))
    
    # Dibujar texto
    draw.text((w/2, h*0.8), text, font=font, fill="white", anchor="mm", align="center")
    
    return np.array(img)

def create_video(image_name, text, output_filename):
    img_path = ASSETS_DIR / image_name
    if not img_path.exists():
        print(f"Error: No se encuentra {img_path}")
        return

    # Clip de imagen base
    img_clip = ImageClip(str(img_path)).set_duration(5).resize(height=1080)
    
    # Crear clip de texto usando Pillow
    txt_img = create_text_image(text, (img_clip.w, img_clip.h))
    txt_clip = ImageClip(txt_img).set_duration(5).set_opacity(1.0)

    # Combinar
    video = CompositeVideoClip([img_clip, txt_clip])
    
    # Exportar
    output_path = OUTPUT_DIR / output_filename
    video.write_videofile(str(output_path), fps=24, codec='libx264', audio=False)
    print(f"DONE: Video rendered at {output_path}")

if __name__ == "__main__":
    products = [
        {"img": "masajeador_1.png", "txt": "NeoEssentials: Masajeador Facial LED.\nTu piel, renovada en 7 días.", "out": "masajeador_promo.mp4"},
        {"img": "cables_1.png", "txt": "Organizador Magnético: Orden Total.\nEl setup que mereces.", "out": "cables_promo.mp4"},
        {"img": "proyector_1.png", "txt": "Mini Proyector HD: Tu Cine Portátil.\nCualquier pared es tu pantalla.", "out": "proyector_promo.mp4"}
    ]
    
    for p in products:
        create_video(p["img"], p["txt"], p["out"])
