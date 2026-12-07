#!/usr/bin/env python3
"""Generador de la plantilla de sitios.

Lee _fuente/sitio.json y genera el sitio estático completo en la raíz del
repositorio: páginas, SEO técnico (metadatos, JSON-LD, sitemap, robots, llms.txt),
formulario de contacto (PHP), banner de cookies y archivos de servidor.

Uso:  python3 _fuente/construir.py
Solo usa la biblioteca estándar de Python.
"""
import json
import os
import shutil
import sys
from html import escape
from urllib.parse import quote

FUENTE = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(FUENTE)
MANIFIESTO = os.path.join(FUENTE, ".generados.json")

TIPOS = {"producto": ("productos", "Productos"), "servicio": ("servicios", "Servicios")}


# ---------------------------------------------------------------- utilidades
def e(texto):
    return escape(str(texto or ""), quote=True)


def cargar():
    with open(os.path.join(FUENTE, "sitio.json"), encoding="utf-8") as f:
        return json.load(f)


def url_abs(s, ruta):
    return s["configuracion"]["dominio"].rstrip("/") + ruta


def ruta_item(item):
    return f"/{TIPOS[item['tipo']][0]}/{item['slug']}/"


def precio_txt(item):
    if not item.get("precio"):
        return "Precio por cotización"
    monto = f"${item['precio']:,.0f} {item.get('moneda', 'MXN')}"
    return f"Desde {monto}" if item.get("precio_desde") else monto


def wa_link(s, mensaje):
    num = s["negocio"].get("whatsapp", "")
    return f"https://wa.me/{num}?text={quote(mensaje)}" if num else "/contacto/"


def img(ruta, alt, clase="", ancho=1200, alto=800, prioridad=False):
    """Imagen del sitio. Si falta, muestra un marcador visible de 'Imagen pendiente'."""
    carga = 'fetchpriority="high"' if prioridad else 'loading="lazy"'
    if ruta:
        return (f'<img class="{clase}" src="/assets/img/{e(ruta)}" alt="{e(alt)}" '
                f'width="{ancho}" height="{alto}" {carga} decoding="async">')
    return (f'<div class="img-pendiente {clase}" role="img" aria-label="Imagen pendiente: {e(alt)}">'
            f'<span>Imagen pendiente</span><small>{e(alt)}</small></div>')


def jsonld(*objetos):
    return "".join(
        f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>'
        for o in objetos if o)


def escribir(rel, contenido, generados):
    ruta = os.path.join(RAIZ, rel)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)
    generados.append(rel)


# ---------------------------------------------------------------- datos estructurados
def schema_negocio(s):
    n = s["negocio"]
    d = n.get("direccion") or {}
    obj = {
        "@context": "https://schema.org",
        "@type": n.get("tipo_schema", "LocalBusiness"),
        "@id": url_abs(s, "/#negocio"),
        "name": n["nombre"],
        "description": n.get("descripcion"),
        "url": url_abs(s, "/"),
        "telephone": n.get("telefono"),
        "email": n.get("correo"),
        "areaServed": n.get("zona_servicio"),
    }
    if n.get("logo"):
        obj["logo"] = url_abs(s, "/assets/img/" + n["logo"])
        obj["image"] = obj["logo"]
    if d.get("calle"):
        obj["address"] = {"@type": "PostalAddress", "streetAddress": d.get("calle"),
                          "addressLocality": d.get("ciudad"), "addressRegion": d.get("estado"),
                          "postalCode": d.get("cp"), "addressCountry": d.get("pais", "MX")}
    horas = [h["schema"] for h in n.get("horario", []) if h.get("schema")]
    if horas:
        obj["openingHours"] = horas
    redes = [u for u in (n.get("redes") or {}).values() if u]
    if redes:
        obj["sameAs"] = redes
    return {k: v for k, v in obj.items() if v}


def schema_faq(faq):
    if not faq:
        return None
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q["pregunta"],
                            "acceptedAnswer": {"@type": "Answer", "text": q["respuesta"]}} for q in faq]}


