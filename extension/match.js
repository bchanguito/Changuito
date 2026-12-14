// Busca en el catálogo de Changuito el producto que corresponde a un nombre de PedidosYa.
// Se usa en el service worker (importScripts) y en las pruebas con Node.
(function (root) {
  const STOP = new Set('de del la el los las con sin en x y por para un una al sabor tipo pack paq bot bsa cja doy pet lat fwp pou und uni un unid u ml cc l lt ltr lts g gr grs grm kg kgm cm mts mt'.split(' '));

  const GENER = /^(|s ?d|sin marca|generico|no aplica marca|\.)$/;
  const PROPIA = /^(carrefour|dia|coto|check|cuidado|precio|nuestra|vea|jumbo|changomas|cooperativa|great value)\b/;
  const CLAVE = [/\bzero\b/, /\blight\b|\bligth\b/, /\bdiet\b/, /descrem/, /sin azucar|s\/azucar/, /sin tacc|s\/tacc/, /deslact|sin lactosa/];
  const OPUESTOS = [['polvo', /\bliq|liquido/], ['liquido', /\bpolvo/], ['descremada', /\bentera\b|\bent\b/], ['entera', /descrem/], ['light', /\bclasic/], ['zero', /\bregular|original/], ['sin', /\bcon\b/]];

  function norm(t) {
    return (t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
      .replace(/(\d),(\d)/g, '$1.$2').replace(/[^a-z0-9.%]+/g, ' ').trim();
  }

  // Tamaño en gramos o mililitros: "1.5 l" -> 1500, "500 grm" -> 500, "x 6 uni" -> u6
  function tam(t) {
    const m = t.match(/(\d+(?:\.\d+)?)\s*(kg|kgm|kilo|g|gr|grs|grm|gramos|l|lt|ltr|lts|litro|litros|ml|cc|cm3|m|mt|mts|metros)\b/);
    if (!m) return null;
    let v = parseFloat(m[1]); const u = m[2];
    if (/^(kg|kgm|kilo|l|lt|ltr|lts|litro|litros)$/.test(u)) v *= 1000;
    return { v: Math.round(v), u: /^(l|lt|ltr|lts|litro|litros|ml|cc|cm3)$/.test(u) ? 'ml' : /^(m|mt|mts|metros)$/.test(u) ? 'm' : 'g' };
  }

  function tokens(t) {
    return t.split(' ').filter(w => w.length > 1 && !STOP.has(w) && !/^\d+(\.\d+)?$/.test(w));
  }

  function crearIndice(productos) {
    const idx = new Map(), info = [], txt = [];
    productos.forEach((p, i) => {
      const t = norm(p[1] + ' ' + (p[2] || ''));
      txt.push(norm(p[1]));
      const tk = [...new Set(tokens(t))];
      const mt = norm(p[2] || '');
      const marca = GENER.test(mt) ? [] : PROPIA.test(mt) ? [mt.split(' ')[0]] : tokens(mt).filter(w => w.length > 2);
      info.push({ tk: new Set(tk), tam: tam(t), marca });
      for (const w of tk) { let l = idx.get(w); if (!l) idx.set(w, l = []); l.push(i); }
    });
    return { idx, info, txt, productos };
  }

  // Devuelve {i, score} del mejor candidato o null si no hay uno confiable.
  function buscar(I, nombre) {
    const t = norm(nombre), tk = [...new Set(tokens(t))], tm = tam(t);
    if (tk.length < 2) return null;
    // candidatos: productos que comparten las 2 palabras menos frecuentes
    const raras = tk.filter(w => I.idx.has(w)).sort((a, b) => I.idx.get(a).length - I.idx.get(b).length);
    if (!raras.length) return null;
    const cand = new Map();
    for (const w of raras.slice(0, 3)) for (const i of I.idx.get(w).slice(0, 4000)) cand.set(i, (cand.get(i) || 0) + 1);
    let best = null;
    for (const [i] of cand) {
      const inf = I.info[i];
      if (tm && inf.tam && (inf.tam.u !== tm.u || Math.abs(inf.tam.v - tm.v) > Math.max(2, tm.v * 0.03))) continue; // otro tamaño
      if (inf.marca.length && !inf.marca.some(w => tk.includes(w))) continue; // otra marca
      if (tm && !inf.tam) continue;
      if (CLAVE.some(re => re.test(t) !== re.test(I.txt[i]))) continue;
      if (OPUESTOS.some(([a, re]) => t.includes(a) && re.test(I.txt[i]))) continue;
      let com = 0; for (const w of tk) if (inf.tk.has(w)) com++;
      const rec = com / tk.length, pre = com / inf.tk.size;
      const score = (2 * rec * pre) / (rec + pre || 1) + (tm && inf.tam ? 0.15 : 0);
      if (!best || score > best.score) best = { i, score, com };
    }
    if (!best || best.com < 2 || best.score < 0.6) return null;
    return best;
  }

  function precioARS(txt) {
    const m = (txt || '').replace(/\s/g, '').match(/\$(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?/);
    if (!m) return null;
    return parseFloat(m[1].replace(/\./g, '') + (m[2] ? '.' + m[2] : ''));
  }

  const api = { norm, tam, tokens, crearIndice, buscar, precioARS };
  if (typeof module !== 'undefined') module.exports = api; else root.CHG = api;
})(typeof self !== 'undefined' ? self : this);
