import logging
import datetime
import os
from flask import jsonify

class NeoAuditor:
    def __init__(self, log_file="audit_system.log"):
        self.log_file = log_file
        # Configurar logger
        self.logger = logging.getLogger("NeoEssentialAuditor")
        self.logger.setLevel(logging.DEBUG)
        
        # Formato profesional
        formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] [%(category)s] %(message)s')
        
        # File Handler
        fh = logging.FileHandler(self.log_file, encoding='utf-8')
        fh.setFormatter(formatter)
        self.logger.addHandler(fh)

    def log(self, level, category, message):
        """
        level: logging.INFO, logging.WARNING, logging.ERROR, logging.CRITICAL
        category: CHECKOUT, PAGO, DB, API, SEGURIDAD
        """
        extra = {'category': category}
        self.logger.log(level, message, extra=extra)

    def report_issue(self, severity, message):
        if severity == "CRITICO":
            self.log(logging.CRITICAL, "FALLA", message)
        elif severity == "MEDIO":
            self.log(logging.ERROR, "INESTABILIDAD", message)
        else:
            self.log(logging.WARNING, "VULNERABILIDAD", message)

auditor = NeoAuditor()

# Utilidad para capturar errores en rutas
def audit_error(category, error_msg):
    auditor.log(logging.ERROR, category, error_msg)
    return jsonify({"success": False, "error": "Error interno del sistema controlado por Auditoría"}), 500