def schema_item(s, item):
    url = url_abs(s, ruta_item(item))
    oferta = None
    if item.get("precio"):
        if item.get("precio_desde"):
            oferta = {"@type": "AggregateOffer", "lowPrice": item["precio"],
                      "priceCurrency": item.get("moneda", "MXN"), "url": url}
        else:
            oferta = {"@type": "Offer", "price": item["precio"], "priceCurrency": item.get("moneda", "MXN"),
                      "availability": "https://schema.org/InStock", "url": url}
    if item["tipo"] == "producto":
        obj = {"@context": "https://schema.org", "@type": "Product", "name": item["nombre"],
               "description": item.get("descripcion"), "url": url,
               "brand": {"@type": "Brand", "name": s["negocio"]["nombre"]}}
    else:
        obj = {"@context": "https://schema.org", "@type": "Service", "name": item["nombre"],
               "description": item.get("descripcion"), "url": url,
               "provider": {"@id": url_abs(s, "/#negocio")},
               "areaServed": s["negocio"].get("zona_servicio")}
    if item.get("imagen"):
        obj["image"] = url_abs(s, "/assets/img/" + item["imagen"])
    if oferta:
        obj["offers"] = oferta
    return obj


def schema_migas(s, migas):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": url_abs(s, r)}
                                for i, (n, r) in enumerate(migas)]}


# ---------------------------------------------------------------- plantilla de página
def pagina(s, ruta, titulo, descripcion, cuerpo, esquemas=(), migas=None):
    c, n = s["configuracion"], s["negocio"]
    canon = url_abs(s, ruta)
    robots = "index, follow" if c.get("indexable") else "noindex, nofollow"
    og_img = ""
    if s["inicio"]["gancho"].get("imagen"):
        og_img = f'<meta property="og:image" content="{e(url_abs(s, "/assets/img/" + s["inicio"]["gancho"]["imagen"]))}">'
    aviso_ejemplo = ('<div class="aviso-ejemplo">Sitio de ejemplo de la plantilla: el negocio y los datos son ficticios.</div>'
                     if c.get("es_ejemplo") else "")
    migas_html = ""
    if migas:
        partes = [f'<a href="{e(r)}">{e(t)}</a>' for t, r in migas[:-1]] + [f'<span aria-current="page">{e(migas[-1][0])}</span>']
        migas_html = f'<nav class="migas contenedor" aria-label="Ruta de navegación">{" / ".join(partes)}</nav>'
    logo = (f'<img src="/assets/img/{e(n["logo"])}" alt="{e(n["nombre"])}" height="40">' if n.get("logo")
            else f'<span class="logo-texto">{e(n["nombre"])}</span>')
    wa = wa_link(s, f"Hola, vi su sitio web y quiero información sobre {n['nombre']}.")
    redes = "".join(f'<li><a href="{e(u)}" rel="noopener" target="_blank">{e(k.capitalize())}</a></li>'
                    for k, u in (n.get("redes") or {}).items() if u)
    horario = "".join(f"<li>{e(h['dias'])}: {e(h['horas'])}</li>" for h in n.get("horario", []))
    ga = e(c.get("ga4_id", ""))
    enlaces_menu = ('<a href="/">Inicio</a><a href="/#catalogo">Catálogo</a>'
                    '<a href="/#preguntas">Preguntas frecuentes</a><a href="/contacto/">Contacto</a>'
                    f'<a class="boton boton-chico" data-evento="clic_whatsapp" href="{e(wa)}" '
                    'rel="noopener" target="_blank">WhatsApp</a>')
    return f"""<!DOCTYPE html>
<html lang="{e(c.get('idioma', 'es-MX'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{e(canon)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="{e(c.get('idioma', 'es-MX').replace('-', '_'))}">
<meta property="og:site_name" content="{e(n['nombre'])}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:url" content="{e(canon)}">
{og_img}
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="{e(s['marca']['color_primario'])}">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/css/estilos.css">
{jsonld(*esquemas)}
</head>
<body data-ga="{ga}">
<a class="saltar" href="#contenido">Saltar al contenido</a>
{aviso_ejemplo}
<header class="cabecera">
  <div class="contenedor cabecera-fila">
    <a class="logo" href="/" aria-label="{e(n['nombre'])}, inicio">{logo}</a>
    <nav class="nav-escritorio" aria-label="Principal">{enlaces_menu}</nav>
    <details class="menu">
      <summary aria-label="Abrir menú">Menú</summary>
      <nav aria-label="Principal (móvil)">{enlaces_menu}</nav>
    </details>
  </div>
</header>
{migas_html}
<main id="contenido">
{cuerpo}
</main>
<footer class="pie">
  <div class="contenedor pie-rejilla">
    <div>
      <p class="logo-texto">{e(n['nombre'])}</p>
      <p>{e(n.get('lema'))}</p>
      <p>{e(n.get('zona_servicio'))}</p>
    </div>
    <div>
      <p><strong>Contacto</strong></p>
      <ul>
        <li><a data-evento="clic_whatsapp" href="{e(wa)}" rel="noopener" target="_blank">WhatsApp</a></li>
        <li><a href="mailto:{e(n.get('correo'))}">{e(n.get('correo'))}</a></li>
        {horario}
      </ul>
    </div>
    <div>
      <p><strong>Legal</strong></p>
      <ul>
        <li><a href="/aviso-de-privacidad/">Aviso de privacidad</a></li>
        <li><a href="/terminos/">Términos y condiciones</a></li>
        {redes}
      </ul>
    </div>
  </div>
  <p class="contenedor pie-final">© <span data-anio></span> {e(n['nombre'])}</p>
</footer>
<a class="wa-flotante" data-evento="clic_whatsapp" href="{e(wa)}" rel="noopener" target="_blank" aria-label="Escríbenos por WhatsApp">WhatsApp</a>
<script src="/assets/js/sitio.js" defer></script>
</body>
</html>
"""


