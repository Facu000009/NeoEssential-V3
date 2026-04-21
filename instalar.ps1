# ============================================================
#  FLUJO 48H — Instalador de dependencias Python
# ============================================================
Write-Host ""
Write-Host "  ⚡ FLUJO 48H — Instalando dependencias..." -ForegroundColor Cyan
Write-Host ""

# Verificar Python
try {
    $pyVersion = python --version 2>&1
    Write-Host "  ✅ Python detectado: $pyVersion" -ForegroundColor Green
} catch {
    Write-Host "  ❌ Python no encontrado. Descárgalo de https://python.org" -ForegroundColor Red
    exit 1
}

# Instalar dependencias
$paquetes = @(
    "python-telegram-bot",
    "requests",
    "schedule",
    "instagrapi",
    "TikTokApi",
    "python-dotenv",
    "flask"
)

foreach ($pkg in $paquetes) {
    Write-Host "  📦 Instalando $pkg..." -ForegroundColor Yellow
    pip install $pkg --quiet
}

Write-Host ""
Write-Host "  ✅ Dependencias instaladas correctamente." -ForegroundColor Green
Write-Host ""
Write-Host "  PRÓXIMOS PASOS:" -ForegroundColor Cyan
Write-Host "  1. Abre config.env y rellena tus credenciales"
Write-Host "  2. Abre dashboard\index.html en el navegador"
Write-Host "  3. Ejecuta: python scripts\telegram_bot.py"
Write-Host "  4. Ejecuta: python scripts\order_engine.py"
Write-Host "  5. Ejecuta: python scripts\content_agent.py"
Write-Host ""
