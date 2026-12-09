(function () {
  // Calcula % contando bloques SIN marca: total - verificados = pendientes
  // Las dudas IA (data-ia-duda) no bloquean el conteo, pero se reportan aparte.
  var SEL = '.page p, .page h1, .page h2, .page h3, .page h4, .page li, .page td, .page th';
  var SEL_DUDA = '.page [data-ia-duda]';
  function calc() {
    var all = document.querySelectorAll(SEL);
    var ok = document.querySelectorAll('.page [data-rev="ok"]');
    var dudas = document.querySelectorAll(SEL_DUDA);
    var total = all.length, ver = ok.length, pend = total - ver, nDudas = dudas.length;
    var pct = total ? (ver / total * 100) : 0;
    var txt = pct < 1 ? pct.toFixed(2) : (pct < 10 ? pct.toFixed(1) : String(Math.round(pct)));
    document.querySelectorAll('.revision-humana').forEach(function (el) {
      el.setAttribute('data-total', total);
      el.setAttribute('data-verificados', ver);
      el.setAttribute('data-pendientes', pend);
      el.setAttribute('data-revision', txt);
      el.setAttribute('data-dudas', nDudas);
      var b = el.querySelector('.revision-pct'); if (b) b.textContent = txt + '%';
      var d = el.querySelector('.revision-detalle'); if (d) d.textContent = ' — ' + ver + ' de ' + total + ' bloques verificados (' + pend + ' pendientes).';
      var g = el.querySelector('.revision-dudas');
      if (g) {
        g.textContent = nDudas ? ('⚠️ ' + nDudas + ' dudas IA') : 'sin dudas IA';
        g.style.display = '';
      }
      var s = el.querySelector('.revision-meta'); if (s) s.textContent = 'Cálculo automático por JS contando [data-rev="ok"]. Sin marca = pendiente. [data-ia-duda] = controversia IA por revisar.';
    });
    var cont = document.getElementById('rev-contador');
    if (cont) cont.textContent = ver + '/' + total + ' marcados' + (nDudas ? (' · ' + nDudas + ' dudas IA') : '');
    // Sin bloque por página: solo cuenta global. Las líneas con data-rev="ok" = verificadas, sin marca = pendientes.
  }
  function datosHerramienta() {
    var fe = (document.getElementById('rev-fecha') || {}).value || new Date().toISOString().slice(0, 10);
    return { fecha: fe };
  }
  function marcar(el, estado) {
    var d = datosHerramienta();
    var box = el.querySelector(':scope > .chk-rev input');
    if (estado) {
      el.setAttribute('data-rev', 'ok'); el.setAttribute('data-fecha', d.fecha);
      // Al verificar un humano resuelve la controversia: se retira la duda IA.
      el.removeAttribute('data-ia-duda');
      if (box) box.checked = true;
    }
    else { el.removeAttribute('data-rev'); el.removeAttribute('data-fecha'); if (box) box.checked = false; }
    calc();
  }
  window.editados = [];
  function editorDialogo() {
    var d = document.getElementById('editor-bloque');
    if (d) return d;
    d = document.createElement('div');
    d.id = 'editor-bloque';
    d.setAttribute('role', 'dialog');
    d.setAttribute('aria-label', 'Corregir bloque');
    d.innerHTML = '<strong>Corregir bloque (cotejado contra el PDF)</strong>'
      + '<textarea id="editor-texto"></textarea>'
      + '<div><button id="editor-ok" type="button">Guardar corrección y marcar</button>'
      + '<button id="editor-no" type="button">Cancelar</button></div>'
      + '<small>Solo corrige lo que dice el PDF, sin parafrasear. Al guardar se marca como revisado.</small>';
    document.body.appendChild(d);
    return d;
  }
  var editorObjetivo = null;
  function abrirEditor(el) {
    editorObjetivo = el;
    var clon = el.cloneNode(true);
    clon.querySelectorAll('.chk-rev').forEach(function (n) { n.remove(); });
    // Huella del texto ORIGINAL (pre-edición): aplicar() la usa para reubicar
    // el bloque en el archivo. Solo se fija una vez por sesión; guardar recarga.
    if (!el._viejo) el._viejo = (clon.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80);
    var d = editorDialogo();
    d.style.display = 'block';
    document.getElementById('editor-texto').value = clon.innerHTML;
    document.getElementById('editor-ok').onclick = function () {
      if (editorObjetivo) {
        var casilla = editorObjetivo.querySelector(':scope > .chk-rev');
        editorObjetivo.innerHTML = document.getElementById('editor-texto').value;
        if (casilla) editorObjetivo.insertBefore(casilla, editorObjetivo.firstChild);
        if (window.editados.indexOf(editorObjetivo) === -1) window.editados.push(editorObjetivo);
        marcar(editorObjetivo, true);
      }
      d.style.display = 'none';
    };
    document.getElementById('editor-no').onclick = function () { d.style.display = 'none'; };
  }
  function activarModo() {
    var on = document.body.classList.toggle('modo-revision');
    var btn = document.getElementById('rev-modo');
    if (btn) { btn.textContent = on ? 'Desactivar modo revisión' : 'Activar modo revisión'; btn.classList.toggle('activo', on); }
    if (!on) return;
    document.querySelectorAll(SEL).forEach(function (el) {
      if (el.querySelector(':scope > .chk-rev')) return;
      var lab = document.createElement('label');
      lab.className = 'chk-rev';
      lab.title = 'Marcar bloque como revisado';
      var box = document.createElement('input');
      box.type = 'checkbox';
      box.checked = el.hasAttribute('data-rev');
      box.addEventListener('click', function (ev) { ev.stopPropagation(); });
      box.addEventListener('change', function () { marcar(el, box.checked); });
      lab.appendChild(box);
      lab.appendChild(document.createTextNode(' revisar'));
      el.insertBefore(lab, el.firstChild);
      el.addEventListener('dblclick', function (ev) {
        if (!document.body.classList.contains('modo-revision')) return;
        if (ev.target && (ev.target.tagName === 'INPUT' || ev.target.tagName === 'TEXTAREA' || ev.target.tagName === 'BUTTON')) return;
        if (ev.target && ev.target.closest && ev.target.closest('.chk-rev')) return;
        ev.stopPropagation();
        clearTimeout(el._tMarca);
        abrirEditor(el);
      });
      el.addEventListener('click', function (ev) {
        if (!document.body.classList.contains('modo-revision')) return;
        if (ev.target && (ev.target.tagName === 'INPUT' || ev.target.tagName === 'TEXTAREA' || ev.target.tagName === 'BUTTON')) return;
        if (ev.target && ev.target.closest && ev.target.closest('.chk-rev')) return;
        ev.stopPropagation();
        if (ev.shiftKey) { leerEnVozAlta(el); return; }  // Shift+clic: escucha el bloque sin marcarlo
        if (ev.detail > 1) return;
        clearTimeout(el._tMarca);
        el._tMarca = setTimeout(function () {
          var b = el.querySelector(':scope > .chk-rev input');
          var nuevo = !el.hasAttribute('data-rev');
          if (b) b.checked = nuevo;
          marcar(el, nuevo);
        }, 250);
      });
    });
  }
  function htmlLimpio() {
    calc();
    var clon = document.documentElement.cloneNode(true);
    clon.querySelectorAll('.chk-rev').forEach(function (n) { n.remove(); });
    var ed = clon.querySelector('#editor-bloque'); if (ed) ed.remove();
    clon.querySelector('body').classList.remove('modo-revision');
    var btn = clon.querySelector('#rev-modo');
    if (btn) { btn.textContent = 'Activar modo revisión'; btn.classList.remove('activo'); }
    return '<!DOCTYPE html>\n' + clon.outerHTML;
  }
  function descargar() {
    var html = htmlLimpio();
    var blob = new Blob([html], { type: 'text/html;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = document.title.replace(/[^\w\-áéíóúñ]+/gi, '-').slice(0, 80) + '.html';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  var SEL_ITEMS = 'p,h1,h2,h3,h4,li,td,th';
  // --- Lectura en voz alta (la app de escritorio inyecta el puente; en navegador no hace nada) ---
  function textoLimpio(el) {
    var clon = el.cloneNode(true);
    clon.querySelectorAll('.chk-rev').forEach(function (n) { n.remove(); });
    return (clon.innerText || '').replace(/\s+/g, ' ').trim();
  }
  function leerEnVozAlta(el) {
    if (!window.puenteAudio || !window.puenteAudio.leer) return;
    window.puenteAudio.leer(textoLimpio(el), el.getAttribute('data-ia-duda') || '');
  }
  window.leerDudasLista = function () {
    var out = [];
    document.querySelectorAll('section.page').forEach(function (sec) {
      var pag = sec.getAttribute('data-page');
      sec.querySelectorAll(SEL_ITEMS).forEach(function (el, i) {
        if (el.hasAttribute('data-ia-duda')) {
          out.push({ pagina: pag, indice: i, texto: textoLimpio(el),
            motivo: el.getAttribute('data-ia-duda') || '' });
        }
      });
    });
    return out;
  };
  window.irADuda = function (n) {
    var els = document.querySelectorAll(SEL_DUDA);
    var el = els[n];
    if (!el) return false;
    el.scrollIntoView({ block: 'center' });
    el.style.outline = '3px solid #d97706';
    setTimeout(function () { el.style.outline = ''; }, 3000);
    return true;
  };
  window.recogerMarcas = function () {
    var marcas = [];
    document.querySelectorAll('section.page').forEach(function (sec) {
      var pag = sec.getAttribute('data-page');
      var items = sec.querySelectorAll(SEL_ITEMS);
      items.forEach(function (el, i) {
        var editado = window.editados.indexOf(el) !== -1;
        var inner = null;
        var clon = el.cloneNode(true);
        clon.querySelectorAll('.chk-rev').forEach(function (n) { n.remove(); });
        var viejo = el._viejo || (clon.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80);
        if (editado) inner = clon.innerHTML;
        marcas.push({ pagina: pag, indice: i,
          fecha: el.getAttribute('data-fecha') || datosHerramienta().fecha,
          marcado: el.hasAttribute('data-rev'),
          editado: editado, inner: inner, viejo: viejo,
          duda: el.getAttribute('data-ia-duda') });
      });
    });
    return marcas;
  };
  function guardar() {
    descargar();
  }
  function init() {
    calc();
    var bm = document.getElementById('rev-modo'); if (bm) bm.addEventListener('click', activarModo);
    var bd = document.getElementById('rev-descargar'); if (bd) bd.addEventListener('click', descargar);
    var bg = document.getElementById('rev-guardar'); if (bg) bg.addEventListener('click', guardar);
    var i = document.getElementById('rev-fecha'); if (i) i.addEventListener('change', calc);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
