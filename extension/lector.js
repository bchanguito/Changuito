// Lee los precios que ya están en pantalla (PedidosYa o la tienda online de un mayorista).
// Solo LEE: no inicia sesión, no toca el carrito ni compra.
(() => {
  if (window.__chgLector) return; window.__chgLector = true;
  const T = window.__chgTienda || (/pedidosya/.test(location.hostname)
    ? { nombre: 'PedidosYa Market', app: true, mayorista: false }
    : { nombre: location.hostname.replace(/^www\./, ''), app: false, mayorista: false });
  // Mayoristas: "Bulto x 12", "Caja x 6", "Fardo x 6" -> precio por unidad
  const BULTO = /\b(?:bulto|fardo|display|caja cerrada|pack cerrado|caja)\s*(?:x|de|por)?\s*(\d{1,3})\b/i;
  const PRECIO = /^\s*\$\s?\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?\s*$/;
  const PROMO = /(\d{1,2}\s?%|\b[2-6]\s?x\s?[1-5]\b|2da|2do|segund|off\b|descuento|ahorr|promo)/i;
  const fmt = n => '$' + Math.round(n).toLocaleString('es-AR');
  const vistos = new Map(); // id -> resultado
  let n = 0;

  const precioDe = t => { const m = t.replace(/\s/g, '').match(/\$(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?/); return m ? parseFloat(m[1].replace(/\./g, '') + (m[2] ? '.' + m[2] : '')) : null; };
  const tachado = el => { for (let e = el, i = 0; e && i < 4; e = e.parentElement, i++) { if (/^(DEL|S|STRIKE)$/.test(e.tagName) || getComputedStyle(e).textDecorationLine.includes('line-through')) return true; } return false; };

  function tarjetas() {
    const nodos = [...document.querySelectorAll('body *')].filter(e =>
      e.childElementCount === 0 && PRECIO.test(e.textContent) && e.offsetParent !== null && !e.closest('#chg-panel'));
    const cards = new Map();
    for (const p of nodos) {
      let c = p.parentElement;
      for (let i = 0; c && i < 8; i++, c = c.parentElement) {
        const txt = c.innerText || '';
        if (c.querySelector('img') && txt.length > 12 && txt.length < 500) break;
      }
      if (!c || c === document.body) continue;
      if (!cards.has(c)) cards.set(c, []);
      cards.get(c).push(p);
    }
    const out = [];
    for (const [c, precios] of cards) {
      const vivos = precios.filter(p => !tachado(p)).map(p => precioDe(p.textContent)).filter(Boolean);
      const lista = precios.filter(tachado).map(p => precioDe(p.textContent)).filter(Boolean);
      if (!vivos.length) continue;
      // nombre: el texto más largo de la tarjeta que no sea precio ni etiqueta de promo
      let nom = null, nomEl = null;
      const cand = [...c.querySelectorAll('h1,h2,h3,h4,p,span,div')].filter(e => e.childElementCount === 0);
      for (const e of cand) {
        const t = (e.textContent || '').trim();
        if (t.length < 6 || t.length > 140 || /\$/.test(t) || (PROMO.test(t) && t.length < 25)) continue;
        if (!nom || t.length > nom.length) { nom = t; nomEl = e; }
      }
      const alt = c.querySelector('img[alt]')?.alt || '';
      if ((!nom || nom.length < 10) && alt.length > 8) nom = alt;
      if (!nom) continue;
      const promo = [...c.querySelectorAll('span,div,p')].map(e => e.childElementCount === 0 ? e.textContent.trim() : '')
        .find(t => t && t.length < 30 && PROMO.test(t) && !/\$/.test(t)) || '';
      let precio = Math.min(...vivos), uni = 1;
      if (T.mayorista) {
        const b = (nom + ' ' + (c.innerText || '')).match(BULTO);
        // si la tarjeta muestra un solo precio y es por bulto, lo pasamos a precio por unidad
        if (b && +b[1] > 1 && +b[1] <= 200 && vivos.length === 1) { uni = +b[1]; precio = precio / uni; nom = nom.replace(BULTO, ' ').trim(); }
      }
      if (!c.dataset.chgId) c.dataset.chgId = 'c' + (++n);
      out.push({ id: c.dataset.chgId, nombre: nom, precio, uni, lista: lista[0] || null, promo, el: c, nomEl });
    }
    return out;
  }

  function etiqueta(it, r) {
    it.el.querySelector(':scope .chg-tag')?.remove();
    if (!r || !r.ok || !r.sup) return;
    const tag = document.createElement('div');
    const dif = r.pya - r.sup.pr;
    if (dif > 1) {
      tag.className = 'chg-tag mas';
      tag.textContent = `🛒 ${it.uni > 1 ? 'c/u ' + fmt(r.pya) + ' acá · ' : ''}${fmt(r.sup.pr)} en ${r.sup.cadena}${r.sup.promo && r.sup.promo !== 'Precio promocional' ? ' (' + r.sup.promo + ')' : r.sup.promo ? ' (en promo)' : ''} · ${Math.round(dif / r.pya * 100)}% menos`;
    } else {
      tag.className = 'chg-tag ok';
      tag.textContent = `✓ Conviene acá${it.uni > 1 ? ' (' + fmt(r.pya) + ' c/u)' : ''} · súper: ${fmt(r.sup.pr)} en ${r.sup.cadena}`;
    }
    tag.title = 'Changuito: comparado con ' + r.desc;
    (it.nomEl?.parentElement || it.el).appendChild(tag);
  }

  function panel() {
    const rs = [...vistos.values()].filter(r => r.ok && r.sup);
    let p = document.getElementById('chg-panel');
    if (!rs.length) return;
    if (!p) {
      p = document.createElement('div'); p.id = 'chg-panel';
      document.body.appendChild(p);
    }
    const caros = rs.filter(r => r.pya - r.sup.pr > 1);
    const ahorro = caros.reduce((s, r) => s + (r.pya - r.sup.pr), 0);
    p.innerHTML = `<button title="Cerrar">×</button><b>Changuito</b> · ${T.nombre}<br>${rs.length} productos comparados.<br>` +
      `${caros.length ? `<b>${caros.length}</b> están más baratos en el súper (ahorrás hasta <b>${fmt(ahorro)}</b>).` : 'Todo lo que ves conviene comprarlo acá.'}` +
      (T.app ? `<small>Recordá que tu descuento del trabajo o saldo a favor se aplica después en Changuito.</small>` : T.mayorista ? `<small>Fijate que el precio sea final con IVA y si hay compra mínima.</small>` : '') +
      `<a href="https://bchanguito.github.io/Changuito/" target="_blank" rel="noopener">Abrir Changuito con estos precios</a>`;
    p.querySelector('button').onclick = () => p.remove();
  }

  let ocupado = false;
  async function escanear() {
    if (ocupado) return; ocupado = true;
    try {
      const its = tarjetas();
      const nuevos = its.filter(it => { const r = vistos.get(it.id); return !r || r.pya !== it.precio; });
      if (nuevos.length) {
        const res = await chrome.runtime.sendMessage({ tipo: 'comparar', tienda: T, items: nuevos.map(({ id, nombre, precio }) => ({ id, nombre, precio })) });
        if (Array.isArray(res)) for (const r of res) { r.pya = nuevos.find(x => x.id === r.id).precio; vistos.set(r.id, r); }
      }
      for (const it of its) { const r = vistos.get(it.id); if (r && !it.el.querySelector(':scope .chg-tag')) etiqueta(it, r); }
      panel();
    } catch (e) { console.warn('[Changuito]', e); }
    ocupado = false;
  }

  let t = null;
  new MutationObserver(() => { clearTimeout(t); t = setTimeout(escanear, 900); })
    .observe(document.body, { childList: true, subtree: true });
  setTimeout(escanear, 1500);
})();
