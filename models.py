from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Producto(db.Model):
    id = db.Column(db.String(50), primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
    precio = db.Column(db.Float, nullable=False)
    coste = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=100)
    imagen = db.Column(db.String(255), nullable=True)
    categoria = db.Column(db.String(50), default='Gadgets')
    activo = db.Column(db.Boolean, default=True)

class Pedido(db.Model):
    id = db.Column(db.String(50), primary_key=True)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    estado = db.Column(db.String(20), default='Pendiente') # Pendiente, Pagado, Procesado, Enviado
    cliente_nombre = db.Column(db.String(100))
    cliente_email = db.Column(db.String(100))
    cliente_direccion = db.Column(db.Text)
    producto_id = db.Column(db.String(50), db.ForeignKey('producto.id'))
    precio_venta = db.Column(db.Float)
    beneficio_neto = db.Column(db.Float)
    stripe_session_id = db.Column(db.String(255))
    aliexpress_order_id = db.Column(db.String(100), nullable=True)
    tracking_number = db.Column(db.String(100), nullable=True)

class Cliente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True)
    nombre = db.Column(db.String(100))
    total_comprado = db.Column(db.Float, default=0.0)
    num_pedidos = db.Column(db.Integer, default=0)
