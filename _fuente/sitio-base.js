// Script base de la plantilla: año del pie, mensajes del formulario,
// banner de cookies y analítica (Google Analytics 4 solo con consentimiento).
(function () {
  var anio = document.querySelector('[data-anio]');
  if (anio) anio.textContent = new Date().getFullYear();

  var params = new URLSearchParams(location.search);
  var error = document.querySelector('[data-error]');
  if (error && params.get('error')) error.hidden = false;
  var interes = params.get('interes');
  var select = document.querySelector('select[name="interes"]');
  if (interes && select) {
    for (var i = 0; i < select.options.length; i++) {
      if (select.options[i].text === interes) select.selectedIndex = i;
    }
  }

  // Cerrar el menú móvil al elegir una opción
  document.querySelectorAll('.menu nav a').forEach(function (a) {
    a.addEventListener('click', function () { var d = a.closest('details'); if (d) d.open = false; });
  });

  var gaId = document.body.getAttribute('data-ga');
  if (!gaId) return;

  function leer() { try { return localStorage.getItem('consentimiento_cookies'); } catch (e) { return null; } }
  function guardar(v) { try { localStorage.setItem('consentimiento_cookies', v); } catch (e) {} }

  function cargarGA() {
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(gaId);
    document.head.appendChild(s);
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { dataLayer.push(arguments); };
    gtag('js', new Date());
    gtag('config', gaId);
    var conversion = document.body.getAttribute('data-conversion');
    if (conversion) gtag('event', conversion);
  }

  document.addEventListener('click', function (ev) {
    var el = ev.target.closest('[data-evento]');
    if (el && window.gtag) gtag('event', el.getAttribute('data-evento'), { link_url: el.href });
  });

  var estado = leer();
  if (estado === 'si') { cargarGA(); return; }
  if (estado === 'no') return;

  var banner = document.createElement('div');
  banner.className = 'cookies';
  banner.setAttribute('role', 'dialog');
  banner.setAttribute('aria-label', 'Aviso de cookies');
  banner.innerHTML = '<p>Usamos cookies de analítica para entender cómo se usa el sitio y mejorarlo. ' +
    'Puedes aceptarlas o rechazarlas. <a href="/aviso-de-privacidad/">Más información</a>.</p>' +
    '<div class="botones"><button class="boton" data-c="si">Aceptar</button>' +
    '<button class="boton boton-secundario" data-c="no">Rechazar</button></div>';
  document.body.appendChild(banner);
  banner.addEventListener('click', function (ev) {
    var v = ev.target.getAttribute('data-c');
    if (!v) return;
    guardar(v);
    banner.remove();
    if (v === 'si') cargarGA();
  });
})();
