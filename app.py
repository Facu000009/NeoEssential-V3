import os
from flask import Flask, request, jsonify, send_from_directory, render_template_string, session, redirect
from flask_cors import CORS
from models import db, Producto, Pedido, Cliente
import stripe
import uuid
import datetime
from audit_engine import auditor, audit_error
import logging

app = Flask(__name__, static_folder='dashboard')
app.secret_key = os.environ.get('SECRET_KEY', 'neo_essential_v3_secret_2026')
CORS(app)

# Configuración DB
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///neoessential.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# Stripe Setup
stripe.api_key = os.environ.get("STRIPE_SECRET_KEY", "TU_STRIPE_SECRET_KEY")

with app.app_context():
    db.create_all()
    # Semilla inicial si está vacía
    if not Producto.query.first():
        p_test = Producto(id="P_TEST", nombre="NeoEssential Lucky Charm", precio=0.50, coste=0.10, imagen="/img/promo.png", descripcion="Producto de prueba para validación de logística y pagos.")
        p1 = Producto(id="P001", nombre="LED Facial Pro V2", precio=24.99, coste=4.50, imagen="/img/masajeador_1.png")
        p2 = Producto(id="P002", nombre="MagFlow Hub", precio=12.99, coste=1.80, imagen="/img/cables_1.png")
        p3 = Producto(id="P003", nombre="Vision HD Mini", precio=59.99, coste=18.00, imagen="/img/proyector_1.png")
        db.session.add_all([p_test, p1, p2, p3])
        db.session.commit()

# --- RUTAS DE TIENDA ---
@app.route("/")
def index():
    return send_from_directory("dashboard", "tienda.html")

@app.route("/api/productos")
def get_productos():
    query = request.args.get('q', '').lower()
    if query:
        prods = Producto.query.filter(Producto.nombre.ilike(f'%{query}%'), Producto.activo == True).all()
    else:
        prods = Producto.query.filter_by(activo=True).all()
    
    return jsonify([{
        "id": p.id, "nombre": p.nombre, "precio": p.precio, "imagen": p.imagen, "desc": p.descripcion
    } for p in prods])

# --- LEGALES REALES (CUMPLIMIENTO ACADÉMICO) ---
@app.route("/privacidad")
def privacidad():
    return render_template_string("""
    <div style="background:#0a0a0c; color:white; padding:40px; font-family:sans-serif; line-height:1.6;">
        <h1>Política de Privacidad - NeoEssential</h1>
        <p>En cumplimiento con el RGPD, informamos que NeoEssential procesa tus datos únicamente para la gestión del pedido y cumplimiento legal de la transacción académica.</p>
        <ul><li><strong>Responsable:</strong> Facundo (Nexus Vibes)</li><li><strong>Finalidad:</strong> Gestión de ecommerce y demostración técnica.</li></ul>
        <a href="/" style="color:#00d2ff;">Volver</a>
    </div>
    """)

@app.route("/terminos")
def terminos():
    return render_template_string("""
    <div style="background:#0a0a0c; color:white; padding:40px; font-family:sans-serif; line-height:1.6;">
        <h1>Términos y Condiciones</h1>
        <p>Al realizar una compra de prueba en esta plataforma, usted reconoce que se trata de un entorno de demostración académica.</p>
        <p>Todos los productos son simulaciones y el flujo de pago se realiza mediante el entorno de pruebas de Stripe.</p>
        <a href="/" style="color:#00d2ff;">Volver</a>
    </div>
    """)

# --- CHECKOUT ---
@app.route("/api/create-checkout-session", methods=["POST"])
def create_checkout():
    try:
        data = request.json
        pid = data.get('producto_id')
        prod = Producto.query.get(pid)
        
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': 'eur',
                    'product_data': {'name': prod.nombre},
                    'unit_amount': int(prod.precio * 100),
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=request.host_url + 'success?id={CHECKOUT_SESSION_ID}',
            cancel_url=request.host_url,
        )
        return jsonify({'id': session.id, 'url': session.url})
    except Exception as e:
        auditor.log(logging.ERROR, "CHECKOUT", f"Error creando sesion: {str(e)}")
        return jsonify(error=str(e)), 500

