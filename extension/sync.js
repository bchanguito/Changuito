// Corre en la página de Changuito: pasa los precios leídos (PedidosYa, mayoristas) a la app
// como tiendas propias y le cuenta a la extensión dónde vivís.
(async () => {
  // avisa a la app que la extensión está instalada (para no mostrar el cartel de instalación)
  document.documentElement.dataset.changuitoExt = chrome.runtime.getManifest().version;
  const leer = k => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } };

  // 1) Ubicación y radio, para comparar solo con supermercados cercanos
  const st = leer('changuito3') || {}, casa = leer('changuito-casa');
  if (casa && casa.ll) chrome.runtime.sendMessage({ tipo: 'ubic', ubic: { ll: casa.ll, radio: st.radio || 10 } });

  // 2) Precios leídos -> una tienda de la app por cada comercio
  const r = await chrome.runtime.sendMessage({ tipo: 'estado' });
  const todas = (r && r.tiendas) || {};
  const BAR = leer('changuito-barrio') || [];
  let cambio = false;
  for (const [nombre, d] of Object.entries(todas)) {
    if (!d.precios || !Object.keys(d.precios).length) continue;
    const clave = 'ext:' + nombre;
    let t = BAR.find(b => b.ext === clave) || BAR.find(b => b.ext === 'pya' && nombre === 'PedidosYa Market') ||
      BAR.find(b => (b.nombre || '').toLowerCase() === nombre.toLowerCase());
    if (!t) {
      t = { id: 'b-' + nombre.toLowerCase().replace(/[^a-z0-9]+/g, '-'), nombre: d.mayorista ? nombre + ' (mayorista)' : nombre, ub: '', precios: {}, app: !!d.app, pct: 0, tope: 0, saldo: 0, envio: 0 };
      BAR.push(t);
    }
    const antes = JSON.stringify(t.precios || {});
    t.precios = Object.assign(t.precios || {}, d.precios);
    t.ext = clave; t.mayorista = !!d.mayorista; t.actualizado = d.fecha;
    if (JSON.stringify(t.precios) !== antes) cambio = true;
  }
  if (!cambio) return;
  localStorage.setItem('changuito-barrio', JSON.stringify(BAR));
  // si la app ya arrancó con los datos viejos, recargamos una sola vez
  if (document.readyState !== 'loading' && !sessionStorage.getItem('chg-sync')) {
    sessionStorage.setItem('chg-sync', '1'); location.reload();
  }
})();
