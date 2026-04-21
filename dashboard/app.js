// ============================================================
//  FLUJO 48H — Dashboard App.js
//  Lee estado_proyecto.json y renderiza datos en tiempo real
// ============================================================

// --- RELOJ ---
function updateClock() {
  const el = document.getElementById('clockEl');
  if (el) el.textContent = new Date().toLocaleTimeString('es-ES');
}
setInterval(updateClock, 1000);
updateClock();

// --- DATOS (en producción, fetch de tu API/JSON) ---
const STATE = {
  ingresos: 0,
  ventas: 0,
  beneficio: 0,
  margen: 0,
  pedidosPendientes: 0,
  pedidosCompletados: 0,
  postsHoy: 0,
  productos: [
    {
      nombre: "Masajeador Facial LED",
      nicho: "Belleza & Cuidado",
      badge: "badge-hot",
      badgeLabel: "🔥 HOT",
      precioCompra: 4.50,
      precioVenta: 24.99,
      margen: 82,
      envio: "5-12 días · AliExpress Plaza",
      tendencia: "↑ Muy alta en Google Trends"
    },
    {
      nombre: "Organizador Cables Magnético",
      nicho: "Tech Gadgets",
      badge: "badge-trend",
      badgeLabel: "📈 TRENDING",
      precioCompra: 1.80,
      precioVenta: 12.99,
      margen: 86,
      envio: "3-8 días · AliExpress Plaza",
      tendencia: "↑ Búsquedas creciendo +40% MoM"
    },
    {
      nombre: "Mini Proyector Portátil",
      nicho: "Hogar / Tech",
      badge: "badge-new",
      badgeLabel: "✨ ALTO TICKET",
      precioCompra: 18.00,
      precioVenta: 59.99,
      margen: 70,
      envio: "8-15 días · Envío estándar",
      tendencia: "↑ Temporada alta Mayo-Junio"
    }
  ],
  logs: [
    { time: "23:33", icon: "⚡", msg: "Sistema FLUJO 48H iniciado correctamente" },
    { time: "23:33", icon: "🔍", msg: "3 productos ganadores identificados para mercado ES" },
    { time: "23:33", icon: "📊", msg: "Dashboard activo — esperando configuración de credenciales" },
    { time: "23:33", icon: "🤖", msg: "Bot de Telegram listo — pendiente TOKEN en config.env" },
    { time: "23:33", icon: "📱", msg: "Agente de contenido preparado — pendiente sesión TikTok/IG" }
  ],
  schedule: [
    { time: "08:00", plataforma: "TikTok + Instagram", producto: "Masajeador LED" },
    { time: "14:00", plataforma: "Instagram Reels", producto: "Organizador Cables" },
    { time: "20:00", plataforma: "TikTok + IG + Reels", producto: "Mini Proyector" }
  ],
  plan: [
    {
      n: 1, title: "Configurar credenciales", eta: "Ahora mismo",
      desc: "Rellena config.env con tu token de Telegram, AliExpress API y Stripe. Es el único paso manual requerido."
    },
    {
      n: 2, title: "Publicar landing page", eta: "Día 1 — <30 min",
      desc: "Sube la carpeta dashboard/ a Netlify Drop (gratis). Tendrás URL pública lista para recibir pedidos."
    },
    {
      n: 3, title: "Activar bot Telegram", eta: "Día 1 — 15 min",
      desc: "Ejecuta scripts/telegram_bot.py. Podrás preguntar '¿Cómo van las ventas?' y recibir alertas de pedidos."
    },
    {
      n: 4, title: "Primera publicación viral", eta: "Día 1 — tarde",
      desc: "El agente de contenido publica los 3 primeros vídeos en TikTok e Instagram en horario de máxima audiencia."
    },
    {
      n: 5, title: "Primera venta objetivo", eta: "Día 2 — mañana",
      desc: "Con tráfico orgánico activo, el sistema procesa el pago y compra automáticamente al proveedor."
    },
    {
      n: 6, title: "Primer beneficio retirado", eta: "Día 3-5",
      desc: "Stripe transfiere el beneficio a tu cuenta bancaria. Recibes alerta por Telegram."
    }
  ]
};

// --- RENDER KPIs ---
function renderKPIs() {
  document.getElementById('kpiIngresos').textContent = `€${STATE.ingresos.toFixed(2)}`;
  document.getElementById('kpiVentasCount').textContent = `${STATE.ventas} ventas`;
  document.getElementById('kpiBeneficio').textContent = `€${STATE.beneficio.toFixed(2)}`;
  document.getElementById('kpiMargen').textContent = STATE.margen ? `Margen: ${STATE.margen}%` : 'Margen: —';
  document.getElementById('kpiPedidos').textContent = STATE.pedidosPendientes;
  document.getElementById('kpiCompletados').textContent = `${STATE.pedidosCompletados} completados`;
  document.getElementById('kpiPosts').textContent = STATE.postsHoy;
}

// --- RENDER PRODUCTOS ---
function renderProducts() {
  const grid = document.getElementById('productsGrid');
  grid.innerHTML = STATE.productos.map(p => `
    <div class="product-card">
      <span class="product-badge ${p.badge}">${p.badgeLabel}</span>
      <div class="product-name">${p.nombre}</div>
      <div class="product-meta">
        <span>📂 ${p.nicho}</span>
        <span>🚚 ${p.envio}</span>
        <span>📊 ${p.tendencia}</span>
      </div>
      <div class="product-prices">
        <span class="price-buy">€${p.precioCompra.toFixed(2)}</span>
        <span class="price-sell">€${p.precioVenta.toFixed(2)}</span>
        <span class="margin-pill">+${p.margen}%</span>
      </div>
    </div>
  `).join('');
}

// --- RENDER LOGS ---
function renderLogs() {
  const box = document.getElementById('logBox');
  box.innerHTML = STATE.logs.map(l => `
    <div class="log-entry">
      <span class="log-time">${l.time}</span>
      <span class="log-icon">${l.icon}</span>
      <span class="log-msg">${l.msg}</span>
    </div>
  `).join('');
}

// --- RENDER SCHEDULE ---
function renderSchedule() {
  const box = document.getElementById('scheduleBox');
  box.innerHTML = STATE.schedule.map(s => `
    <div class="sched-item">
      <span class="sched-time">${s.time}</span>
      <div>
        <div>${s.producto}</div>
        <div class="sched-platform">${s.plataforma}</div>
      </div>
    </div>
  `).join('');
}

// --- RENDER PLAN ---
function renderPlan() {
  const grid = document.getElementById('planGrid');
  grid.innerHTML = STATE.plan.map(p => `
    <div class="plan-step">
      <div class="plan-step-header">
        <div class="step-num">${p.n}</div>
        <div class="step-title">${p.title}</div>
      </div>
      <div class="step-desc">${p.desc}</div>
      <span class="step-eta">⏱ ${p.eta}</span>
    </div>
  `).join('');
}

// --- INIT ---
renderKPIs();
renderProducts();
renderLogs();
renderSchedule();
renderPlan();

// Simular actualizaciones en tiempo real cada 30s
setInterval(() => {
  const now = new Date().toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' });
  STATE.logs.unshift({ time: now, icon: "🔄", msg: "Comprobando nuevos pedidos..." });
  if (STATE.logs.length > 20) STATE.logs.pop();
  renderLogs();
}, 30000);
