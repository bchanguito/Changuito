// Service worker: carga el catálogo de Changuito, empareja productos y guarda los precios leídos.
importScripts('match.js');

const BASE = 'https://bchanguito.github.io/Changuito/data/';
let cat = null, cargando = null;

async function catalogo() {
  if (cat) return cat;
  if (!cargando) cargando = (async () => {
    const [P, S] = await Promise.all([
      fetch(BASE + 'productos.json').then(r => r.json()),
      fetch(BASE + 'sucursales.json').then(r => r.json())
    ]);
    cat = { I: CHG.crearIndice(P), P, S, porEan: new Map(P.map((p, i) => [p[0], i])) };
    return cat;
  })().catch(e => { cargando = null; throw e; });
  return cargando;
}

const km = (a, b, c, d) => {
  const r = Math.PI / 180, x = (c - a) * r, y = (d - b) * r;
  const h = Math.sin(x / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin(y / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(h));
};

// Cadenas con sucursal dentro del radio del usuario (si Changuito ya nos pasó su ubicación).
async function cadenasCerca() {
  const { S } = await catalogo();
  const { ubic } = await chrome.storage.local.get('ubic');
  if (!ubic || !ubic.ll) return null;
  const radio = ubic.radio || 10, ok = new Set();
  for (const s of S.suc) if (km(ubic.ll[0], ubic.ll[1], s[2], s[3]) <= radio) ok.add(s[0]);
  return ok;
}

// Mejor precio de súper para un producto (respeta la cantidad mínima de las promos: acá se mira 1 unidad).
function mejorSuper(p, cerca, cadenas) {
  let m = null;
  for (const o of p[4]) {
    if (cerca && !cerca.has(o[0])) continue;
    const [tipo, nmin] = (o[3] || 'Precio promocional|1').split('|');
    const promo = o[2] && (+nmin || 1) <= 1 ? o[2] : 0; // promos que valen comprando 1 sola unidad
    const pr = promo || o[1];
    if (!m || pr < m.pr) m = { pr, cadena: cadenas[o[0]], promo: promo ? tipo : '' };
  }
  return m;
}

async function comparar(items) {
  const c = await catalogo(), cerca = await cadenasCerca();
  const { pya = { precios: {}, nombres: {} } } = await chrome.storage.local.get('pya');
  const out = [];
  for (const it of items) {
    const r = CHG.buscar(c.I, it.nombre);
    if (!r) { out.push({ id: it.id, ok: false }); continue; }
    const p = c.P[r.i], sup = mejorSuper(p, cerca, c.S.cadenas);
    pya.precios[p[0]] = it.precio;
    pya.nombres[p[0]] = it.nombre;
    out.push({ id: it.id, ok: true, ean: p[0], desc: p[1], sup, pya: it.precio });
  }
  pya.fecha = Date.now();
  await chrome.storage.local.set({ pya });
  return out;
}

chrome.runtime.onMessage.addListener((msg, _s, responder) => {
  if (msg.tipo === 'comparar') { comparar(msg.items).then(responder, e => responder({ error: String(e) })); return true; }
  if (msg.tipo === 'ubic') { chrome.storage.local.set({ ubic: msg.ubic }); }
  if (msg.tipo === 'estado') {
    chrome.storage.local.get(['pya', 'ubic']).then(responder); return true;
  }
  if (msg.tipo === 'borrar') { chrome.storage.local.remove('pya').then(() => responder(true)); return true; }
});
