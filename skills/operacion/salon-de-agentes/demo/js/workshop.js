/* Salón de agentes — estado de los chats de un agente de IA (vistas Lista y Taller).
   Licencia MIT · Vector Digital.
   Datos: API opcional (window.WS_API_URL, GET → JSON; POST ?accion=pedir para pedir datos frescos)
   y, si no hay API, el archivo estático window.WS_DATA_URL (por defecto data/workshop.json).
   Vista Lista: tarjetas animadas por estación (assets/workshop/<estacion>_<estado>.mp4 → póster → color).
   Vista Taller: EL GRAN SALÓN VIKINGO (assets/workshop/salon2/ + aldea/ para los sprites recortados).
   Sin dependencias externas. */
(function () {
  'use strict';

  var SECTION_ID = 'pillar-workshop';
  var DATA_URL = window.WS_DATA_URL || 'data/workshop.json';
  var API_URL = window.WS_API_URL || '';   // API opcional; vacío = solo archivo estático
  var ASSETS = 'assets/workshop/';
  var ESTADOS = ['En proceso', 'Pendiente decisión', 'Error', 'Realizado', 'Dormido'];
  var ESTADO_CLASE = {
    'En proceso': 'proceso', 'Pendiente decisión': 'pendiente', 'Realizado': 'hecho',
    'Error': 'error', 'Dormido': 'dormido'
  };
  var ESTADO_SLUG = {
    'En proceso': 'en_proceso', 'Pendiente decisión': 'pendiente', 'Realizado': 'realizado',
    'Error': 'error', 'Dormido': 'dormido'
  };
  var ESTADO_ICONO = { 'En proceso': '⚒️', 'Pendiente decisión': '📯', 'Realizado': '🪓', 'Error': '🔥', 'Dormido': '💤' };
  // clave del clasificador → estación del taller (slug de los videos)
  var ESTACIONES = [
    { clave: 'codigo', slug: 'herreria', nombre: 'Herrería', tipo: 'Código', icono: '⚒️' },
    { clave: 'video', slug: 'telar', nombre: 'Telar de sagas', tipo: 'Video', icono: '🧵' },
    { clave: 'investig', slug: 'atalaya', nombre: 'Atalaya', tipo: 'Investigación', icono: '🔭' },
    { clave: 'diseno', slug: 'pintor', nombre: 'Pintor de escudos', tipo: 'Diseño', icono: '🛡️' },
    { clave: 'textos', slug: 'escaldo', nombre: 'Mesa del escaldo', tipo: 'Textos', icono: '📜' },
    { clave: 'juegos', slug: 'hnefatafl', nombre: 'Hnefatafl', tipo: 'Juegos', icono: '♟️' },
    { clave: 'finanzas', slug: 'tesoro', nombre: 'Cámara del tesoro', tipo: 'Finanzas', icono: '💰' },
    { clave: 'estrategia', slug: 'consejo', nombre: 'Mesa del consejo', tipo: 'Estrategia', icono: '🗺️' },
    { clave: 'voz', slug: 'cuerno', nombre: 'Cuerno y tambor', tipo: 'Voz y música', icono: '🥁' },
    { clave: 'sistema', slug: 'astillero', nombre: 'Astillero del drakkar', tipo: 'Sistema', icono: '⛵' }
  ];
  var POR_CLAVE = {};
  ESTACIONES.forEach(function (e) { POR_CLAVE[e.clave] = e; });

  var guardada = null;
  try { guardada = localStorage.getItem('ws-vista'); } catch (e) { /* modo privado */ }
  var state = { data: null, periodo: '7', estado: '', unidad: 'pct', vista: guardada === 'taller' ? 'taller' : 'lista',
                manifiesto: undefined, api: null };
  var reducido = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var observador = null;

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function tokCorto(n) {
    if (n == null) return '—';
    if (n >= 1e6) return (n / 1e6).toFixed(1).replace('.', ',') + ' M';
    if (n >= 1e3) return Math.round(n / 1e3) + ' mil';
    return String(n);
  }
  function kCorto(n) { return n >= 1000 ? Math.round(n / 1000) + 'k' : String(n || 0); }
  function hace(iso) {
    var s = (Date.now() - new Date(iso).getTime()) / 1000;
    if (s < 90) return 'hace un momento';
    if (s < 3600) return 'hace ' + Math.round(s / 60) + ' min';
    if (s < 86400) return 'hace ' + Math.round(s / 3600) + ' h';
    var d = Math.round(s / 86400);
    return d === 1 ? 'ayer' : 'hace ' + d + ' días';
  }
  function hora(iso) {
    return new Date(iso).toLocaleTimeString('es-PE', { hour: '2-digit', minute: '2-digit', timeZone: 'America/Lima' });
  }
  function dormir(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  async function getJSON(path) {
    var r = await fetch(path, { credentials: 'same-origin', cache: 'no-store' });
    if (!r.ok) { var e = new Error(path + ' → ' + r.status); e.status = r.status; throw e; }
    return r.json();
  }

  /* ---------- datos: almacén (api) con respaldo estático ---------- */
  async function leerDatos() {
    if (API_URL && state.api !== false) {
      try {
        var d = await getJSON(API_URL);
        state.api = true;
        return d;
      } catch (e) {
        state.api = false;   // la ruta no existe o no hay almacén: no se vuelve a probar en esta visita
      }
    }
    return rebase(await getJSON(DATA_URL));
  }

  // Demo: window.WS_REBASE = true desplaza todas las fechas para que «generado» sea ahora (datos de ejemplo siempre frescos)
  function rebase(d) {
    if (!window.WS_REBASE || !d || !d.generado) return d;
    var delta = Date.now() - new Date(d.generado).getTime();
    var mover = function (o, k) { if (o && o[k]) o[k] = new Date(new Date(o[k]).getTime() + delta).toISOString(); };
    mover(d, 'generado'); mover(d.cuota, 'inicio'); mover(d.cuota, 'reinicia');
    (d.chats || []).forEach(function (c) { mover(c, 'inicio'); mover(c, 'ultima_actividad'); mover(c, 'cierre'); });
    return d;
  }

  async function pedirActualizacion() {
    if (!API_URL || state.api === false) return false;
    try {
      var r = await fetch(API_URL + '?accion=pedir', { method: 'POST', credentials: 'same-origin', cache: 'no-store' });
      if (!r.ok) { state.api = false; return false; }
      return true;
    } catch (e) { state.api = false; return false; }
  }

  /* ---------- filtros ---------- */
  function enPeriodo(c) {
    if (state.periodo === 'todo') return true;      // Historial: también los cerrados con /new
    if (c.archivado) return false;                   // cerrados con /new se archivan solos
    if (c.estado === 'En proceso') return true;
    var t = new Date(c.ultima_actividad).getTime();
    if (state.periodo === 'hoy') {
      var hoy = new Date(new Date().toLocaleDateString('en-CA', { timeZone: 'America/Lima' }) + 'T00:00:00-05:00');
      return t >= hoy.getTime();
    }
    return t >= Date.now() - Number(state.periodo) * 86400000;
  }

  /* ---------- cuota ---------- */
  function quotaHtml(q) {
    if (!q) return '';
    var valor, sub;
    if (state.unidad === 'usd') { valor = 'US$ ' + (q.costo_usd || 0).toFixed(2).replace('.', ','); sub = 'de unos US$ ' + Math.round(q.tope_usd) + ' de referencia'; }
    else if (state.unidad === 'tok') { valor = tokCorto(q.tokens) + ' tokens'; sub = tokCorto(q.tokens_entrada) + ' de entrada · ' + tokCorto(q.tokens_salida) + ' de salida · ' + tokCorto(q.tokens_cache) + ' reutilizados'; }
    else { valor = String(q.pct).replace('.', ',') + ' %'; sub = q.base_pct === 'configurado' ? 'del tope configurado' : 'comparado con tu ventana más intensa del último mes'; }
    var reinicio = q.activa
      ? 'Se reinicia a las ' + hora(q.reinicia) + ' (en ' + Math.floor(q.minutos_restantes / 60) + ' h ' + (q.minutos_restantes % 60) + ' min)'
      : 'No hay ventana abierta: el próximo mensaje abre una nueva';
    var nivel = q.pct >= 90 ? 'roja' : q.pct >= 70 ? 'ambar' : 'ok';
    var reparto = (q.reparto || []).slice(0, 3).map(function (r) {
      return '<li><span class="ws-q-chat">' + esc(r.chat) + '</span><span class="ws-q-pct">' + String(r.pct).replace('.', ',') + ' %</span></li>';
    }).join('');
    return '<div class="ws-q-top"><span class="ws-q-label">⏳ Cuota de 5 h <em>estimada</em></span>' +
      '<div class="ws-q-units" role="group" aria-label="Ver cuota en">' +
      ['pct', 'usd', 'tok'].map(function (u) {
        return '<button type="button" data-wsu="' + u + '" class="' + (state.unidad === u ? 'on' : '') + '">' + { pct: '%', usd: 'US$', tok: 'Tokens' }[u] + '</button>';
      }).join('') + '</div></div>' +
      '<div class="ws-q-value">' + esc(valor) + '</div>' +
      '<div class="ws-q-bar" data-n="' + nivel + '"><i style="width:' + Math.min(100, q.pct || 0) + '%"></i></div>' +
      '<div class="ws-q-sub">' + esc(sub) + '</div>' +
      '<div class="ws-q-reset">' + esc(reinicio) + '</div>' +
      (reparto ? '<div class="ws-q-rep-t">Quién la está usando</div><ul class="ws-q-rep">' + reparto + '</ul>' : '');
  }

  /* ---------- memoria del chat (tokens de contexto) ---------- */
  function ctxHtml(c, umbrales) {
    if (c.tokens_contexto == null) return '';
    var tope = umbrales.roja;
    var pct = Math.min(100, Math.round(100 * c.tokens_contexto / tope));
    var aviso = {
      roja: 'Memoria muy llena: conviene un chat nuevo con traspaso',
      ambar: 'La memoria del chat se está llenando',
      larga: 'Chat largo · archivar con /new',
      ok: 'Memoria del chat'
    }[c.alerta] || 'Memoria del chat';
    var boton = (c.alerta === 'roja' || c.alerta === 'ambar') && c.prompt_traspaso
      ? '<button type="button" class="ws-copy" data-id="' + esc(c.id) + '">Copiar prompt de traspaso</button>' : '';
    return '<div class="ws-ctx" data-a="' + esc(c.alerta) + '">' +
      '<div class="ws-ctx-row"><span>' + esc(aviso) + '</span>' +
        '<b title="' + esc(tokCorto(c.tokens_contexto)) + ' tokens de ' + esc(tokCorto(tope)) + ' recomendados">memoria ' +
        kCorto(c.tokens_contexto) + ' / ' + kCorto(tope) + '</b></div>' +
      '<div class="ws-ctx-bar" role="meter" aria-valuemin="0" aria-valuemax="' + tope + '" aria-valuenow="' + c.tokens_contexto +
        '" aria-label="Memoria del chat"><i style="width:' + pct + '%"></i></div>' +
      boton + '</div>';
  }

  /* ---------- tarjetas ---------- */
  function estacionDe(c) { return POR_CLAVE[c.estacion_clave] || POR_CLAVE.sistema; }

  function cardHtml(c, umbrales) {
    var cls = ESTADO_CLASE[c.estado] || 'dormido';
    var nombreNota = c.nombre_fuente === 'guardado' ? '<span class="ws-note" title="La plataforma no confirmó el nombre actual">nombre guardado</span>' : '';
    var dudoso = c.estacion_dudosa
      ? ' <span class="ws-dud" title="Clasificación dudosa' + (c.estacion_alternativa ? ': quizá ' + esc(c.estacion_alternativa) : '') + '">dudoso</span>' : '';
    return '<article class="ws-card" data-e="' + cls + '">' +
      '<div class="ws-card-top">' +
        '<span class="ws-state" data-e="' + cls + '"><i></i>' + esc(c.estado) + '</span>' +
        '<span class="ws-station" title="' + esc(c.tipo) + (c.estacion_origen === 'manual' ? ' · fijada a mano' : '') + '">' + esc(c.estacion) + ' · ' + esc(c.tipo) + dudoso + '</span>' +
      '</div>' +
      '<h3 class="ws-name">' + esc(c.nombre) + nombreNota + '</h3>' +
      (c.titulo ? '<p class="ws-title">' + esc(c.titulo) + '</p>' : '') +
      (c.ultimo_mensaje ? '<p class="ws-last"><span>' + esc(c.ultimo_de || '') + ':</span> ' + esc(c.ultimo_mensaje) + '</p>' : '') +
      '<p class="ws-why">' + esc(c.motivo_estado) + '</p>' +
      ctxHtml(c, umbrales) +
      '<div class="ws-foot"><span>' + esc(hace(c.ultima_actividad)) + '</span><span>' + esc(c.plataforma) + '</span>' +
        (c.archivado ? '<span class="ws-arch">Cerrado con /new</span>' : '') + '</div>' +
      '</article>';
  }

  /* ---------- vista Taller ---------- */
  function existe(nombre) {
    // Sin manifiesto (null) se intenta igual y los errores caen al siguiente respaldo.
    return !state.manifiesto || state.manifiesto.has(nombre);
  }

  function mediaHtml(c) {
    var st = estacionDe(c);
    var mp4 = st.slug + '_' + (ESTADO_SLUG[c.estado] || 'dormido') + '.mp4';
    var poster = st.slug + '_poster.jpg';
    var hayPoster = existe(poster);
    var color = '<span class="ws-tile-color" aria-hidden="true"><span>' + (ESTADO_ICONO[c.estado] || '•') + '</span><small>' + esc(st.icono) + '</small></span>';
    if (existe(mp4)) {
      return '<video class="ws-tile-media" muted loop playsinline preload="metadata"' + (reducido ? '' : ' autoplay') +
        (hayPoster ? ' poster="' + ASSETS + poster + '"' : '') + ' data-poster="' + (hayPoster ? poster : '') + '">' +
        '<source src="' + ASSETS + mp4 + '" type="video/mp4"></video>' + color;
    }
    var fija = st.slug + '_' + (ESTADO_SLUG[c.estado] || 'dormido') + '.jpg';
    if (existe(fija)) return '<img class="ws-tile-media" src="' + ASSETS + fija + '" alt="" loading="lazy" decoding="async">' + color;
    if (hayPoster) return '<img class="ws-tile-media" src="' + ASSETS + poster + '" alt="" loading="lazy" decoding="async">' + color;
    return color;
  }

  function tileHtml(c) {
    var cls = ESTADO_CLASE[c.estado] || 'dormido';
    return '<button type="button" class="ws-tile" data-e="' + cls + '" data-id="' + esc(c.id) + '" aria-label="' +
      esc(c.nombre + ' · ' + c.estado + ' · ' + c.estacion) + '">' +
      '<span class="ws-tile-scene">' + mediaHtml(c) + '<span class="ws-tile-tipo">' + esc(estacionDe(c).tipo) + '</span></span>' +
      '<span class="ws-tile-info">' +
        '<span class="ws-state" data-e="' + cls + '"><i></i>' + esc(c.estado) + '</span>' +
        '<span class="ws-tile-name">' + esc(c.nombre) + '</span>' +
        (c.titulo ? '<span class="ws-tile-title">' + esc(c.titulo) + '</span>' : '') +
        '<span class="ws-tile-tags">' +
          (c.alerta === 'roja' || c.alerta === 'ambar' ? '<span class="ws-tag" data-a="' + c.alerta + '">memoria ' + kCorto(c.tokens_contexto) + '</span>' : '') +
          (c.alerta === 'larga' ? '<span class="ws-tag" data-a="larga">chat largo</span>' : '') +
          (c.estacion_dudosa ? '<span class="ws-tag ws-dud">dudoso</span>' : '') +
        '</span>' +
      '</span></button>';
  }

  // Vista «Lista» (01-dic): las tarjetas con dibujos animados, agrupadas por estación.
  // En Historial también entran los cerrados con /new.
  function listaHtml(lista) {
    var vivos = lista;
    var grupos = {};
    vivos.forEach(function (c) { var k = estacionDe(c).clave; (grupos[k] = grupos[k] || []).push(c); });
    var conChats = ESTACIONES.filter(function (e) { return grupos[e.clave]; })
      .sort(function (a, b) { return grupos[b.clave].length - grupos[a.clave].length; });
    var vacias = ESTACIONES.filter(function (e) { return !grupos[e.clave]; });
    var html = conChats.map(function (e) {
      return '<section class="ws-st" data-st="' + e.slug + '">' +
        '<header class="ws-st-head"><span class="ws-st-ico" aria-hidden="true">' + e.icono + '</span>' +
          '<span class="ws-st-name"><span class="ws-st-tipo">' + esc(e.tipo) + '</span>' + esc(e.nombre) + '</span>' +
          '<b class="ws-st-n">' + grupos[e.clave].length + '</b></header>' +
        '<div class="ws-st-tiles">' + grupos[e.clave].map(tileHtml).join('') + '</div></section>';
    }).join('');
    if (vacias.length) {
      html += '<div class="ws-st-empty"><span>Estaciones sin chats en este filtro:</span> ' +
        vacias.map(function (e) { return '<span class="ws-st-chip">' + e.icono + ' <b>' + esc(e.tipo) + '</b> · ' + esc(e.nombre) + '</span>'; }).join('') + '</div>';
    }
    if (!vivos.length) html = '';
    return html;
  }

  /* ---------- vista «Taller»: ALDEA VERTICAL (01-dic) ----------
     Plaza (Yggdrasil + hoguera = gateway; reloj de arena = cuota) con los dos tronos arriba → calle de trabajo
     (un puesto por chat vivo: Error/Pendiente, En proceso, Realizado) → literas (dormidos, a los costados) →
     salón de armas (un arma por chat archivado). Posiciones irregulares y estables (semilla = id del chat). */
  var AL = ASSETS + 'aldea/';
  var AL_COLOR = { proceso: '#FF6A00', pendiente: '#FFB020', hecho: '#3DDC84', error: '#FF4D4F', dormido: '#466EC8' };
  var AL_ORDEN = { 'Error': 0, 'Pendiente decisión': 1, 'En proceso': 2, 'Realizado': 3 };
  var AL_DIAS_LITERAS = 7;            // días en literas antes del archivo automático al salón de armas
  var AL_MAX_ARMAS = 36;
  var alDeco = null, alVerTodas = false, alAncho = 0;

  function hash32(s) {
    var h = 2166136261;
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function rnd(id) {               // generador determinista por chat (mulberry32)
    var a = hash32(String(id));
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }

  // Sprites pixel en SVG a partir de rejillas de caracteres (contorno oscuro automático)
  var pixCache = {};
  function pix(rows, pal, cell, extra) {
    var key = rows.join('|') + JSON.stringify(pal) + cell;
    if (pixCache[key]) return pixCache[key];
    var h = rows.length, w = rows[0].length, o = '', f = '';
    for (var y = 0; y < h; y++) for (var x = 0; x < w; x++) {
      var ch = rows[y][x];
      if (ch === '.' || !pal[ch]) continue;
      o += '<rect x="' + (x - 1) + '" y="' + (y - 1) + '" width="3" height="3"/>';
      f += '<rect x="' + x + '" y="' + y + '" width="1" height="1" fill="' + pal[ch] + '"/>';
    }
    var svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 ' + (w + 2) + ' ' + (h + 2) + '" width="' + (w + 2) * cell +
      '" height="' + (h + 2) * cell + '" shape-rendering="crispEdges" aria-hidden="true" focusable="false"' + (extra || '') + '>' +
      '<g fill="#1a1210">' + o + '</g>' + f + '</svg>';
    pixCache[key] = svg;
    return svg;
  }
  var ICONO = {
    pendiente: [['.AAAA.', 'AA..AA', 'AA..AA', '....AA', '...AA.', '..AA..', '..AA..', '......', '..AA..', '..AA..'], { A: '#FFB020' }],
    hecho: [['........GG', '.......GVG', '......GVG.', 'GG...GVG..', 'GVG.GVG...', '.GVGVG....', '..GVG.....', '...G......'], { V: '#3DDC84', G: '#F2C14E' }],
    error: [['.....R.....', '....RRR....', '....RKR....', '...RRKRR...', '...RRKRR...', '..RRRKRRR..', '..RRRRRRR..', '.RRRRKRRRR.', 'RRRRRRRRRRR'], { R: '#FF4D4F', K: '#2a0d0d' }],
    dormido: [['ZZZZ.....', '...Z.....', '..Z..ZZZ.', '.Z.....Z.', 'ZZZZ..Z..', '.....Z...', '.....ZZZ.'], { Z: '#466EC8' }],
    proceso: [['X..O.....', '.O...X..O', 'LLLLLLL..', 'LMMMMMMD.', 'DDDDDDDD.', '...WW....', '...WW..O.', '...WW....', '...WW....', '...WW....'], { L: '#e6eaf0', M: '#a9b0ba', D: '#5b616b', W: '#8a5a2b', O: '#FF6A00', X: '#FFE08A' }]
  };
  function iconoHtml(cls) {
    var d = ICONO[cls]; if (!d) return '';
    return pix(d[0], d[1], 4);
  }
  var APRENDIZ = pix(['.HHH.', 'HHHHH', '.SBS.', '.BBB.', 'KKKKK', '.KKK.', '.K.K.'],
    { H: '#9aa1ab', S: '#e8b98f', B: '#d2642a', K: '#2a2430' }, 2);
  var TRONO = pix(['..WWWWW..', '.WGWWWGW.', '.WWWWWWW.', '.WW...WW.', '.WW...WW.', '.WWRRRWW.', 'WWWWWWWWW', 'WWWWWWWWW', 'W.W...W.W', 'W.W...W.W'],
    { W: '#6b4a2e', G: '#d9a93a', R: '#7a1f1f' }, 3);
  var ARMAS = {
    hacha: ['..BBB...', '.BBBBW..', 'BBBBBW..', '.BBBBW..', '..BB.W..', '.....W..', '.....W..', '.....W..', '.....W..', '.....W..', '.....W..', '.....G..'],
    espada: ['..B..', '.BLB.', '.BLB.', '.BLB.', '.BLB.', '.BLB.', '.BLB.', '.BLB.', '.BLB.', 'GGGGG', '..W..', '..W..', '..G..'],
    lanza: ['..B..', '.BLB.', '.BLB.', '..B..', '..W..', '..W..', '..W..', '..W..', '..W..', '..W..', '..W..', '..W..', '..W..', '..G..'],
    martillo: ['BBBBBBB', 'BLLLLLB', 'BBBBBBB', '...W...', '...W...', '...W...', '...W...', '...W...', '...W...', '...G...'],
    escudo: ['..WWWWW..', '.WWTTTWW.', 'WWTTGTTWW', 'WTTGGGTTW', 'WTGGBGGTW', 'WTTGGGTTW', 'WWTTGTTWW', '.WWTTTWW.', '..WWWWW..']
  };
  var ARMA_DE = { codigo: 'martillo', video: 'hacha', investig: 'lanza', diseno: 'escudo', textos: 'espada', juegos: 'escudo',
    finanzas: 'hacha', estrategia: 'espada', voz: 'lanza', sistema: 'hacha' };
  var TINTE = ['#a33a2c', '#2f5d9c', '#3b7a3b', '#8a5a1c', '#6a3f8a'];
  function armaHtml(c, celda) {
    var h = hash32(c.id), lst = Object.keys(ARMAS);
    var tipo = h % 3 ? (ARMA_DE[c.estacion_clave] || 'hacha') : lst[(h >>> 3) % lst.length];   // 2 de cada 3 según el oficio
    var t = TINTE[hash32(c.id) % TINTE.length];
    return pix(ARMAS[tipo], { B: '#c9ced6', L: '#eef1f5', W: '#8a5a2b', G: '#e0b040', T: t }, celda || 3);
  }
  function relojHtml(pct, escala) {
    pct = clamp(Number(pct) || 0, 0, 100) / 100;
    var W = 11, H = 17, g = [], celdas = { top: [], bot: [] };
    for (var y = 0; y < H; y++) {
      var row = '';
      for (var x = 0; x < W; x++) {
        var ch = '.';
        if (y === 0 || y === H - 1) ch = 'W';
        else if (y === 1 || y === H - 2) ch = (x % 2 ? 'R' : 'W');
        else if (x === 0 || x === W - 1) ch = 'W';
        else {
          var r = y < 8 ? y - 2 : (H - 3) - y;          // 0 en el ensanche, 6 en el cuello
          var half = y === 8 ? 0 : Math.round(4 - r * 0.62);
          if (Math.abs(x - 5) <= half) { ch = 'C'; (y < 8 ? celdas.top : celdas.bot).push([y, x]); }
        }
        row += ch;
      }
      g.push(row.split(''));
    }
    // arena: arriba queda (1-pct) pegada al cuello; abajo cae pct desde el fondo
    celdas.top.sort(function (a, b) { return b[0] - a[0]; });
    celdas.bot.sort(function (a, b) { return b[0] - a[0]; });
    var nt = Math.round(celdas.top.length * (1 - pct)), nb = Math.round(celdas.bot.length * pct);
    celdas.top.slice(0, nt).forEach(function (p) { g[p[0]][p[1]] = 'S'; });
    celdas.bot.slice(0, nb).forEach(function (p) { g[p[0]][p[1]] = 'S'; });
    if (pct > 0 && pct < 1) g[8][5] = 'S';
    return pix(g.map(function (r) { return r.join(''); }), { W: '#6b4a2e', R: '#e0b040', C: '#bcd6f0', S: '#e6b54a' }, escala || 4);
  }

  function spriteDe(c) {
    var st = estacionDe(c), est = ESTADO_SLUG[c.estado] || 'dormido';
    var fijo = 'aldea/' + st.slug + '_' + est + '.webp';
    var poster = 'aldea/' + st.slug + '_en_proceso_poster.webp';
    if (est === 'en_proceso' && existe('aldea/' + st.slug + '_en_proceso.webp')) {
      return { src: ASSETS + poster, anim: reducido ? '' : ASSETS + fijo };
    }
    var animE = 'aldea/' + st.slug + '_' + est + '_anim.webp';     // estados fijos con vida (Z, ✓, chispas, brasas)
    var srcE = ASSETS + (existe(fijo) ? fijo : poster);
    return { src: srcE, anim: (!reducido && existe(animE)) ? ASSETS + animE : '' };
  }

  function msLiteras(c, horasDorm) { return new Date(c.ultima_actividad).getTime() + horasDorm * 3600000; }
  function desdeInicioPeriodo() {
    if (state.periodo === 'todo') return -Infinity;
    if (state.periodo === 'hoy') return new Date(new Date().toLocaleDateString('en-CA', { timeZone: 'America/Lima' }) + 'T00:00:00-05:00').getTime();
    return Date.now() - Number(state.periodo) * 86400000;
  }

  function aldeaDatos() {
    var d = state.data, ahora = Date.now();
    var horasDorm = (d.umbrales && d.umbrales.dormido_horas) || 72;
    var filtro = function (c) { return !state.estado || c.estado === state.estado; };
    var vivos = d.chats.filter(function (c) { return !c.archivado && filtro(c); });
    var calle = vivos.filter(function (c) { return c.estado !== 'Dormido'; }).sort(function (a, b) {
      return (AL_ORDEN[a.estado] - AL_ORDEN[b.estado]) || (new Date(b.ultima_actividad) - new Date(a.ultima_actividad));
    });
    var literas = [], auto = [];
    vivos.filter(function (c) { return c.estado === 'Dormido'; }).forEach(function (c) {
      if (ahora - msLiteras(c, horasDorm) > AL_DIAS_LITERAS * 86400000) auto.push(c); else literas.push(c);
    });
    literas.sort(function (a, b) { return new Date(b.ultima_actividad) - new Date(a.ultima_actividad); });
    var desde = desdeInicioPeriodo();
    var fechaArch = function (c) {
      return c.archivado ? new Date(c.cierre || c.ultima_actividad).getTime() : msLiteras(c, horasDorm) + AL_DIAS_LITERAS * 86400000;
    };
    var salon = d.chats.filter(function (c) { return c.archivado; }).concat(auto)
      .filter(function (c) { return fechaArch(c) >= desde; })
      .sort(function (a, b) { return fechaArch(b) - fechaArch(a); });
    var gw = d.gateway;   // preparado: {vivo: bool}; si el lector aún no lo envía, se asume encendido
    return { calle: calle, literas: literas, salon: salon, auto: salon.filter(function (c) { return !c.archivado; }).length, frio: !!(gw && gw.vivo === false),
             cuota: d.cuota ? d.cuota.pct : null };
  }

  /* ---------- vista «Taller»: EL GRAN SALÓN VIKINGO (01-dic, sustituye a la aldea) ----------
     Interior de una casa larga visto desde arriba, que se recorre deslizando hacia abajo:
     estrado del jarl (dos tronos + reloj de arena = cuota) → hogar largo en el eje (= gateway: arde si vive)
     con mesas de banquete y un PUESTO por chat vivo entre dos hileras de columnas (Error/Pendiente junto al estrado)
     → bancos de dormir junto a las paredes (dormidos) → muro de trofeos y gran puerta (historial: un arma por chat).
     Crece por TRAMOS (entre pares de columnas). Posición estable por chat (semilla = id). */
  var SA = ASSETS + 'salon/';
  var saInfo = null;
  async function cargarSalon() {
    if (saInfo !== null) return;
    try { saInfo = await getJSON(SA + 'salon.json'); } catch (e) { saInfo = {}; }
  }
  function dimS(n, def) { return (saInfo && saInfo[n]) || def || [100, 100]; }
  function px(v) { return v.toFixed(1) + 'px'; }
  function imgS(nombre, x, y, w, h, z, extra, cls) {
    return '<img class="' + (cls || 'ws-sa-pieza') + '" src="' + SA + nombre + '" alt="" aria-hidden="true" decoding="async"' +
      (y > 900 ? ' loading="lazy"' : '') + ' style="left:' + px(x) + ';top:' + px(y) + ';width:' + px(w) + ';height:' + px(h) +
      ';z-index:' + Math.round(z) + (extra || '') + '">';
  }
  // pieza vertical en 3 tramos (cabecera · tramo repetible · pie): hogar, mesas, bancos de dormir
  function tiraHtml(base, x, y, w, h, z, cls, tile) {
    var t = dimS(base + '_top'), m = dimS(base + '_tile'), b = dimS(base + '_bot');
    var k = w / m[0], ht = t[1] * w / t[0], hb = b[1] * w / b[0], hm = m[1] * k;
    if (ht + hb > h * 0.8) { var r = h * 0.8 / (ht + hb); ht *= r; hb *= r; }
    var mid = Math.max(0, h - ht - hb);
    return '<div class="ws-sa-tira' + (cls ? ' ' + cls : '') + '" aria-hidden="true" style="left:' + px(x) + ';top:' + px(y) + ';width:' + px(w) +
      ';height:' + px(h) + ';z-index:' + Math.round(z) + '">' +
      '<i style="height:' + px(ht) + ';background-image:url(' + SA + base + '_top.webp)"></i>' +
      '<i class="m" style="height:' + px(mid) + ';background-image:url(' + SA + (tile || base + '_tile.webp') + ');background-size:100% ' + px(hm) + '"></i>' +
      '<i style="height:' + px(hb) + ';background-image:url(' + SA + base + '_bot.webp)"></i></div>';
  }

  function puestoSalonHtml(c, p) {
    var cls = ESTADO_CLASE[c.estado] || 'dormido', st = estacionDe(c), sp = spriteDe(c);
    var n = Number(c.subagentes || c.aprendices || 0);
    var apr = '';
    if (n > 0) {
      var figs = ''; for (var k = 0; k < Math.min(n, 3); k++) figs += '<i style="--k:' + k + '">' + APRENDIZ + '</i>';
      apr = '<span class="ws-p-apr" title="' + n + (n === 1 ? ' aprendiz (subagente)' : ' aprendices (subagentes)') + '">' + figs +
        '<b>' + n + (n === 1 ? ' aprendiz' : ' aprendices') + '</b></span>';
    }
    var chispas = cls === 'proceso' ? '<span class="ws-p-chispas" aria-hidden="true"><i></i><i></i><i></i><i></i></span>' : '';
    var brillos = cls === 'hecho' ? '<span class="ws-p-oro" aria-hidden="true"><i></i><i></i><i></i></span>' : '';
    return '<button type="button" class="ws-p' + (p.chico ? ' ws-p--chico' : '') + '" data-e="' + cls + '" data-id="' + esc(c.id) + '" ' +
      'style="left:' + px(p.x) + ';top:' + px(p.y) + ';width:' + px(p.s) + ';height:' + px(p.s) + ';z-index:' + p.z + ';--c:' + AL_COLOR[cls] + '" ' +
      'aria-label="' + esc(c.nombre + ' · ' + c.estado + ' · ' + st.nombre + ' (' + st.tipo + ')' + (n ? ' · ' + n + ' aprendices' : '')) + '">' +
      '<span class="ws-p-glow" aria-hidden="true"></span>' +
      '<img class="ws-p-img" src="' + sp.src + '"' + (sp.anim ? ' data-anim="' + sp.anim + '" data-poster="' + sp.src + '"' : '') +
        ' alt="" width="256" height="256" decoding="async"' + (p.y > 900 ? ' loading="lazy"' : '') + '>' +
      '<span class="ws-p-hit" aria-hidden="true"></span>' + chispas + brillos +
      '<span class="ws-p-ico" aria-hidden="true">' + iconoHtml(cls) + '</span>' + apr + '</button>';
  }
  function placaSalonHtml(c, p, W) {
    var cls = ESTADO_CLASE[c.estado] || 'dormido', st = estacionDe(c);
    var media = p.chico ? 74 : 90;   // media placa + 8 px de margen al borde
    return '<span class="ws-plaq' + (p.chico ? ' ws-plaq--chica' : '') + '" data-id="' + esc(c.id) + '" data-e="' + cls + '" style="left:' +
      px(clamp(p.x + p.s / 2, media, W - media)) + ';top:' + px(p.y + p.s * (p.chico ? 0.88 : 0.9)) + ';--c:' + AL_COLOR[cls] + '" aria-hidden="true">' +
      '<b>' + esc(st.tipo) + '</b><span>' + esc(c.nombre) + '</span></span>';
  }
  function letreroHtml(txt, x, y, sub, extra) {
    return '<span class="ws-letrero" style="left:' + px(x) + ';top:' + px(y) + (extra || '') + '">' + esc(txt) + (sub ? '<small>' + esc(sub) + '</small>' : '') + '</span>';
  }

  function salonHtml(W) {
    var A = aldeaDatos();
    var dos = W < 700;                       // celular / tableta: 2 carriles; escritorio (≥ 700 px de salón): 4
    var mob = W < 640;
    var WALL = mob ? 9 : 20, PLAT = mob ? 14 : 40;
    var cx = W / 2;
    var S = dos ? clamp(W * 0.4, 140, 190) : clamp((W - 2 * (WALL + PLAT)) / 4.7, 130, 200);
    var HW = dos ? clamp(W * 0.115, 40, 64) : clamp(W * 0.085, 54, 76);
    var lanes, colX;
    if (dos) {
      var inX = HW / 2 + S * 0.44;
      lanes = [{ x: cx - inX, lado: -1, tipo: 'in' }, { x: cx + inX, lado: 1, tipo: 'in' }];
      var cxx = Math.min(inX + S * 0.62, W / 2 - WALL - PLAT * 0.5 - 6);
      colX = [cx - cxx, cx + cxx];
    } else {
      var iX = HW / 2 + S * 0.5, cX = iX + S * 0.6, oX = cX + S * 0.56;
      lanes = [{ x: cx - oX, lado: -1, tipo: 'out' }, { x: cx - iX, lado: -1, tipo: 'in' }, { x: cx + iX, lado: 1, tipo: 'in' }, { x: cx + oX, lado: 1, tipo: 'out' }];
      colX = [cx - cX, cx + cX];
    }
    var html = [], plaqs = [], y;

    // ---- estrado del jarl: pared del fondo + tarima, tronos y reloj de arena (cuota)
    var ed = dimS('estrado', [512, 290]);
    var EH = Math.min(W * ed[1] / ed[0], dos ? 1e9 : 380);
    html.push('<div class="ws-sa-estrado" aria-hidden="true" style="height:' + px(EH) + ';background-image:url(' + SA + 'estrado.webp)"></div>');
    var tw = dos ? Math.min(W * 0.56, 250) : 300;
    var tTop = EH * (dos ? 0.86 : 0.88) - tw * 0.9;
    if (existe('aldea/tronos.png')) {
      html.push('<img class="ws-sa-tronos" src="' + AL + 'tronos.png" alt="Dos tronos del estrado" style="left:' + px(cx - tw / 2) +
        ';top:' + px(tTop) + ';width:' + px(tw) + ';height:' + px(tw) + ';z-index:' + Math.round(tTop + tw) + '">');
    } else {
      html.push('<div class="ws-al-tronos-hueco" style="top:' + px(EH * 0.4) + '" role="img" aria-label="Dos tronos del estrado">' +
        '<span>' + TRONO + TRONO + '</span><small>Dos tronos · en preparación</small></div>');
    }
    if (A.cuota != null) {
      var rx = Math.min(cx + tw * 0.5 + 2, W - WALL - 62);
      html.push('<div class="ws-al-reloj ws-sa-reloj" style="left:' + px(rx) + ';top:' + px(Math.max(6, tTop + tw * 0.22)) + '" role="img" aria-label="Cuota de 5 horas: ' +
        String(A.cuota).replace('.', ',') + ' %">' + relojHtml(A.cuota) + '<small>Cuota 5 h<b>' + String(Math.round(A.cuota)) + ' %</b></small></div>');
    }
    html.push('<span class="ws-al-gw ws-sa-gw" data-frio="' + (A.frio ? 1 : 0) + '" style="left:' + px(cx) + ';top:' + px(EH - 4) + '">' +
      (A.frio ? '❄ Hogar apagado · gateway caído' : 'Hogar encendido · gateway vivo') + '</span>');
    y = EH + 26;

    // ---- nave: una ZONA por grupo de estado (te esperan → trabajando → terminado), cada una en sus tramos entre
    // pares de columnas; entre zonas, un pasillo transversal (el hogar se corta: caldero + estandartes) como referencia.
    var calle = A.calle, nl = lanes.length;
    var HALF = S * 0.88 + 86, BH = 2 * HALF;
    var TW = dos ? clamp(S * 0.46, 64, 86) : clamp(S * 0.5, 64, 90);
    var fP = S / 150;                                    // escala de los props
    var cd = dimS('columna', [90, 308]);
    var CH = dos ? clamp(S * 0.78, 112, 150) : clamp(S * 0.9, 120, 170), CW = CH * cd[0] / cd[1];
    var grupos = [calle.filter(function (c) { return AL_ORDEN[c.estado] <= 1; }),
                  calle.filter(function (c) { return AL_ORDEN[c.estado] === 2; }),
                  calle.filter(function (c) { return AL_ORDEN[c.estado] === 3; })].filter(function (g) { return g.length; });
    if (!grupos.length) grupos = [[]];
    var tileH = A.frio ? 'hogar_frio_tile.webp' : (reducido ? 'hogar_tile_quieto.webp' : 'hogar_tile.webp');
    function prop(nom, pcx, pbase, k, flip) {      // prop apoyado en el suelo (pbase = y de su base)
      var d = dimS(nom, [40, 50]), w = d[0] * fP * (k || 1), h = d[1] * fP * (k || 1);
      html.push(imgS(nom + '.webp', pcx - w / 2, pbase - h, w, h, pbase + 4, flip ? ';transform:scaleX(-1)' : ''));
      return h;
    }
    function hogar(ya, yb) {
      // fosas de ~1,5 tramos con paso entre ellas (un banco cruzado) para que el fuego no sea una franja sin fin
      var largo = yb - ya, tramoF = BH * 1.5, gap = 64 * fP;
      if (largo > tramoF * 1.5) {
        var nF = Math.round((largo + gap) / (tramoF + gap)), lf = (largo - gap * (nF - 1)) / nF;
        for (var f = 0; f < nF; f++) {
          var a0 = ya + f * (lf + gap);
          hogar1(a0, a0 + lf);
          if (f < nF - 1) prop('banco_c', cx, a0 + lf + gap * 0.86, 0.85, f % 2);
        }
        return;
      }
      hogar1(ya, yb);
    }
    function hogar1(ya, yb) {
      html.push('<span class="ws-sa-resplandor" aria-hidden="true" style="left:' + px(cx) + ';top:' + px(ya) + ';height:' + px(yb - ya) + ';width:' + px(HW * 5) + '"></span>');
      html.push(tiraHtml(A.frio ? 'hogar_frio' : 'hogar', cx - HW / 2, ya, HW, yb - ya, 4, 'ws-sa-hogar', tileH));
      if (!A.frio && !reducido) for (var hz = ya + 110; hz < yb - 60; hz += 300) {
        html.push('<span class="ws-sa-humo" aria-hidden="true" style="left:' + px(cx) + ';top:' + px(hz) + ';--d:' + ((hz / 300) % 3).toFixed(2) + 's"><i></i><i></i><i></i></span>');
      }
    }
    function columnas(base, semilla) {
      colX.forEach(function (xx, lado) {
        var flip = lado === 0;   // el arte trae la antorcha a la izquierda: que mire al hogar
        var nm = (semilla + lado) % 3 === 2 ? 'columna_b' : 'columna';
        html.push(imgS(nm + '.webp', xx - CW / 2, base - CH, CW, CH, base + 8, flip ? ';transform:scaleX(-1)' : ''));
        html.push('<span class="ws-sa-antorcha" aria-hidden="true" style="left:' + px(flip ? xx + CW * 0.34 : xx - CW * 0.34) + ';top:' + px(base - CH * 0.72) + '"></span>');
      });
    }
    var nCol = 0;
    grupos.forEach(function (g, gi) {
      if (gi > 0) {
        // pasillo transversal: caldero humeante sobre el eje y estandartes junto a las columnas
        var XA = dos ? 150 : 170;
        var ym = y + XA * 0.62;
        prop('caldero', cx, ym + 8, 1.15);
        if (!A.frio) html.push('<span class="ws-sa-luzbrasa" style="left:' + px(cx) + ';top:' + px(ym - 24 * fP) + '"></span>');
        prop('estandarte', colX[0] + CW * 0.9, ym + 4, 1.05);
        prop('estandarte_b', colX[1] - CW * 0.9, ym + 4, 1.05, true);
        var rp = rnd('cruce' + gi);
        lanes.forEach(function (L, k) {
          if (L.tipo !== 'in') return;
          var opc = ['barril', 'cofre', 'escudos', 'cuerno', 'cesta'];
          prop(opc[Math.floor(rp() * opc.length)], L.x + L.lado * TW * 0.5, ym + 2, 0.95, L.lado > 0);
        });
        y += XA;
      }
      var nb = Math.max(1, Math.ceil(g.length / nl)), y0 = y, orden = [];
      for (var b = 0; b < nb; b++) {
        var inv = (gi === 0 && b === 0) ? 0 : (rnd('tramo' + gi + ':' + b)() < 0.5 ? 0 : 1);
        var sl = lanes.map(function (L, k) { return { k: k, slot: (k + b + inv) % 2 }; });
        sl.sort(function (a, c) { return a.slot - c.slot || Math.abs(lanes[a.k].x - cx) - Math.abs(lanes[c.k].x - cx) || a.k - c.k; });
        sl.forEach(function (s) { orden.push({ k: s.k, mitad: b * 2 + s.slot }); });
      }
      var ocupado = {};
      g.forEach(function (c, i) {
        var o = orden[i]; ocupado[o.k + ':' + o.mitad] = 1;
        var r = rnd(c.id), r1 = r(), r2 = r(), r3 = r();
        var gg = AL_ORDEN[c.estado];
        var s = S * (0.96 + 0.08 * r1) * (gg <= 1 ? 1.03 : gg === 3 ? 0.95 : 1);
        var L = lanes[o.k];
        var top = y0 + o.mitad * HALF + 34 + (r3 - 0.5) * 14;
        var x = clamp(L.x + (r2 - 0.5) * S * 0.08 - s / 2, WALL - s * 0.06, W - WALL - s * 0.94);
        var p = { x: x, y: top, s: s, z: Math.round(top + s * 0.86) + 10 };
        html.push(puestoSalonHtml(c, p)); plaqs.push(placaSalonHtml(c, p, W));
      });
      // medias-alturas libres: mesas de banquete de largo variable con viandas y barriles entre ellas
      lanes.forEach(function (L, k) {
        var m = 0;
        while (m < nb * 2) {
          if (ocupado[k + ':' + m]) { m++; continue; }
          var m2 = m; while (m2 + 1 < nb * 2 && !ocupado[k + ':' + (m2 + 1)]) m2++;
          var ya = y0 + m * HALF + 18, yb = y0 + (m2 + 1) * HALF - 18;
          var rr = rnd('mesa' + gi + ':' + k + ':' + m);
          if (L.tipo === 'in') {
            var largo = yb - ya, corte = rr();
            var qb = rr(), base = qb < 0.6 ? 'banquete_b' : qb < 0.8 ? 'mesa' : 'mesa_b';   // la mayoría con comensales
            if (largo > HALF * 1.4) {
              // dos mesas con un hueco en medio (jabalí asado, barriles…)
              var l1 = largo * (0.38 + 0.12 * corte), gap = 70 * fP;
              html.push(tiraHtml(base, L.x - TW / 2, ya, TW, l1, 6, 'ws-sa-mesa'));
              html.push(tiraHtml(base === 'banquete_b' ? 'mesa' : 'banquete_b', L.x - TW / 2, ya + l1 + gap, TW, largo - l1 - gap, 6, 'ws-sa-mesa'));
              prop(rr() < 0.5 ? 'jabali' : 'jabali_b', L.x, ya + l1 + gap * 0.82, 1.0, rr() < 0.5);
            } else if (corte < 0.3) {
              // sin mesa: un rincón de despensa (barriles, cofre, viandas)
              var mY = (ya + yb) / 2 + 26 * fP, ld = L.lado;
              prop('barril', L.x - 22 * fP * ld, mY - 26 * fP, 0.95);
              prop('barril', L.x + 4 * fP * ld, mY - 30 * fP, 0.85);
              prop(rr() < 0.5 ? 'cofre' : 'escudos_b', L.x + 18 * fP * ld, mY + 18 * fP, 0.95, ld > 0);
              prop(rr() < 0.5 ? 'jabali' : 'cesta', L.x - 26 * fP * ld, mY + 30 * fP, 0.9, ld < 0);
            } else if (corte < 0.6) {
              // mesa más corta y, al lado de su cabecera, un barril o el cuerno de hidromiel
              var l2 = largo * 0.7;
              var arriba = rr() < 0.5;
              html.push(tiraHtml(base, L.x - TW / 2, arriba ? ya + largo - l2 : ya, TW, l2, 6, 'ws-sa-mesa'));
              var opc = ['barril', 'cuerno', 'cofre', 'barril', 'escudos_b'];
              prop(opc[Math.floor(rr() * opc.length)], L.x + (rr() - 0.5) * TW * 0.5, arriba ? ya + largo - l2 - 6 : ya + largo, 0.9, L.lado > 0);
            } else {
              html.push(tiraHtml(base, L.x - TW / 2, ya, TW, largo, 6, 'ws-sa-mesa'));
            }
          } else {
            // nave lateral: banco de dormir vacío con pieles pegado a la pared y algo de ajuar
            var LW = TW * 0.8, lx = L.lado < 0 ? WALL + PLAT - 4 : W - WALL - PLAT + 4 - LW;
            html.push(tiraHtml('litera', lx, ya + 6, LW, yb - ya - 12, 5, 'ws-sa-litera' + (L.lado > 0 ? ' ws-sa-litera--d' : '')));
            var q = rr();
            var pcx = L.x - L.lado * TW * 0.15, pyy = (ya + yb) / 2 + 30 * fP;
            if (q < 0.4) {
              var bh = prop('brasero', pcx, pyy, 1.1);
              if (!A.frio) html.push('<span class="ws-sa-luzbrasa" style="left:' + px(pcx) + ';top:' + px(pyy - bh * 0.75) + '"></span>');
            } else if (q < 0.7) { prop('lanzas', pcx, pyy, 1); prop('barril', pcx + L.lado * -40 * fP, pyy + 34 * fP, 0.9); }
            else { prop('cofre', pcx, pyy, 1, L.lado > 0); prop('escudos', pcx - L.lado * 40 * fP, pyy + 30 * fP, 0.9); }
          }
          m = m2 + 1;
        }
      });
      if (!g.length) html.push(letreroHtml('Salón en calma', cx, y0 + HALF * 0.8, 'ningún chat trabajando ni esperándote'));
      // hogar del tramo (el primero arranca al pie del estrado) y columnas en cada límite de tramo
      hogar(gi === 0 ? EH + 6 : y0 - 10, y0 + nb * BH - 24);
      for (var bb = 0; bb <= nb; bb++) columnas(y0 + bb * BH - (bb === 0 ? 4 : 10), nCol++);
      y = y0 + nb * BH;
    });
    y += 26;

    // ---- bancos de dormir junto a las paredes (dormidos), con pieles; contador
    if (A.literas.length) {
      html.push(letreroHtml('Bancos de dormir', cx, y, A.literas.length + (A.literas.length === 1 ? ' dormido' : ' dormidos')));
      y += 58;
      var S2 = dos ? clamp(W * 0.33, 112, 140) : 150;
      var P2 = S2 * 0.86 + 30 + 40 + 14;
      var nIzq = Math.ceil(A.literas.length / 2), nDer = Math.floor(A.literas.length / 2);
      var alto = Math.max(nIzq * P2, nDer * P2 + P2 * 0.5) + 10;
      var PW = dos ? S2 * 0.5 : S2 * 0.7;
      html.push(tiraHtml('litera', WALL - 2, y - 6, PW, alto, 3, 'ws-sa-litera'));
      html.push(tiraHtml('litera', W - WALL - PW + 2, y - 6, PW, alto, 3, 'ws-sa-litera ws-sa-litera--d'));
      A.literas.forEach(function (c, k) {
        var lado = k % 2, j = Math.floor(k / 2), r = rnd(c.id + 'l'), ra = r();
        var s = S2 * (0.95 + 0.08 * ra);
        var top = y + 26 + j * P2 + (lado ? P2 * 0.5 : 0);
        var x = lado ? W - WALL - 2 - s * 0.94 : WALL + 2 - s * 0.06;
        var p = { x: x, y: top, s: s, z: Math.round(top + s * 0.86) + 10, chico: true };
        html.push(puestoSalonHtml(c, p)); plaqs.push(placaSalonHtml(c, p, W));
      });
      // braseros en el centro para calentar a los que duermen
      for (var by = y + 60; by < y + alto - 60; by += 260) {
        var bd = dimS('brasero', [40, 50]), bw = dos ? 50 : 62, bh = bw * bd[1] / bd[0];
        html.push(imgS('brasero.webp', cx - bw / 2, by, bw, bh, by + bh));
        html.push('<span class="ws-sa-luzbrasa" style="left:' + px(cx) + ';top:' + px(by + bh * 0.25) + '"></span>');
      }
      y += alto + 8;
    }

    // ---- muro de trofeos (historial) y gran puerta al final
    html.push(letreroHtml('Muro de trofeos', cx, y, A.salon.length ? A.salon.length + (A.salon.length === 1 ? ' chat archivado' : ' chats archivados') +
      (A.auto ? ' · ' + A.auto + ' tras 7 días durmiendo' : '') : 'todavía sin trofeos en este periodo'));
    y += 58;
    var ver = alVerTodas ? A.salon : A.salon.slice(0, AL_MAX_ARMAS);
    function armaBtn(c, ax, ay, celda) {
      var r = rnd(c.id + 'a'); r(); r();
      var rot = (r() - 0.5) * 10;
      return '<button type="button" class="ws-arma" data-id="' + esc(c.id) + '" style="left:' + px(ax) + ';top:' + px(ay) + ';--rot:' + rot.toFixed(1) + 'deg" ' +
        'aria-label="' + esc(c.nombre + ' · archivado · ' + estacionDe(c).tipo) + '" title="' + esc(c.nombre) + '">' + armaHtml(c, celda) + '</button>';
    }
    // la pared de la entrada (arte) trae 3 estantes con clavijas vacías a cada lado de la puerta: ahí se cuelgan las armas
    var pd = dimS('puerta', [512, 285]);
    var DW = dos ? W : Math.min(W, 900), DH = DW * pd[1] / pd[0], DX = (W - DW) / 2;
    var celda = DW < 600 ? 2 : 3, paso = celda === 2 ? 27 : 40;
    var ESTANTES = [[0.298, 0.09, 0.30], [0.456, 0.09, 0.30], [0.596, 0.04, 0.31], [0.298, 0.69, 0.91], [0.456, 0.69, 0.91], [0.596, 0.69, 0.965]];
    var huecos = [];
    [0, 3, 1, 4, 2, 5].forEach(function (e) {
      var E = ESTANTES[e], x0 = DX + E[1] * DW, x1 = DX + E[2] * DW, n = Math.max(1, Math.floor((x1 - x0) / paso));
      for (var q = 0; q < n; q++) huecos.push([x0 + (x1 - x0) * (q + 0.5) / n, E[0] * DH]);
    });
    var enMuro = ver.slice(0, huecos.length), sobran = ver.slice(huecos.length);
    // si hay más armas que clavijas, se añaden tramos de muro de trofeos encima de la pared de la puerta
    if (sobran.length) {
      var utilW = W - 2 * WALL - 24, porFila = Math.max(4, Math.floor(utilW / (paso + 6))), FH = celda === 2 ? 48 : 66;
      var filas = Math.ceil(sobran.length / porFila);
      var extra = sobran.map(function (c, k) {
        var f = Math.floor(k / porFila), cc = k % porFila, enFila = Math.min(porFila, sobran.length - f * porFila);
        var x0 = (utilW - enFila * (paso + 6)) / 2;
        return armaBtn(c, x0 + cc * (paso + 6) + (paso + 6) / 2, 10 + f * FH + FH * 0.42, celda);
      }).join('');
      html.push('<div class="ws-sa-trofeos" style="left:' + px(WALL + 12) + ';top:' + px(y) + ';width:' + px(utilW) + ';height:' + px(filas * FH + 12) + ';--fh:' + FH + 'px">' + extra + '</div>');
      y += filas * FH + 12;
    }
    if (A.salon.length > AL_MAX_ARMAS) {
      html.push('<button type="button" class="ws-al-mas" style="top:' + px(y + 4) + '" data-al="mas">' +
        (alVerTodas ? 'Ver solo los ' + AL_MAX_ARMAS + ' más recientes' : 'Ver los ' + A.salon.length + ' trofeos') + '</button>');
      y += 58;
    }
    html.push('<div class="ws-sa-puerta" aria-hidden="true" style="top:' + px(y) + ';left:' + px(DX) + ';width:' + px(DW) + ';height:' + px(DH) + ';background-image:url(' + SA + 'puerta.webp)">' +
      '<span class="ws-sa-antorcha" style="left:' + px(DW * 0.375) + ';top:' + px(DH * 0.36) + '"></span><span class="ws-sa-antorcha" style="left:' + px(DW * 0.62) + ';top:' + px(DH * 0.36) + '"></span></div>');
    html.push('<div class="ws-sa-armas" style="top:' + px(y) + '">' + enMuro.map(function (c, k) { return armaBtn(c, huecos[k][0], huecos[k][1], celda); }).join('') + '</div>');
    y += DH;

    var H = Math.ceil(y);
    return '<div class="ws-al ws-sa' + (A.frio ? ' frio' : '') + (dos ? '' : ' ws-sa--ancho') + '" style="height:' + H + 'px;--wall:' + WALL + 'px;--plat:' + PLAT + 'px" data-n="' + (calle.length + A.literas.length) + '">' +
      html.join('') + '<div class="ws-al-plaqs">' + plaqs.join('') + '</div>' +
      '<div class="ws-sa-luz" aria-hidden="true"></div>' +
      (A.frio ? '<div class="ws-al-escarcha" aria-hidden="true"></div>' : '') + '</div>' +
      '<p class="ws-al-nota">' + calle.length + ' puestos en el salón (' + A.calle.filter(function (c) { return c.estado === 'Error' || c.estado === 'Pendiente decisión'; }).length +
        ' te esperan) · ' + A.literas.length + ' en los bancos de dormir · ' + A.salon.length + (A.salon.length === 1 ? ' trofeo' : ' trofeos') + ' en el muro' +
      (A.auto ? ' (incluye ' + A.auto + (A.auto === 1 ? ' chat dormido' : ' chats dormidos') + ' más de ' + AL_DIAS_LITERAS + ' días)' : '') + '</p>';
  }

  /* ---------- GRAN SALÓN v2 (01-dic): el salón entero es UNA pieza FLUX (una cámara, una sala) ----------
     Arte de referencia 768 px de ancho (assets/workshop/salon2/, píxel de arte = 2 px). Se apila:
     a (estrado + tronos + Yggdrasil encendido + inicio de mesas) · t × n (tramo de mesas: 1 fila de 2 puestos)
     · b (fin de mesas + bancos) · bt × m (2 filas de bancos de dormir) · c (bancos + muro de trofeos y puerta).
     Yggdrasil = gateway (encendido / helado). Sin línea de brasas. */
  var S2 = ASSETS + 'salon2/';
  var S2C = { a: [0, 700], t: [700, 1058], b: [1058, 1300], bt: [1300, 1420], c: [1420, 1712] };
  var S2_ARMAS = [[78, 1602], [125, 1596], [180, 1599], [226, 1597], [540, 1600], [583, 1604], [638, 1598], [696, 1603]];
  function cartelHtml(txt, x, y, k, punto, cls) {
    return '<span class="ws-cartel' + (cls ? ' ' + cls : '') + '" style="left:' + px(x) + ';top:' + px(y) + '">' +
      (punto ? '<i style="--c:' + punto + '"></i>' : '') + esc(txt) + '</span>';
  }
  function sinEmoji(t) {   // la fuente pixel no trae emojis: se quitan de la placa (siguen en el detalle del chat)
    return String(t || '').replace(/[\u{1F000}-\u{1FAFF}\u{2190}-\u{2BFF}\u{FE0F}\u{20E3}\u{200D}]/gu, '').replace(/\s+/g, ' ').trim() || String(t || '');
  }
  function placa2Html(c, x, y, lado, chica, W) {
    var cls = ESTADO_CLASE[c.estado] || 'dormido', st = estacionDe(c);
    var hueco = Math.floor(lado === 'der' ? x - 6 : W - x - 6);   // nunca sale del salón (celulares de 360 px)
    return '<span class="ws-tab' + (chica ? ' ws-tab--chica' : '') + '" data-id="' + esc(c.id) + '" data-e="' + cls + '" data-ancla="' + lado +
      '" style="left:' + px(x) + ';top:' + px(y) + ';max-width:' + Math.min(W >= 720 ? 200 : chica ? 160 : 152, hueco) + 'px;--c:' + AL_COLOR[cls] + '" title="' + esc(c.nombre) + '">' +
      '<b><i></i>' + esc(st.tipo) + '</b><span>' + esc(sinEmoji(c.nombre)) + '</span></span>';
  }
  function salonHtml2(Wfull) {
    var A = aldeaDatos();
    var W = Math.min(Wfull, 768), k = W / 768;
    var calle = A.calle, filas = Math.ceil(calle.length / 2);
    var nT = Math.max(1, filas - 1);                     // el arte base ya trae 1 tramo de mesas (= 2 filas)
    var nS = A.literas.length;
    // durmientes: uno cada 2 filas de bancos (65 px), alternando pared izquierda / derecha
    // durmientes: cada uno en una fila de bancos (65 px de referencia), alternando paredes; paso ≥ alto de su placa (~92 px CSS)
    var PASO = Math.max(2, Math.ceil(66 / (65 * k) - 0.05));
    var finPlacas = nS ? 1315 + (nS - 1) * PASO * 65 + 72 / k : 1250;     // y (referencia) donde acaba la última placa
    var nBt = Math.max(0, Math.ceil((finPlacas + 70 / k - 1515) / 120));    // + cartel del muro antes de la pared
    var orden = ['a'];
    for (var i = 0; i < nT; i++) orden.push('t');
    orden.push('b');
    for (var j = 0; j < 1 + nBt; j++) orden.push('bt');   // el arte original ya trae 1
    orden.push('c');
    var html = [], plaqs = [], y = 0, off = {};
    orden.forEach(function (n) {
      var h = (S2C[n][1] - S2C[n][0]) * k;
      if (off[n] == null) off[n] = y;
      html.push('<img class="ws-s2-tramo' + (n === 'a' && A.frio ? ' ws-s2-helado' : '') + '" src="' + S2 + n + (n === 'a' && A.frio ? '_frio' : '') + '.webp" alt="" aria-hidden="true" decoding="async"' + (y > 900 ? ' loading="lazy"' : '') +
        ' style="top:' + px(y) + ';height:' + px(h) + '">');
      y += h;
    });
    var H = y;
    var dT = (nT - 1) * 358;                                 // desplazamiento (en px de referencia) que meten los tramos de mesas
    var cartelK = function (txt, ry, punto) { plaqs.push(cartelHtml(txt, W / 2, ry * k, k, punto, 'ws-cartel--c')); };
    // cabecera: estado del sistema (árbol) y cuota
    plaqs.push(cartelHtml(A.frio ? 'Yggdrasil helado · caído' : 'Yggdrasil vivo', 8, 8, k, A.frio ? '#FF4D4F' : '#3DDC84', 'ws-cartel--i'));
    // reloj de arena rúnico (cuota de 5 h) de pie en el estrado, junto a los tronos; su placa debajo
    if (A.cuota != null) {
      var escR = k < 0.7 ? 3 : 4;
      html.push('<div class="ws-s2-reloj" role="img" aria-label="Cuota de 5 horas: ' + Math.round(A.cuota) + ' %" style="left:' + px(640 * k) + ';top:' + px(250 * k) + '">' +
        relojHtml(A.cuota, escR) + '<i class="ws-s2-arena" aria-hidden="true" style="--a0:' + (8.5 * escR) + 'px;--a1:' + (14 * escR) + 'px"></i><span class="ws-cartel ws-cartel--reloj">Cuota 5 h<b>' + Math.round(A.cuota) + ' %</b></span></div>');
    }
    // luz viva: antorchas del estrado, de las mesas y de la puerta; latido del árbol (gateway)
    var luces = [[263, 318], [510, 318], [65, 605], [700, 595]];
    if (!A.frio) html.push('<span class="ws-s2-arbol" aria-hidden="true" style="left:' + px(384 * k) + ';top:' + px(250 * k) + ';--r:' + px(260 * k) + '"></span>');
    // capa animada del árbol: solo sus píxeles (caja de arte x70-320, y0-200; 1 px de arte = 2 px de referencia)
    var arb = A.frio ? 'arbol_helado.webp' : 'arbol_vivo.webp';
    html.push('<img class="ws-s2-yggd' + (A.frio ? ' ws-s2-yggd--helado' : '') + '" src="' + S2 + (reducido ? (A.frio ? 'a_frio' : 'a') + '.webp' : arb) + '" alt="" aria-hidden="true"' +
      ' style="left:' + px(140 * k) + ';top:0;width:' + px(500 * k) + ';height:' + px(400 * k) + (reducido ? ';display:none' : '') + '">');
    luces.forEach(function (l) { html.push('<span class="ws-sa-antorcha ws-s2-luz" aria-hidden="true" style="left:' + px(l[0] * k) + ';top:' + px(l[1] * k) + ';--r:' + px(120 * k) + '"></span>'); });
    var espera = calle.filter(function (c) { return c.estado === 'Error' || c.estado === 'Pendiente decisión'; }).length;
    cartelK(calle.length ? calle.length + (calle.length === 1 ? ' puesto' : ' puestos') + ' · ' + espera + ' te ' + (espera === 1 ? 'espera' : 'esperan') : 'Salón en calma', 446);
    // puestos: 2 por fila entre las mesas de banquete
    var ST = 192 * k, XS = [270, 498];
    calle.forEach(function (c, i) {
      var fila = Math.floor(i / 2), lado = i % 2;
      var cx = XS[lado] * k, top = (522 + 358 * fila) * k;
      var p = { x: cx - ST / 2, y: top, s: ST, z: Math.round(top + ST) + 10 };
      html.push(puestoSalonHtml(c, p));
      plaqs.push(placa2Html(c, cx + (lado ? -ST * 0.3 : ST * 0.3), top + ST * 0.97, lado ? 'izq' : 'der', false, W));
    });
    // bancos de dormir
    var y0b = (1315 + dT) * k;                             // 1.ª fila de bancos libre: deja sitio al cartel
    if (nS) plaqs.push(cartelHtml('Bancos de dormir · ' + nS, W / 2, y0b - 36, k, null, 'ws-cartel--c'));
    var cw = 150 * k, chh = cw * 0.5;
    A.literas.forEach(function (c, i) {
      var izq = i % 2 === 0, by = y0b + (i * PASO * 65 + 2) * k;
      var bx = (izq ? 118 : 650) * k;
      var spD = spriteDe(c), dS = 150 * k;                  // su estación durmiendo (gorro de dormir, manta, Z que suben)
      html.push('<span class="ws-s2-cama ws-s2-duerme" data-id="' + esc(c.id) + '" style="left:' + px(bx - dS / 2) + ';top:' + px(by - dS * 0.62) + ';width:' + px(dS) +
        ';--c:' + AL_COLOR.dormido + '"><img class="ws-p-img" src="' + spD.src + '"' + (spD.anim ? ' data-anim="' + spD.anim + '" data-poster="' + spD.src + '"' : '') +
        ' alt="" aria-hidden="true" width="256" height="256" decoding="async" loading="lazy"></span>');
      plaqs.push(placa2Html(c, (izq ? 196 : 579) * k, by - 2 * k, izq ? 'izq' : 'der', true, W));
    });
    // muro de trofeos: cada arma pintada en la pared = un chat archivado (las que sobran, en una repisa sobre la puerta)
    var yC = off.c, sal = A.salon;
    [[280, 1585], [498, 1585]].forEach(function (l) { html.push('<span class="ws-sa-antorcha ws-s2-luz" aria-hidden="true" style="left:' + px(l[0] * k) + ';top:' + px(yC + (l[1] - 1420) * k) + ';--r:' + px(120 * k) + '"></span>'); });
    cartelK(sal.length ? 'Muro de trofeos · ' + sal.length + (sal.length === 1 ? ' archivado' : ' archivados') : 'Muro de trofeos · sin archivados en este periodo',
      (yC / k) + 95 - 40 / k);
    sal.slice(0, S2_ARMAS.length).forEach(function (c, i) {
      var a = S2_ARMAS[i];
      html.push('<button type="button" class="ws-arma ws-s2-trofeo" data-id="' + esc(c.id) + '" style="left:' + px(a[0] * k) + ';top:' + px(yC + (a[1] - 1420) * k) +
        ';--rot:0deg" aria-label="' + esc(c.nombre + ' · archivado · ' + estacionDe(c).tipo) + '" title="' + esc(c.nombre) + '"></button>');
    });
    var sobran = sal.slice(S2_ARMAS.length);
    if (sobran.length) {
      var ver = alVerTodas ? sobran : sobran.slice(0, AL_MAX_ARMAS);
      var celda = W < 600 ? 2 : 3, paso = celda === 2 ? 27 : 40, utilW = W - 24, porFila = Math.max(4, Math.floor(utilW / (paso + 6))), FH = celda === 2 ? 48 : 66;
      var nf = Math.ceil(ver.length / porFila);
      var extra = ver.map(function (c, q) {
        var f = Math.floor(q / porFila), cc = q % porFila, enFila = Math.min(porFila, ver.length - f * porFila), x0 = (utilW - enFila * (paso + 6)) / 2;
        return '<button type="button" class="ws-arma" data-id="' + esc(c.id) + '" style="left:' + px(x0 + cc * (paso + 6) + (paso + 6) / 2) + ';top:' + px(10 + f * FH + FH * 0.42) +
          ';--rot:0deg" aria-label="' + esc(c.nombre + ' · archivado') + '" title="' + esc(c.nombre) + '">' + armaHtml(c, celda) + '</button>';
      }).join('');
      html.push('<div class="ws-sa-trofeos" style="left:12px;top:' + px(H + 8) + ';width:' + px(utilW) + ';height:' + px(nf * FH + 12) + ';--fh:' + FH + 'px">' + extra + '</div>');
      H += nf * FH + 28;
      if (sobran.length > AL_MAX_ARMAS) {
        html.push('<button type="button" class="ws-al-mas" style="top:' + px(H) + '" data-al="mas">' + (alVerTodas ? 'Ver menos trofeos' : 'Ver los ' + sal.length + ' trofeos') + '</button>');
        H += 58;
      }
    }
    return '<div class="ws-al ws-s2' + (A.frio ? ' frio' : '') + '" style="height:' + Math.ceil(H) + 'px;width:' + W + 'px;--k:' + k.toFixed(4) + '">' +
      html.join('') + '<div class="ws-al-plaqs">' + plaqs.join('') + '</div>' +
      (A.frio ? '<div class="ws-al-escarcha" aria-hidden="true"></div>' : '') + '</div>' +
      '<p class="ws-al-nota">' + calle.length + ' puestos en el salón (' + espera + ' te esperan) · ' + nS + ' en los bancos de dormir · ' + sal.length +
      (sal.length === 1 ? ' trofeo' : ' trofeos') + ' en el muro' +
      (A.auto ? ' (incluye ' + A.auto + (A.auto === 1 ? ' chat dormido' : ' chats dormidos') + ' más de ' + AL_DIAS_LITERAS + ' días)' : '') + '</p>';
  }

  // Solo se animan los puestos visibles: fuera de pantalla, póster estático
  function vigilarAldea(root) {
    if (observador) observador.disconnect();
    var imgs = root.querySelectorAll('img[data-anim]');
    if (!imgs.length || reducido || !('IntersectionObserver' in window)) return;
    observador = new IntersectionObserver(function (entradas) {
      entradas.forEach(function (en) {
        var im = en.target, quiero = en.isIntersecting ? im.dataset.anim : im.dataset.poster;
        if (im.getAttribute('src') !== quiero) im.setAttribute('src', quiero);
      });
    }, { rootMargin: '80px' });
    imgs.forEach(function (im) { observador.observe(im); });
  }

  function vigilarVideos(root) {
    if (observador) observador.disconnect();
    var videos = root.querySelectorAll('video');
    if (!videos.length) return;
    if (reducido || !('IntersectionObserver' in window)) return;
    observador = new IntersectionObserver(function (entradas) {
      entradas.forEach(function (en) {
        var v = en.target;
        if (en.isIntersecting) { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
        else v.pause();
      });
    }, { rootMargin: '120px' });
    videos.forEach(function (v) { observador.observe(v); });
  }

  // Respaldo en cascada: video → póster → tarjeta de color (eventos de error capturados en el contenedor)
  function alFallarMedia(e) {
    var t = e.target;
    if (!t || !t.closest) return;
    var escena = t.closest('.ws-tile-scene');
    if (!escena) return;
    if (t.tagName === 'SOURCE' || t.tagName === 'VIDEO') {
      var video = t.tagName === 'VIDEO' ? t : t.parentNode;
      var poster = video.getAttribute('data-poster');
      if (poster) {
        var img = document.createElement('img');
        img.className = 'ws-tile-media'; img.alt = ''; img.src = ASSETS + poster;
        video.replaceWith(img);
      } else video.remove();
    } else if (t.tagName === 'IMG') {
      t.remove();
    }
  }

  /* ---------- diálogo con la tarjeta del chat ---------- */
  function abrirChat(id) {
    var c = state.data && state.data.chats.find(function (x) { return x.id === id; });
    if (!c) return;
    var dlg = $('wsDlg');
    dlg.querySelector('.ws-dlg-body').innerHTML = cardHtml(c, state.data.umbrales);
    if (typeof dlg.showModal === 'function') dlg.showModal(); else dlg.setAttribute('open', '');
    dlg.querySelector('.ws-dlg-close').focus();
  }
  function cerrarChat() {
    var dlg = $('wsDlg');
    if (typeof dlg.close === 'function') dlg.close(); else dlg.removeAttribute('open');
  }

  /* ---------- render ---------- */
  function render() {
    var d = state.data;
    if (!d) return;
    var base = d.chats.filter(enPeriodo);
    var counts = {};
    base.forEach(function (c) { counts[c.estado] = (counts[c.estado] || 0) + 1; });
    if (state.estado && !counts[state.estado]) state.estado = '';
    $('wsChips').innerHTML = '<button type="button" class="ws-chip' + (state.estado ? '' : ' active') + '" data-wse="">Todos <b>' + base.length + '</b></button>' +
      ESTADOS.map(function (e) {
        var n = counts[e] || 0;
        return '<button type="button" class="ws-chip' + (state.estado === e ? ' active' : '') + '" data-wse="' + esc(e) + '" data-e="' + ESTADO_CLASE[e] + '"' + (n ? '' : ' disabled') + '><i></i>' + esc(e) + ' <b>' + n + '</b></button>';
      }).join('');
    var lista = state.estado ? base.filter(function (c) { return c.estado === state.estado; }) : base;
    var taller = state.vista === 'taller';
    $('wsVista').querySelectorAll('[data-wsv]').forEach(function (b) {
      var on = b.dataset.wsv === state.vista;
      b.classList.toggle('tab--active', on); b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    $('wsGrid').hidden = taller;
    $('wsTaller').hidden = !taller;
    var visibles;
    if (taller) {
      // El gran salón muestra TODOS los chats abiertos (el periodo solo filtra el muro de trofeos)
      var tw = $('wsTaller');
      tw.className = 'ws-aldea';
      alAncho = tw.clientWidth || Math.min(window.innerWidth - 32, 1200);
      tw.innerHTML = salonHtml2(alAncho);   // salonHtml (v1) queda como respaldo
      visibles = d.chats.filter(function (c) { return !c.archivado; }).length || 1;
      $('wsGrid').innerHTML = '';
      vigilarAldea(tw);
    } else {
      visibles = lista.length;
      var g = $('wsGrid');
      g.className = 'ws-taller ws-lista';
      g.innerHTML = listaHtml(lista);
      $('wsTaller').innerHTML = '';
      vigilarVideos(g);
    }
    $('wsEmpty').hidden = visibles > 0;
    $('wsEmptyText').textContent = state.periodo === 'hoy' ? 'Hoy no hubo actividad en ningún chat.' : 'No hay chats en este periodo.';
    var q = $('wsQuota');
    q.innerHTML = quotaHtml(d.cuota);
    q.hidden = !d.cuota;
    $('wsGen').textContent = 'Datos de ' + hace(d.generado) + ' · ' + (taller
      ? 'gran salón con los ' + d.resumen.vivos + ' chats abiertos'
      : state.periodo === 'todo' ? 'mostrando ' + visibles + ', incluidos los cerrados con /new'
      : 'mostrando ' + visibles + ' de ' + d.resumen.vivos + ' chats abiertos');
    var badge = $('badge-workshop');
    if (badge) {
      var pend = d.chats.filter(function (c) { return !c.archivado && (c.estado === 'Pendiente decisión' || c.estado === 'Error'); }).length;
      badge.textContent = pend ? String(pend) : '';
    }
  }

  function copiar(texto, btn) {
    function ok() { var t = btn.textContent; btn.textContent = 'Copiado ✓'; btn.classList.add('done'); setTimeout(function () { btn.textContent = t; btn.classList.remove('done'); }, 1800); }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(texto).then(ok, function () { respaldo(); });
    } else respaldo();
    function respaldo() {
      var ta = document.createElement('textarea');
      ta.value = texto; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); ok(); } catch (e) { window.prompt('Copia este texto:', texto); }
      document.body.removeChild(ta);
    }
  }

  function alCopiar(e) {
    var b = e.target.closest('.ws-copy'); if (!b) return;
    var c = state.data.chats.find(function (x) { return x.id === b.dataset.id; });
    if (c) copiar(c.prompt_traspaso, b);
  }

  function asegurarDialogo() {
    if ($('wsDlg')) return;
    var dlg = document.createElement('dialog');
    dlg.id = 'wsDlg'; dlg.className = 'ws-dlg'; dlg.setAttribute('aria-label', 'Detalle del chat');
    dlg.innerHTML = '<button type="button" class="ws-dlg-close" aria-label="Cerrar">✕</button><div class="ws-dlg-body"></div>';
    $(SECTION_ID).appendChild(dlg);
    dlg.addEventListener('click', function (e) {
      if (e.target === dlg || e.target.closest('.ws-dlg-close')) { cerrarChat(); return; }
      alCopiar(e);
    });
  }

  function bind() {
    asegurarDialogo();
    $('wsPeriod').addEventListener('click', function (e) {
      var b = e.target.closest('[data-wsp]'); if (!b) return;
      state.periodo = b.dataset.wsp;
      this.querySelectorAll('.tab').forEach(function (t) { t.classList.toggle('tab--active', t === b); });
      render();
    });
    $('wsVista').addEventListener('click', function (e) {
      var b = e.target.closest('[data-wsv]'); if (!b) return;
      state.vista = b.dataset.wsv;
      try { localStorage.setItem('ws-vista', state.vista); } catch (x) { /* nada */ }
      render();
    });
    $('wsChips').addEventListener('click', function (e) {
      var b = e.target.closest('[data-wse]'); if (!b || b.disabled) return;
      state.estado = b.dataset.wse; render();
    });
    $('wsQuota').addEventListener('click', function (e) {
      var b = e.target.closest('[data-wsu]'); if (!b) return;
      state.unidad = b.dataset.wsu; render();
    });
    $('wsGrid').addEventListener('click', function (e) {
      var t = e.target.closest('.ws-tile'); if (t) abrirChat(t.dataset.id);
    });
    $('wsGrid').addEventListener('error', alFallarMedia, true);
    $('wsTaller').addEventListener('click', function (e) {
      if (e.target.closest('[data-al="mas"]')) { alVerTodas = !alVerTodas; render(); return; }
      var t = e.target.closest('.ws-p, .ws-arma, .ws-plaq, .ws-tab, .ws-s2-cama'); if (t) abrirChat(t.dataset.id);
    });
    var tRes = null;
    window.addEventListener('resize', function () {
      clearTimeout(tRes);
      tRes = setTimeout(function () {
        var tw = $('wsTaller');
        if (state.vista === 'taller' && !tw.hidden && Math.abs((tw.clientWidth || 0) - alAncho) > 24) render();
      }, 200);
    });
    $('wsRefresh').addEventListener('click', function () { actualizar(); });
  }

  async function cargarManifiesto() {
    if (state.manifiesto !== undefined) return;
    try {
      var m = await getJSON(ASSETS + 'manifest.json');
      state.manifiesto = new Set(m.archivos || []);
    } catch (e) { state.manifiesto = null; }
  }

  function boton(ocupado, texto) {
    var btn = $('wsRefresh');
    btn.disabled = ocupado; btn.textContent = texto;
  }

  async function cargar() {
    boton(true, '↻ Actualizando…');
    try {
      await cargarManifiesto();
      await cargarSalon();
      state.data = await leerDatos();
      render();
    } catch (e) {
      console.warn('[workshop]', e);
      $('wsGen').textContent = 'No se pudieron leer los datos del taller.';
      if (!state.data) { $('wsEmpty').hidden = false; $('wsEmptyText').textContent = 'Todavía no hay datos del taller.'; }
    } finally {
      boton(false, '↻ Actualizar');
    }
  }

  // Botón Actualizar: pide datos frescos al PC (vía almacén) y espera hasta 2 min; si no hay almacén, relee.
  async function actualizar() {
    var antes = state.data && state.data.generado;
    if (!(await pedirActualizacion())) return cargar();
    boton(true, '↻ Pidiendo al PC…');
    var fin = Date.now() + 120000;
    try {
      while (Date.now() < fin) {
        await dormir(5000);
        var d = await leerDatos();
        if (d && d.generado !== antes) { state.data = d; render(); return; }
        boton(true, '↻ Esperando al PC… ' + Math.ceil((fin - Date.now()) / 1000) + ' s');
      }
      $('wsGen').textContent = 'El PC no respondió en 2 min (¿apagado?). Se muestran los últimos datos.';
    } catch (e) {
      console.warn('[workshop]', e);
    } finally {
      boton(false, '↻ Actualizar');
    }
  }

  function initWorkshop() {
    var sec = $(SECTION_ID);
    if (!sec || sec.dataset.initialized) return;
    sec.dataset.initialized = 'true';
    bind();
    cargar();
  }

  function onHash() {
    if (window.location.hash.replace('#', '') === 'workshop') initWorkshop();
  }
  window.addEventListener('hashchange', onHash);
  onHash();
  window.initWorkshop = initWorkshop;
})();
