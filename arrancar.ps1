# ============================================================
#  FLUJO 48H v2 — ARRANQUE MAESTRO (ejecuta TODO el sistema)
#  PowerShell: .\arrancar.ps1
# ============================================================

$banner = @"
  _____ _     _   _ _  ___   _  _   _____
 |  ___| |   | | | | |/ _ \ | || | |  _  |
 | |_  | |   | | | | | | | || || |_| |_| |
 |  _| | |___| |_| | | |_| ||__   _|  _  |
 |_|   |_____|\___/|_|\___/    |_| |_| |_|

  FLUJO 48H — CEREBRO IA v2 ACTIVADO
"@
Write-Host $banner -ForegroundColor Cyan

# Verificar Python
try { $v = python --version 2>&1; Write-Host "  ✅ $v" -ForegroundColor Green }
catch { Write-Host "  ❌ Python no encontrado" -ForegroundColor Red; exit 1 }

# Instalar dependencias silenciosamente si faltan
Write-Host "`n  📦 Verificando dependencias..." -ForegroundColor Yellow
pip install python-telegram-bot requests schedule instagrapi python-dotenv --quiet

Write-Host "`n  🚀 Iniciando módulos del sistema..." -ForegroundColor Cyan
Write-Host ""

# 1. Cerebro IA (background)
Write-Host "  [1/4] 🤖 Cerebro IA..." -ForegroundColor Magenta
Start-Process python -ArgumentList "scripts\ai_agent.py" -WindowStyle Minimized

Start-Sleep -Seconds 2

# 2. Motor de pedidos (background)
Write-Host "  [2/4] 📦 Motor de Pedidos..." -ForegroundColor Yellow
Start-Process python -ArgumentList "scripts\order_engine.py" -WindowStyle Minimized

Start-Sleep -Seconds 2

# 3. Bot de Telegram (background)
Write-Host "  [3/4] 💬 Bot de Telegram..." -ForegroundColor Cyan
Start-Process python -ArgumentList "scripts\telegram_bot.py" -WindowStyle Minimized

Start-Sleep -Seconds 2

# 4. Agente de Contenido (background)
Write-Host "  [4/4] 📱 Agente de Contenido..." -ForegroundColor Green
Start-Process python -ArgumentList "scripts\content_agent.py" -WindowStyle Minimized

Start-Sleep -Seconds 3

Write-Host ""
Write-Host "  ✅ TODOS LOS MÓDULOS ACTIVOS" -ForegroundColor Green
Write-Host ""
Write-Host "  📊 Dashboard (PC):    dashboard\index.html" -ForegroundColor White
Write-Host "  📱 Panel Móvil:       dashboard\panel_movil.html" -ForegroundColor White
Write-Host "  🔗 N8N (instalar):    npm install -g n8n && n8n" -ForegroundColor White
Write-Host ""
Write-Host "  ⚠️  Recuerda configurar config.env con tus credenciales reales" -ForegroundColor Yellow
Write-Host ""

# Abrir dashboard en el navegador
Start-Process (Resolve-Path "dashboard\index.html").Path
