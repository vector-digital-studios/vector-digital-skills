// medir_salon.mjs — prueba real del Salón de agentes en Chrome headless (puppeteer-core).
// Comprueba: se pinta .ws-s2, hay img[data-anim], 0 errores de consola, 0 choques entre placas/carteles
// y ninguna placa fuera del salón, a cada ancho pedido. Opcional: guarda capturas PNG (2x).
//
// Uso:
//   node medir_salon.mjs [url] [anchos] [--capturas carpeta]
//   node medir_salon.mjs http://127.0.0.1:8765/ 360,390,1080 --capturas ../docs
// Requisitos: puppeteer-core instalable (npm i puppeteer-core) o PUPPETEER_CORE_DIR=<carpeta con node_modules>;
//             Chrome/Edge en CHROME_PATH o en la ruta estándar de Windows/macOS/Linux.
// Sale con código 1 si algo falla. Licencia MIT.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';

function cargarPuppeteer() {
  const req = createRequire(process.env.PUPPETEER_CORE_DIR ? path.join(process.env.PUPPETEER_CORE_DIR, 'x.js') : import.meta.url);
  return req('puppeteer-core');
}
function buscarChrome() {
  const c = [process.env.CHROME_PATH,
    'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'];
  const e = c.find(x => x && fs.existsSync(x));
  if (!e) throw new Error('No encuentro Chrome: define CHROME_PATH');
  return e;
}

const args = process.argv.slice(2);
const iCap = args.indexOf('--capturas');
const capturas = iCap >= 0 ? args.splice(iCap, 2)[1] : null;
const url = args[0] || 'http://127.0.0.1:8765/';
const anchos = (args[1] || '360,390,1080').split(',').map(Number);
const sep = url.includes('?') ? '&' : '?';

const puppeteer = cargarPuppeteer();
const b = await puppeteer.launch({ executablePath: buscarChrome(), args: ['--no-first-run', '--autoplay-policy=no-user-gesture-required'] });
let fallos = 0;

async function abrir(ancho, extra, alto = 900) {
  const p = await b.newPage();
  const errores = [];
  p.on('console', m => { if (m.type() === 'error') errores.push(m.text()); });
  p.on('pageerror', e => errores.push(String(e)));
  await p.setViewport({ width: ancho, height: alto, deviceScaleFactor: capturas ? 2 : 1 });
  await p.goto(url + sep + extra, { waitUntil: 'networkidle0', timeout: 90000 });
  return { p, errores };
}

for (const ancho of anchos) {
  const { p, errores } = await abrir(ancho, 'vista=taller');
  await p.waitForSelector('.ws-s2', { timeout: 30000 });
  await new Promise(r => setTimeout(r, 1500));
  const r = await p.evaluate(() => {
    const root = document.querySelector('.ws-s2').getBoundingClientRect();
    const els = [...document.querySelectorAll('.ws-s2 .ws-tab, .ws-s2 .ws-cartel')].map(e => {
      const q = e.getBoundingClientRect();
      return { t: e.textContent.slice(0, 28), x: q.left - root.left, y: q.top - root.top, w: q.width, h: q.height };
    });
    const choques = [];
    for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) {
      const a = els[i], c = els[j];
      if (a.x < c.x + c.w - 0.5 && c.x < a.x + a.w - 0.5 && a.y < c.y + c.h - 0.5 && c.y < a.y + a.h - 0.5) choques.push(a.t + ' ✕ ' + c.t);
    }
    const fuera = els.filter(e => e.x < -0.5 || e.x + e.w > root.width + 0.5).map(e => e.t);
    return { W: Math.round(root.width), H: Math.round(root.height), placas: els.length, anim: document.querySelectorAll('img[data-anim]').length, choques, fuera };
  });
  const ok = r.anim > 0 && r.placas > 0 && !r.choques.length && !r.fuera.length && !errores.length;
  if (!ok) fallos++;
  console.log(`${ok ? 'OK ' : 'MAL'} ${ancho}px · salón ${r.W}x${r.H} · placas ${r.placas} · img[data-anim] ${r.anim} · choques ${r.choques.length} · fuera ${r.fuera.length} · errores consola ${errores.length}`);
  if (!ok) console.log(JSON.stringify({ choques: r.choques, fuera: r.fuera, errores }, null, 1));
  if (capturas && ancho === 390) {
    fs.mkdirSync(capturas, { recursive: true });
    await p.screenshot({ path: path.join(capturas, 'primera-pantalla.png') });
    const el = await p.$('#pillar-workshop');
    await el.screenshot({ path: path.join(capturas, 'salon-completo.png') });
  }
  await p.close();
}

if (capturas) {
  const a = await abrir(390, 'vista=taller&caido=1');
  await a.p.waitForSelector('.ws-s2-helado, .ws-s2-yggd--helado', { timeout: 30000 });
  await new Promise(r => setTimeout(r, 1500));
  await a.p.screenshot({ path: path.join(capturas, 'gateway-caido.png') });
  await a.p.close();
  const l = await abrir(390, 'vista=lista', 1400);
  await l.p.waitForSelector('#wsGrid > *', { timeout: 30000 });
  await new Promise(r => setTimeout(r, 2500));
  await l.p.screenshot({ path: path.join(capturas, 'vista-lista.png') });
  await l.p.close();
  console.log('capturas →', capturas);
}
await b.close();
process.exit(fallos ? 1 : 0);
