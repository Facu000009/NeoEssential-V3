import requests
import json
import time

BASE_URL = "http://localhost:8080"

def simulate_test_purchase():
    print("[TEST] Iniciando Simulacion de Compra Academica...")
    
    # 1. Probar API de Productos
    try:
        print("[TEST] Probando buscador...")
        res = requests.get(f"{BASE_URL}/api/productos?q=LED", timeout=5)
        if res.status_code == 200:
            print("[OK] API de Productos")
        else:
            print(f"[FALLO] API de Productos: {res.status_code}")
            return
    except Exception as e:
        print(f"[ERROR] No se pudo conectar con el servidor: {e}")
        return

    # 2. Simular Webhook de Stripe
    print("[TEST] Simulando Webhook de Stripe...")
    webhook_data = {
        "id": "evt_test_123",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": "cs_test_999",
                "customer_details": {"name": "Profesor Evaluador", "email": "test@universidad.edu"},
                "amount_total": 2499
            }
        }
    }
    
    try:
        res = requests.post(f"{BASE_URL}/api/webhook", json=webhook_data, timeout=5)
        if res.status_code == 200:
            print("[OK] Logica de Webhook")
        else:
            print(f"[FALLO] Logica de Webhook: {res.status_code}")
    except Exception as e:
        print(f"[ERROR] Error en peticion Webhook: {e}")

    # 3. Verificar Logs
    print("[TEST] Verificando Logs de Auditoria...")
    try:
        res = requests.get(f"{BASE_URL}/api/admin/audit-logs", timeout=5)
        logs = res.json()
        if any("Compra completada" in str(l) for l in logs):
            print("[OK] Registro de Auditoria")
        else:
            print("[FALLO] Registro de Auditoria (Log no encontrado)")
    except Exception as e:
        print(f"[ERROR] Error consultando logs: {e}")

if __name__ == "__main__":
    simulate_test_purchase()