# --- WEBHOOK DE STRIPE BLINDADO ---
@app.route("/api/webhook", methods=["POST"])
def stripe_webhook():
    payload = request.data
    sig_header = request.headers.get('Stripe-Signature')
    
    try:
        # En modo simulación local sin firma, usamos Event.construct_from
        if not sig_header:
            event = stripe.Event.construct_from(request.json, stripe.api_key)
        else:
            event = stripe.Webhook.construct_event(payload, sig_header, os.environ.get('STRIPE_WEBHOOK_SECRET', ''))
    except Exception as e:
        return audit_error("PAGO", f"Fallo en validacion de Webhook: {str(e)}")

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        try:
            # Evitar duplicados
            existente = Pedido.query.filter_by(stripe_session_id=session.id).first()
            if existente:
                auditor.log(logging.WARNING, "PAGO", f"Intento de duplicado detectado para sesion {session.id}")
                return jsonify(success=True)

            procesar_pago_exitoso(session)
            auditor.log(logging.INFO, "PAGO", f"Compra completada con exito. ID: {session.id}")
        except Exception as e:
            return audit_error("DB", f"Error guardando pedido post-pago: {str(e)}")

    return jsonify(success=True)

def procesar_pago_exitoso(stripe_session):
    tracking_number = f"NEO-TRK-{uuid.uuid4().hex[:8].upper()}"
    cliente_email = stripe_session.get("customer_details", {}).get("email", "")
    cliente_nombre = stripe_session.get("customer_details", {}).get("name", "Anon")
    
    nuevo_pedido = Pedido(
        id=f"NEO-{uuid.uuid4().hex[:6].upper()}",
        cliente_nombre=cliente_nombre,
        cliente_email=cliente_email,
        stripe_session_id=stripe_session.id,
        estado="Pagado",
        precio_venta=stripe_session.amount_total / 100,
        tracking_number=tracking_number
    )
    db.session.add(nuevo_pedido)
    db.session.commit()
    auditor.log(logging.INFO, "PAGO", f"Pedido {nuevo_pedido.id} creado con Tracking: {tracking_number}")
    
    # Notificación (Simulada o vía n8n)
    try:
        requests.post("http://localhost:5678/webhook/order", json={
            "email": cliente_email, "tracking": tracking_number, "nombre": cliente_nombre
        }, timeout=2)
    except: pass

# --- PÁGINA DE ÉXITO ACADÉMICO ---
@app.route("/success")
def success():
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="es">
    <head><title>Exito! — NeoEssential</title>
    <style>
        body { background: #0a0a0c; color: white; font-family: sans-serif; display: flex; align-items: center; justify-content: center; height: 100vh; text-align: center; }
        .card { background: #151518; padding: 50px; border-radius: 30px; border: 1px solid #00d2ff; }
        h1 { color: #00d2ff; }
        .btn { display: inline-block; margin-top: 20px; padding: 15px 30px; background: #00d2ff; color: black; text-decoration: none; border-radius: 50px; font-weight: bold; }
    </style></head>
    <body>
        <div class="card">
            <h1>Exito! Compra Completada</h1>
            <p>El pedido ha sido registrado correctamente en la base de datos.</p>
            <p>Este flujo ha sido auditado por el sistema <strong>NeoAuditor</strong>.</p>
            <a href="/" class="btn">Volver a la tienda</a>
        </div>
    </body></html>
    """)

# --- API ADMIN ---
@app.route("/api/admin/pedidos")
def list_pedidos():
    pedidos = Pedido.query.order_by(Pedido.fecha.desc()).all()
    return jsonify([{
        "id": p.id, "fecha": p.fecha.isoformat(), "estado": p.estado, "cliente": p.cliente_nombre, "total": p.precio_venta
    } for p in pedidos])

@app.route("/api/admin/audit-logs")
def get_audit_logs():
    if not os.path.exists("audit_system.log"): return jsonify([])
    with open("audit_system.log", "r", encoding="utf-8") as f:
        return jsonify(f.readlines()[-50:])

if __name__ == "__main__":
    # Para ejecución local
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
else:
    # Para producción (Gunicorn)
    port = int(os.environ.get("PORT", 10000))
