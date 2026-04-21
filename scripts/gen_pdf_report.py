from fpdf import FPDF

class MasterReport(FPDF):
    def header(self):
        self.set_font('helvetica', 'B', 16)
        self.cell(190, 10, 'NEOESSENTIALS V2.2 - REPORTE MAESTRO', border=False, align='C')
        self.ln(15)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.cell(190, 10, f'Pagina {self.page_no()}', 0, 0, 'C')

def generate():
    pdf = MasterReport()
    pdf.add_page()
    
    sections = [
        ("1. IDENTIDAD DEL PROYECTO", [
            "- Marca: NeoEssentials (Lujo Tecnologico)",
            "- Directorio Raiz: C:\\Users\\zahra\\.gemini\\antigravity\\scratch\\flujo48h",
            "- Directorio de Activos: C:\\Users\\zahra\\Desktop\\NeoEssentials_Contenido",
            "- Acceso Web: dashboard/tienda.html"
        ]),
        ("2. CUENTAS Y ACCESOS", [
            "- Instagram: @neoessentials.es (psj29234@gmail.com)",
            "- Stripe: LIVE (Nombre comercial: Nexus Vibes)",
            "- Telegram: Bot @tiendaiu_bot (ChatID: 8276575189)",
            "- TikTok: @neoessentials.es"
        ]),
        ("3. ARQUITECTURA TECNICA", [
            "- Servidor Flask: Gestion de pedidos y API de pagos.",
            "- Infrastructure Guard: Watchdog que mantiene el sistema online.",
            "- Order Engine: Automatizacion de compras a proveedores.",
            "- AI CEO: Analisis de mercado y toma de decisiones.",
            "- Content Agent: Posteo automatico en redes sociales."
        ]),
        ("4. MEJORAS V2.2 (HIGHLIGHTS)", [
            "- Redisenio Luxury: Estetica premium minimalista.",
            "- Video Factory: Produccion real de archivos .mp4.",
            "- Stripe Checkout: Pasarela de pagos profesional activa.",
            "- Success UX: Pagina de confirmacion de pedido integrada."
        ]),
        ("5. FALLOS Y BLOQUEOS (POR RESOLVER)", [
            "- Tunel 503: Inestabilidad del servicio gratuito LocalTunnel.",
            "  SOLUCION: Insertar NGROK Authtoken en config.env.",
            "- Sesion Instagram: Bloqueo de seguridad API.",
            "  SOLUCION: Loguearse en el navegador del PC local.",
            "- TikTok SessionID: Pendiente de configurar para posteo."
        ])
    ]

    for title, lines in sections:
        pdf.set_font('helvetica', 'B', 14)
        pdf.cell(190, 10, title, ln=1)
        pdf.set_font('helvetica', '', 12)
        for line in lines:
            pdf.multi_cell(190, 8, line)
        pdf.ln(5)

    pdf.set_font('helvetica', 'I', 10)
    pdf.ln(10)
    pdf.multi_cell(190, 8, "Reporte generado automaticamente por el Socio de Ejecucion Autonoma (Antigravity AI).")

    output_path = "C:\\Users\\zahra\\.gemini\\antigravity\\scratch\\flujo48h\\INFORME_MAESTRO_NEOESSENTIALS.pdf"
    pdf.output(output_path)
    print(f"DONE: PDF generado en {output_path}")

if __name__ == "__main__":
    generate()