# ---------------------------------------------------------------- páginas
def tarjeta(item):
    return f"""<article class="tarjeta">
  <a href="{e(ruta_item(item))}" class="tarjeta-img">{img(item.get('imagen'), item.get('imagen_alt') or item['nombre'], ancho=800, alto=600)}</a>
  <div class="tarjeta-cuerpo">
    <p class="etiqueta">{e(item['tipo'].capitalize())}</p>
    <h3><a href="{e(ruta_item(item))}">{e(item['nombre'])}</a></h3>
    <p>{e(item.get('resumen'))}</p>
    <p class="precio">{e(precio_txt(item))}</p>
  </div>
</article>"""


def inicio(s):
    i, n = s["inicio"], s["negocio"]
    wa = wa_link(s, f"Hola, quiero una cotización de {n['nombre']}.")
    g, p, t, a, q, o, cierre = (i["gancho"], i["problema"], i["tormenta"], i["arcoiris"],
                                i["quien"], i["oferta"], i["cierre"])
    dolores = "".join(f"<li>{e(d)}</li>" for d in t.get("dolores", []))
    beneficios = "".join(f'<div class="beneficio"><h3>{e(b["titulo"])}</h3><p>{e(b["texto"])}</p></div>'
                         for b in a.get("beneficios", []))
    cifras = "".join(f'<div class="cifra"><strong>{e(c["valor"])}</strong><span>{e(c["etiqueta"])}</span></div>'
                     for c in q.get("cifras", []))
    credenciales = "".join(f"<li>{e(c)}</li>" for c in q.get("credenciales", []))
    catalogo = "".join(tarjeta(it) for it in s["catalogo"])
    if i.get("testimonios"):
        testimonios = "".join(
            f'<figure class="testimonio"><blockquote>{e(x["texto"])}</blockquote>'
            f'<figcaption>{e(x["nombre"])}</figcaption></figure>' for x in i["testimonios"])
        bloque_testimonios = f'<section class="seccion"><div class="contenedor"><h2>Lo que dicen nuestros clientes</h2><div class="rejilla">{testimonios}</div></div></section>'
    else:
        bloque_testimonios = ('<section class="seccion"><div class="contenedor"><div class="pendiente-caja">'
                              '<strong>Testimonios pendientes.</strong> Esta sección aparece en cuanto agregues '
                              'testimonios reales de clientes, con su permiso.</div></div></section>')
    faq = "".join(f'<details class="pregunta"><summary>{e(f["pregunta"])}</summary><p>{e(f["respuesta"])}</p></details>'
                  for f in i.get("faq", []))
    cuerpo = f"""
<section class="gancho">
  <div class="contenedor gancho-rejilla">
    <div>
      <p class="etiqueta">{e(n.get('lema'))}</p>
      <h1>{e(g['titulo'])}</h1>
      <p class="gancho-sub">{e(g.get('subtitulo'))}</p>
      <div class="botones">
        <a class="boton" data-evento="clic_whatsapp" href="{e(wa)}" rel="noopener" target="_blank">{e(g.get('cta'))}</a>
        <a class="boton boton-secundario" href="#catalogo">Ver catálogo</a>
      </div>
    </div>
    {img(g.get('imagen'), g.get('imagen_alt'), 'gancho-img', prioridad=True)}
  </div>
</section>

<section class="seccion problema">
  <div class="contenedor angosto">
    <h2>{e(p['titulo'])}</h2>
    <p>{e(p.get('texto'))}</p>
    <p class="frase">{e(p.get('frase_emocion'))}</p>
  </div>
</section>

<section class="seccion tormenta">
  <div class="contenedor angosto">
    <h2>{e(t['titulo'])}</h2>
    <ul class="dolores">{dolores}</ul>
  </div>
</section>

<section class="seccion arcoiris">
  <div class="contenedor">
    <h2>{e(a['titulo'])}</h2>
    <div class="arcoiris-rejilla">
      {img(a.get('imagen'), a.get('imagen_alt'), 'arcoiris-img', ancho=900, alto=900)}
      <div class="beneficios">{beneficios}</div>
    </div>
  </div>
</section>

<section class="seccion quien">
  <div class="contenedor quien-rejilla">
    <div>
      <h2>{e(q['titulo'])}</h2>
      <p>{e(q.get('texto'))}</p>
      {f'<ul class="credenciales">{credenciales}</ul>' if credenciales else ''}
      {f'<div class="cifras">{cifras}</div>' if cifras else ''}
      <a class="boton" data-evento="clic_whatsapp" href="{e(wa)}" rel="noopener" target="_blank">Hablemos</a>
    </div>
    {img(q.get('imagen'), q.get('imagen_alt'), 'quien-img', ancho=800, alto=800)}
  </div>
</section>

<section class="seccion" id="catalogo">
  <div class="contenedor">
    <h2>Catálogo</h2>
    <div class="rejilla">{catalogo}</div>
  </div>
</section>

<section class="seccion oferta">
  <div class="contenedor angosto">
    <h2>{e(o['titulo'])}</h2>
    <p>{e(o.get('texto'))}</p>
    {f'<p class="garantia">{e(o["garantia"])}</p>' if o.get('garantia') else ''}
  </div>
</section>

{bloque_testimonios}

<section class="seccion" id="preguntas">
  <div class="contenedor angosto">
    <h2>Preguntas frecuentes</h2>
    {faq}
  </div>
</section>

<section class="seccion cierre">
  <div class="contenedor angosto centrado">
    <h2>{e(cierre['titulo'])}</h2>
    <p>{e(cierre.get('texto'))}</p>
    <div class="botones centrado">
      <a class="boton boton-claro" data-evento="clic_whatsapp" href="{e(wa)}" rel="noopener" target="_blank">{e(cierre.get('cta'))}</a>
      <a class="boton boton-borde-claro" href="/contacto/">Usar el formulario</a>
    </div>
  </div>
</section>
"""
    sitio_web = {"@context": "https://schema.org", "@type": "WebSite", "name": n["nombre"], "url": url_abs(s, "/")}
    return pagina(s, "/", s["seo"]["titulo_inicio"], s["seo"]["descripcion_inicio"], cuerpo,
                  esquemas=(schema_negocio(s), sitio_web, schema_faq(i.get("faq"))))


