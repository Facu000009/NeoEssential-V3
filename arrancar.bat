@echo off
title NeoEssentials AutoStart
echo Iniciando NeoEssentials...
cd /d "C:\Users\zahra\.gemini\antigravity\scratch\flujo48h"

:: 1. Servidor Flask
start /min "" python server.py
timeout /t 5 /nobreak > nul

:: 2. N8N
start /min "" powershell -WindowStyle Hidden -Command "n8n start"
timeout /t 8 /nobreak > nul

:: 3. Tunel publico
start /min "" cmd /c "lt --port 8080 --subdomain neoessentials-v2"
timeout /t 5 /nobreak > nul

:: 4. Bot Telegram + IA
start /min "" python scripts\telegram_bot.py
start /min "" python scripts\ai_agent.py
start /min "" python scripts\order_engine.py

echo NeoEssentials iniciado correctamente.
echo Servidor: http://localhost:8080
echo N8N: http://localhost:5678
echo Tunel: https://neoessentials-v2.loca.lt
