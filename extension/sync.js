// Corre en la página de Changuito: pasa los precios leídos en PedidosYa a la app
// (como la tienda "PedidosYa Market") y le cuenta a la extensión dónde vivís.
(async () => {
  // avisa a la app que la extensión está instalada (para no mostrar el cartel de instalación)
  document.documentElement.dataset.changuitoExt = chrome.runtime.getManifest().version;
  const leer = k => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } };

  // 1) Ubicación y radio, para comparar solo con supermercados cercanos
  const st = leer('changuito3') || {}, casa = leer('changuito-casa');
  if (casa && casa.ll) chrome.runtime.sendMessage({ tipo: 'ubic', ubic: { ll: casa.ll, radio: st.radio || 10 } });

  // 2) Precios de PedidosYa -> tienda "PedidosYa Market" de la app
  const { pya } = await chrome.storage.local.get('pya');
  if (!pya || !pya.precios || !Object.keys(pya.precios).length) return;
  const BAR = leer('changuito-barrio') || [];
  let t = BAR.find(b => b.ext === 'pya') || BAR.find(b => /pedidos ?ya/i.test(b.nombre || ''));
  if (!t) { t = { id: 'b-pya', nombre: 'PedidosYa Market', ub: '', precios: {}, app: true, pct: 0, tope: 0, saldo: 0, envio: 0 }; BAR.push(t); }
  const antes = JSON.stringify(t.precios || {});
  t.precios = Object.assign(t.precios || {}, pya.precios);
  t.app = true; t.ext = 'pya'; t.actualizado = pya.fecha;
  if (JSON.stringify(t.precios) === antes) return;
  localStorage.setItem('changuito-barrio', JSON.stringify(BAR));
  // si la app ya arrancó con los datos viejos, recargamos una sola vez
  if (document.readyState !== 'loading' && !sessionStorage.getItem('chg-sync')) {
    sessionStorage.setItem('chg-sync', '1'); location.reload();
  }
})();