def pagina_item(s, item):
    n = s["negocio"]
    wa = wa_link(s, f"Hola, me interesa: {item['nombre']}. ¿Me pueden dar más información?")
    incluye = "".join(f"<li>{e(x)}</li>" for x in item.get("incluye", []))
    variantes = "".join(f"<li>{e(x)}</li>" for x in item.get("variantes", []))
    otros = "".join(tarjeta(x) for x in s["catalogo"] if x["slug"] != item["slug"])
    migas = [("Inicio", "/"), (TIPOS[item["tipo"]][1], "/#catalogo"), (item["nombre"], ruta_item(item))]
    cuerpo = f"""
<section class="seccion">
  <div class="contenedor item-rejilla">
    {img(item.get('imagen'), item.get('imagen_alt') or item['nombre'], 'item-img', prioridad=True)}
    <div>
      <h1>{e(item['nombre'])}</h1>
      <p class="precio grande">{e(precio_txt(item))}</p>
      <p>{e(item.get('descripcion'))}</p>
      <p><strong>Ideal para:</strong> {e(item.get('para_quien'))}</p>
      {f'<h2 class="h3">Incluye</h2><ul class="lista">{incluye}</ul>' if incluye else ''}
      {f'<h2 class="h3">Opciones</h2><ul class="lista chips">{variantes}</ul>' if variantes else ''}
      <p class="nota">{e(item.get('entrega'))}</p>
      <div class="botones">
        <a class="boton" data-evento="clic_whatsapp" href="{e(wa)}" rel="noopener" target="_blank">Cotizar por WhatsApp</a>
        <a class="boton boton-secundario" href="/contacto/?interes={quote(item['nombre'])}">Pedir cotización por correo</a>
      </div>
    </div>
  </div>
</section>
{f'<section class="seccion"><div class="contenedor"><h2>También te puede interesar</h2><div class="rejilla">{otros}</div></div></section>' if otros else ''}
"""
    titulo = f"{item['nombre']} | {n['nombre']}"
    desc = f"{item.get('resumen', '')} {precio_txt(item)}. {n.get('zona_servicio', '')}."
    return pagina(s, ruta_item(item), titulo, desc, cuerpo,
                  esquemas=(schema_item(s, item), schema_migas(s, migas)), migas=migas)


