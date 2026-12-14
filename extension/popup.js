const $ = id => document.getElementById(id);
function pintar() {
  chrome.runtime.sendMessage({ tipo: 'estado' }, r => {
    const n = r && r.pya ? Object.keys(r.pya.precios || {}).length : 0;
    const f = n ? new Date(r.pya.fecha).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short' }) : '';
    $('estado').innerHTML = n
      ? `<b>${n}</b> precios de PedidosYa guardados (último: ${f}).`
      : 'Todavía no hay precios leídos.';
    if (!(r && r.ubic)) $('estado').innerHTML += '<br><small>Abrí Changuito una vez para que la extensión sepa tu dirección y compare solo con súpers cercanos.</small>';
  });
}
$('borrar').onclick = () => chrome.runtime.sendMessage({ tipo: 'borrar' }, pintar);
pintar();
