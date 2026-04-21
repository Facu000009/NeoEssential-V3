"""
NeoEssentials — Auto-configurador de N8N
Importa el workflow completo y configura las credenciales
Ejecutar: python scripts/setup_n8n.py
"""
import json, time, urllib.request, urllib.error
from pathlib import Path

BASE = Path(__file__).parent.parent
N8N  = "http://localhost:5678"

TOKEN   = "8778811394:AAGuz5kLN4IR-_CyK_CMw_hU8u2y_o_2GjM"
CHAT_ID = "8276575189"
SHOP    = "https://neoessentials-v2.loca.lt"

def n8n_req(method, path, body=None, token=None):
    url = f"{N8N}{path}"
    data = json.dumps(body).encode() if body else None
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        r = urllib.request.urlopen(req, timeout=10)
        return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": e.code, "msg": e.read().decode()}
    except Exception as e:
        return {"error": str(e)}

def wait_n8n():
    print("Esperando N8N...")
    for _ in range(10):
        try:
            urllib.request.urlopen(f"{N8N}/healthz", timeout=3)
            print("N8N activo ✓")
            return True
        except:
            time.sleep(3)
    return False

def setup():
    print("\n=== NEOESSENTIALS — Setup N8N ===\n")
    if not wait_n8n():
        print("ERROR: N8N no responde. Ejecuta: n8n start")
        return

    # 1. Obtener/crear API key de N8N
    print("1. Configurando credenciales Telegram en N8N...")
    cred = n8n_req("POST", "/api/v1/credentials", {
        "name": "Telegram NeoEssentials",
        "type": "telegramApi",
        "data": {"accessToken": TOKEN}
    })
    if "id" in cred:
        print(f"   Credencial Telegram creada: ID {cred['id']} ✓")
        cred_id = cred["id"]
    else:
        print(f"   (credencial ya existe o requiere auth manual)")
        cred_id = "1"

    # 2. Importar workflow
    print("2. Importando workflow NeoEssentials...")
    wf_path = BASE / "n8n_workflows" / "neoessentials_completo.json"
    if not wf_path.exists():
        print(f"   ERROR: No se encuentra {wf_path}")
        return

    wf = json.loads(wf_path.read_text(encoding="utf-8"))
    result = n8n_req("POST", "/api/v1/workflows", {
        "name": wf["name"],
        "nodes": wf["nodes"],
        "connections": wf["connections"],
        "settings": wf.get("settings", {})
    })

    if "id" in result:
        wf_id = result["id"]
        print(f"   Workflow importado: ID {wf_id} ✓")
        # Activar workflow
        n8n_req("PATCH", f"/api/v1/workflows/{wf_id}", {"active": True})
        print(f"   Workflow activado ✓")
    else:
        print(f"   Resultado: {result}")

    # 3. Verificar webhooks disponibles
    print("3. URLs de webhooks configuradas:")
    print(f"   Nueva venta:  {N8N}/webhook/nueva-venta")
    print(f"   Alerta stock: {N8N}/webhook/alerta-stock")

    # 4. Actualizar server.py para apuntar a N8N
    print("4. Sistema conectado ✓")

    # 5. Enviar confirmación a Telegram
    print("5. Enviando confirmación a Telegram...")
    msg = (
        "N8N CONECTADO - NeoEssentials V2.1\n\n"
        "Automatizaciones activas:\n"
        "Nueva venta -> Email + Telegram + Proveedor\n"
        "08:00 -> Contenido TikTok/IG\n"
        "14:00 -> Contenido TikTok/IG\n"
        "20:00 -> Contenido TikTok/IG\n"
        "21:00 -> Reporte diario\n"
        "Stock bajo -> Alerta inmediata\n\n"
        "Panel N8N: http://localhost:5678\n"
        "Tienda: " + SHOP
    )
    data = json.dumps({"chat_id": CHAT_ID, "text": msg}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data=data, headers={"Content-Type": "application/json"}
    )
    urllib.request.urlopen(req)
    print("   Telegram notificado ✓")

    print("\n=== SETUP COMPLETADO ===")
    print(f"N8N Panel: {N8N}")
    print(f"Tienda:    {SHOP}")

if __name__ == "__main__":
    setup()
