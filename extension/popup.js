const $ = id => document.getElementById(id);
const MAYORISTAS = { maxiconsumo: 'Maxiconsumo', diarco: 'Diarco', vital: 'Vital', yaguar: 'Yaguar', makro: 'Makro', nini: 'Nini', basualdo: 'Mayorista Basualdo', 'oscardavid': 'Oscar David', 'atomo': 'Átomo', 'micropack': 'Micropack' };
let tab = null;

function pintar() {
  chrome.runtime.sendMessage({ tipo: 'estado' }, r => {
    const t = (r && r.tiendas) || {};
    const ks = Object.keys(t).filter(k => Object.keys(t[k].precios || {}).length);
    $('lista').innerHTML = ks.length ? ks.map(k => {
      const f = new Date(t[k].fecha).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short' });
      return `<li><span><b>${k}</b>${t[k].mayorista ? ' · mayorista' : ''}<br><small>${Object.keys(t[k].precios).length} precios · ${f}</small></span><button data-k="${k}">Borrar</button></li>`;
    }).join('') : '<li><small>Todavía no hay precios leídos.</small></li>';
    if (!(r && r.ubic)) $('lista').insertAdjacentHTML('afterend', '<p><small>Abrí Changuito una vez para que la extensión sepa tu dirección y compare solo con súpers cercanos.</small></p>');
    $('lista').querySelectorAll('button').forEach(b => b.onclick = () => chrome.runtime.sendMessage({ tipo: 'borrar', nombre: b.dataset.k }, pintar));
  });
}

chrome.tabs.query({ active: true, currentWindow: true }, ([t]) => {
  tab = t;
  let host = '';
  try { host = new URL(t.url).hostname.replace(/^www\./, ''); } catch (e) {}
  if (!/^https?:/.test(t.url || '') || /pedidosya|bchanguito\.github\.io/.test(host)) { $('leer').hidden = true; return; }
  const k = Object.keys(MAYORISTAS).find(k => host.includes(k));
  $('nombre').value = k ? MAYORISTAS[k] : host.split('.')[0].replace(/^./, c => c.toUpperCase());
  $('mayorista').checked = !!k;
});

$('btnLeer').onclick = async () => {
  const T = { nombre: $('nombre').value.trim() || 'Comercio', app: false, mayorista: $('mayorista').checked };
  await chrome.scripting.insertCSS({ target: { tabId: tab.id }, files: ['lector.css'] });
  await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: t => { window.__chgTienda = t; }, args: [T] });
  await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['lector.js'] });
  $('btnLeer').textContent = '✓ Leyendo… recorré la página';
  setTimeout(pintar, 4000);
};
$('borrar').onclick = () => chrome.runtime.sendMessage({ tipo: 'borrar' }, pintar);
pintar();