def contacto(s):
    n, c = s["negocio"], s["configuracion"]
    wa = wa_link(s, f"Hola, quiero información de {n['nombre']}.")
    opciones = "".join(f'<option>{e(x["nombre"])}</option>' for x in s["catalogo"])
    d = n.get("direccion") or {}
    direccion = ", ".join(x for x in [d.get("calle"), d.get("ciudad"), d.get("estado"), d.get("cp")] if x)
    # Método de envío: Web3Forms si hay clave (recomendado), si no, PHP del servidor
    clave_w3f = c.get("web3forms_clave", "")
    if clave_w3f:
        accion = "https://api.web3forms.com/submit"
        ocultos = (f'<input type="hidden" name="access_key" value="{e(clave_w3f)}">'
                   f'<input type="hidden" name="subject" value="Nueva solicitud desde el sitio de {e(n["nombre"])}">'
                   f'<input type="hidden" name="from_name" value="{e(n["nombre"])}">'
                   f'<input type="hidden" name="redirect" value="{e(url_abs(s, "/gracias/"))}">'
                   '<input type="checkbox" name="botcheck" class="oculto" tabindex="-1" autocomplete="off">')
    else:
        accion, ocultos = "/enviar.php", ""
    formulario = f"""
<form class="formulario" action="{accion}" method="post">{ocultos}
  <label>Nombre<input name="nombre" required autocomplete="name"></label>
  <label>Correo electrónico<input type="email" name="correo" required autocomplete="email"></label>
  <label>Teléfono o WhatsApp<input type="tel" name="telefono" autocomplete="tel"></label>
  <label>Me interesa
    <select name="interes"><option value="">Selecciona una opción</option>{opciones}<option>Otro</option></select>
  </label>
  <label>Mensaje<textarea name="mensaje" rows="5" required></textarea></label>
  <label class="oculto" aria-hidden="true">No llenar<input name="sitio_web" tabindex="-1" autocomplete="off"></label>
  <label class="casilla"><input type="checkbox" name="acepto" value="si" required>
    He leído el <a href="/aviso-de-privacidad/" target="_blank">aviso de privacidad</a> y acepto el uso de mis datos para responder mi solicitud.</label>
  <button class="boton" type="submit">Enviar solicitud</button>
</form>""" if (clave_w3f or c.get("correo_formulario")) else (
        '<div class="pendiente-caja"><strong>Formulario pendiente de activar.</strong> Falta configurar el correo '
        'que recibirá los mensajes. Mientras tanto, escríbenos por WhatsApp.</div>')
    cuerpo = f"""
<section class="seccion">
  <div class="contenedor contacto-rejilla">
    <div>
      <h1>Contacto</h1>
      <p>Cuéntanos qué necesitas y te enviamos tu cotización.</p>
      <p class="aviso-error" data-error hidden>No pudimos enviar tu mensaje. Revisa los datos o escríbenos por WhatsApp.</p>
      {formulario}
    </div>
    <aside class="contacto-datos">
      <h2 class="h3">La forma más rápida</h2>
      <a class="boton" data-evento="clic_whatsapp" href="{e(wa)}" rel="noopener" target="_blank">Escríbenos por WhatsApp</a>
      <ul class="lista">
        <li><a href="tel:{e(n.get('telefono', '').replace(' ', ''))}">{e(n.get('telefono'))}</a></li>
        <li><a href="mailto:{e(n.get('correo'))}">{e(n.get('correo'))}</a></li>
        {f'<li>{e(direccion)}</li>' if direccion else ''}
        <li>{e(n.get('zona_servicio'))}</li>
        {''.join(f"<li>{e(h['dias'])}: {e(h['horas'])}</li>" for h in n.get('horario', []))}
      </ul>
    </aside>
  </div>
</section>"""
    migas = [("Inicio", "/"), ("Contacto", "/contacto/")]
    return pagina(s, "/contacto/", f"Contacto | {n['nombre']}",
                  f"Contacta a {n['nombre']} por WhatsApp, teléfono o correo y pide tu cotización.",
                  cuerpo, esquemas=(schema_migas(s, migas),), migas=migas)


def aviso_privacidad(s):
    l, n = s["legal"], s["negocio"]
    datos = "".join(f"<li>{e(x)}</li>" for x in l.get("datos_recabados", []))
    fp = "".join(f"<li>{e(x)}</li>" for x in l.get("finalidades_principales", []))
    fs = "".join(f"<li>{e(x)}</li>" for x in l.get("finalidades_secundarias", []))
    cuerpo = f"""
<section class="seccion">
  <div class="contenedor angosto legal">
    <h1>Aviso de privacidad integral</h1>
    <p class="pendiente-caja"><strong>Modelo base.</strong> Revisa y adapta este texto a tu caso antes de publicarlo; no constituye asesoría legal.</p>
    <h2>Responsable</h2>
    <p>{e(l.get('responsable'))}, con domicilio en {e(l.get('domicilio'))}, es responsable del tratamiento de tus datos personales, conforme a la Ley Federal de Protección de Datos Personales en Posesión de los Particulares.</p>
    <h2>Datos que recabamos</h2>
    <ul>{datos}</ul>
    <p>No recabamos datos personales sensibles.</p>
    <h2>Finalidades</h2>
    <p>Finalidades necesarias para atenderte:</p>
    <ul>{fp}</ul>
    {f'<p>Finalidades adicionales, que requieren tu consentimiento:</p><ul>{fs}</ul><p>Puedes negarte a ellas escribiendo a {e(l.get("correo_privacidad"))}.</p>' if fs else ''}
    <h2>Transferencias</h2>
    <p>No compartimos tus datos con terceros, salvo las excepciones previstas por la ley o cuando sea necesario para cumplir tu solicitud (por ejemplo, la paquetería que entrega tu pedido).</p>
    <h2>Derechos ARCO</h2>
    <p>Puedes solicitar el acceso, rectificación, cancelación u oposición al tratamiento de tus datos, o revocar tu consentimiento, escribiendo a {e(l.get('correo_privacidad'))}. Responderemos en los plazos que marca la ley.</p>
    <h2>Cookies</h2>
    <p>Este sitio puede usar cookies de analítica solo si las aceptas en el aviso de cookies. Puedes rechazarlas sin afectar tu navegación.</p>
    <h2>Cambios a este aviso</h2>
    <p>Cualquier cambio se publicará en esta página.</p>
    <p class="nota">Última actualización: {e(l.get('fecha_actualizacion'))}</p>
  </div>
</section>"""
    migas = [("Inicio", "/"), ("Aviso de privacidad", "/aviso-de-privacidad/")]
    return pagina(s, "/aviso-de-privacidad/", f"Aviso de privacidad | {n['nombre']}",
                  f"Aviso de privacidad integral de {n['nombre']}.", cuerpo,
                  esquemas=(schema_migas(s, migas),), migas=migas)


def terminos(s):
    n, o = s["negocio"], s["inicio"]["oferta"]
    cuerpo = f"""
<section class="seccion">
  <div class="contenedor angosto legal">
    <h1>Términos y condiciones</h1>
    <p class="pendiente-caja"><strong>Modelo base.</strong> Revisa y adapta este texto a tu caso antes de publicarlo; no constituye asesoría legal.</p>
    <h2>Información del sitio</h2>
    <p>La información, precios y fotografías de este sitio son de referencia. El precio final se confirma en tu cotización.</p>
    <h2>Cotizaciones y pedidos</h2>
    <p>Los pedidos se confirman por escrito (WhatsApp o correo) una vez acordados precio, forma de pago y tiempo de entrega.</p>
    <h2>Garantía</h2>
    <p>{e(o.get('garantia') or 'Consulta las condiciones de garantía en tu cotización.')}</p>
    <h2>Contacto</h2>
    <p>Para cualquier duda escribe a {e(n.get('correo'))}.</p>
  </div>
</section>"""
    migas = [("Inicio", "/"), ("Términos y condiciones", "/terminos/")]
    return pagina(s, "/terminos/", f"Términos y condiciones | {n['nombre']}",
                  f"Términos y condiciones de {n['nombre']}.", cuerpo,
                  esquemas=(schema_migas(s, migas),), migas=migas)


def gracias(s):
    cuerpo = """
<section class="seccion"><div class="contenedor angosto centrado">
  <h1>¡Gracias! Recibimos tu mensaje</h1>
  <p>Te responderemos pronto. Si es urgente, escríbenos por WhatsApp.</p>
  <a class="boton" href="/">Volver al inicio</a>
</div></section>"""
    html = pagina(s, "/gracias/", f"Gracias | {s['negocio']['nombre']}", "Mensaje recibido.", cuerpo)
    return html.replace('<meta name="robots" content="index, follow">', '<meta name="robots" content="noindex, nofollow">') \
               .replace("<body ", '<body data-conversion="envio_formulario" ', 1)


def pagina_404(s):
    cuerpo = """
<section class="seccion"><div class="contenedor angosto centrado">
  <h1>No encontramos esta página</h1>
  <p>Puede que el enlace haya cambiado.</p>
  <a class="boton" href="/">Ir al inicio</a>
</div></section>"""
    html = pagina(s, "/404.html", f"Página no encontrada | {s['negocio']['nombre']}", "Página no encontrada.", cuerpo)
    return html.replace('<meta name="robots" content="index, follow">', '<meta name="robots" content="noindex, nofollow">')


# ---------------------------------------------------------------- archivos técnicos
def css(s):
    m = s["marca"]
    with open(os.path.join(FUENTE, "estilos-base.css"), encoding="utf-8") as f:
        base = f.read()
    variables = (f":root{{--primario:{m['color_primario']};--secundario:{m['color_secundario']};"
                 f"--fondo:{m['color_fondo']};--texto:{m['color_texto']};"
                 f"--fuente-titulos:{m['fuente_titulos']};--fuente-texto:{m['fuente_texto']};}}\n")
    return variables + base


def robots(s):
    c = s["configuracion"]
    if not c.get("indexable"):
        return "# Sitio aún no publicado oficialmente: no indexar\nUser-agent: *\nDisallow: /\n"
    lineas = ["User-agent: *", "Allow: /", "Disallow: /gracias/", ""]
    if c.get("permitir_rastreadores_ia", True):
        lineas += ["# Rastreadores de IA permitidos (para aparecer en asistentes y buscadores con IA)"]
        for bot in ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
                    "PerplexityBot", "Google-Extended"]:
            lineas += [f"User-agent: {bot}", "Allow: /", ""]
    lineas += [f"Sitemap: {url_abs(s, '/sitemap.xml')}"]
    return "\n".join(lineas) + "\n"


def sitemap(s, rutas):
    urls = "".join(f"<url><loc>{e(url_abs(s, r))}</loc></url>" for r in rutas)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'


def llms(s):
    n = s["negocio"]
    lineas = [f"# {n['nombre']}", "", f"> {n.get('descripcion', '')}", "",
              f"Zona de servicio: {n.get('zona_servicio', '')}. Contacto: WhatsApp +{n.get('whatsapp', '')}, {n.get('correo', '')}.", "",
              "## Catálogo", ""]
    for it in s["catalogo"]:
        lineas.append(f"- [{it['nombre']}]({url_abs(s, ruta_item(it))}): {it.get('resumen', '')} {precio_txt(it)}.")
    lineas += ["", "## Información", "",
               f"- [Preguntas frecuentes]({url_abs(s, '/#preguntas')})",
               f"- [Contacto]({url_abs(s, '/contacto/')})",
               f"- [Aviso de privacidad]({url_abs(s, '/aviso-de-privacidad/')})", ""]
    return "\n".join(lineas)


def htaccess(s):
    return """# Generado por la plantilla. No editar a mano.
ErrorDocument 404 /404.html
Options -Indexes

# Bloquear archivos internos del repositorio y del generador
RedirectMatch 404 ^/(\\.git|_fuente|_agente|_mapa|README\\.md|\\.gitignore)(/|$)

<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresByType text/css "access plus 7 days"
  ExpiresByType application/javascript "access plus 7 days"
  ExpiresByType image/svg+xml "access plus 30 days"
  ExpiresByType image/webp "access plus 30 days"
  ExpiresByType image/jpeg "access plus 30 days"
  ExpiresByType image/png "access plus 30 days"
</IfModule>

<IfModule mod_headers.c>
  Header set X-Content-Type-Options "nosniff"
  Header set Referrer-Policy "strict-origin-when-cross-origin"
</IfModule>
"""


def php_enviar(s):
    c, n = s["configuracion"], s["negocio"]
    destino = c.get("correo_formulario", "")
    host = c["dominio"].split("//")[-1].strip("/")
    return f"""<?php
// Generado por la plantilla. Envía el formulario de contacto por correo.
$destino = {json.dumps(destino)};
$negocio = {json.dumps(n['nombre'], ensure_ascii=False)};
$remitente = 'no-responder@{host}';

function limpiar($v) {{ return trim(str_replace(["\\r", "\\n"], ' ', strip_tags($v ?? ''))); }}

if ($_SERVER['REQUEST_METHOD'] !== 'POST' || $destino === '') {{ header('Location: /contacto/'); exit; }}
if (!empty($_POST['sitio_web'])) {{ header('Location: /gracias/'); exit; }}  // trampa para robots

$nombre   = limpiar($_POST['nombre'] ?? '');
$correo   = filter_var(trim($_POST['correo'] ?? ''), FILTER_VALIDATE_EMAIL);
$telefono = limpiar($_POST['telefono'] ?? '');
$interes  = limpiar($_POST['interes'] ?? '');
$mensaje  = trim(strip_tags($_POST['mensaje'] ?? ''));
$acepto   = ($_POST['acepto'] ?? '') === 'si';

if ($nombre === '' || !$correo || $mensaje === '' || !$acepto || mb_strlen($mensaje) > 5000) {{
  header('Location: /contacto/?error=1'); exit;
}}

$asunto = "Nueva solicitud desde el sitio de $negocio";
$cuerpo = "Nombre: $nombre\\nCorreo: $correo\\nTeléfono: $telefono\\nInterés: $interes\\n\\nMensaje:\\n$mensaje\\n";
$cabeceras = "From: $negocio <$remitente>\\r\\nReply-To: $correo\\r\\nContent-Type: text/plain; charset=UTF-8";

if (mail($destino, '=?UTF-8?B?' . base64_encode($asunto) . '?=', $cuerpo, $cabeceras)) {{
  header('Location: /gracias/');
}} else {{
  header('Location: /contacto/?error=1');
}}
exit;
"""


def favicon(s):
    inicial = e(s["negocio"]["nombre"][:1].upper())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" '
            f'fill="{e(s["marca"]["color_primario"])}"/><text x="32" y="43" font-size="34" text-anchor="middle" '
            f'font-family="Georgia,serif" fill="#fff">{inicial}</text></svg>\n')


# ---------------------------------------------------------------- construcción
def construir():
    s = cargar()
    faltan = [it["slug"] for it in s["catalogo"] if it.get("tipo") not in TIPOS]
    if faltan:
        sys.exit(f"Tipo de catálogo no válido en: {', '.join(faltan)} (usa 'producto' o 'servicio')")

    # Borrar lo generado la vez anterior (páginas que ya no existen, por ejemplo)
    if os.path.exists(MANIFIESTO):
        for rel in json.load(open(MANIFIESTO, encoding="utf-8")):
            ruta = os.path.join(RAIZ, rel)
            if os.path.isfile(ruta):
                os.remove(ruta)
        for carpeta in ("productos", "servicios", "contacto", "gracias", "aviso-de-privacidad", "terminos"):
            p = os.path.join(RAIZ, carpeta)
            if os.path.isdir(p) and not any(f for _, _, fs in os.walk(p) for f in fs):
                shutil.rmtree(p)

    g = []
    rutas_sitemap = ["/"]
    escribir("index.html", inicio(s), g)
    for it in s["catalogo"]:
        escribir(ruta_item(it).strip("/") + "/index.html", pagina_item(s, it), g)
        rutas_sitemap.append(ruta_item(it))
    escribir("contacto/index.html", contacto(s), g)
    escribir("aviso-de-privacidad/index.html", aviso_privacidad(s), g)
    escribir("terminos/index.html", terminos(s), g)
    escribir("gracias/index.html", gracias(s), g)
    escribir("404.html", pagina_404(s), g)
    rutas_sitemap += ["/contacto/", "/aviso-de-privacidad/", "/terminos/"]

    escribir("assets/css/estilos.css", css(s), g)
    with open(os.path.join(FUENTE, "sitio-base.js"), encoding="utf-8") as f:
        escribir("assets/js/sitio.js", f.read(), g)
    escribir("assets/img/favicon.svg", favicon(s), g)
    escribir("robots.txt", robots(s), g)
    escribir("sitemap.xml", sitemap(s, rutas_sitemap), g)
    escribir("llms.txt", llms(s), g)
    escribir(".htaccess", htaccess(s), g)
    escribir("enviar.php", php_enviar(s), g)

    if s.get("agente"):
        sys.path.insert(0, FUENTE)
        import agente
        agente.generar(s, RAIZ, g)

    with open(MANIFIESTO, "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False, indent=1)
    print(f"Sitio generado: {len(g)} archivos")


if __name__ == "__main__":
    construir()
