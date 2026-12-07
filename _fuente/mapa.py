#!/usr/bin/env python3
"""Genera el «Mapa de tu sitio»: una página con todas las zonas del sitio, su código
(I1, P2, G1…), lo que dice hoy cada una y un armador de mensajes para pedir cambios a Claude.

Uso:  python3 _fuente/mapa.py      →  escribe _mapa/mapa-del-sitio.html
Lee los mismos datos que construir.py (_fuente/sitio.json). Vuelve a generarlo después de cada cambio.
"""
import html
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FUENTE = RAIZ / "_fuente" / "sitio.json"
SALIDA = RAIZ / "_mapa" / "mapa-del-sitio.html"
TIPOS = {"producto": "productos", "servicio": "servicios"}


def corto(t, n=140):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def falta_img(valor, alt, donde):
    return [] if valor else [f"Falta la imagen de {donde}" + (f" ({alt})" if alt else "") + "."]


def zonas(s):
    n, i, m = s["negocio"], s["inicio"], s.get("marca", {})
    Z = []

    def z(grupo, codigo, nombre, ruta, campo, muestra, pendientes=(), ejemplos=()):
        Z.append({"grupo": grupo, "codigo": codigo, "nombre": nombre, "ruta": ruta, "campo": campo,
                  "muestra": [corto(x) for x in muestra if x], "pendientes": list(pendientes),
                  "ejemplos": list(ejemplos)})

    g, p, t, a, q, o, c = (i["gancho"], i["problema"], i["tormenta"], i["arcoiris"], i["quien"],
                           i["oferta"], i["cierre"])
    # ---------------- Inicio
    z("inicio", "I1", "Portada", "/", "inicio.gancho",
      [g.get("titulo"), g.get("subtitulo"), f"Botón: {g.get('cta')}"],
      falta_img(g.get("imagen"), g.get("imagen_alt"), "portada"),
      ["Cambia el título por uno más corto", "Usa mi foto del local como imagen"])
    z("inicio", "I2", "El problema de tu cliente", "/", "inicio.problema",
      [p.get("titulo"), p.get("texto"), p.get("frase_emocion")], (),
      ["Haz el texto más breve", "Usa las palabras que me dicen mis clientes: …"])
    z("inicio", "I3", "Así se siente (dolores)", "/", "inicio.tormenta",
      [t.get("titulo")] + [f"• {d}" for d in t.get("dolores", [])], (),
      ["Quita el tercer dolor", "Agrega este dolor: …"])
    z("inicio", "I4", "Beneficios", "/", "inicio.arcoiris",
      [a.get("titulo")] + [f"• {b['titulo']}" for b in a.get("beneficios", [])],
      falta_img(a.get("imagen"), a.get("imagen_alt"), "beneficios"),
      ["Cambia el orden de los beneficios", "Agrega un beneficio sobre …"])
    z("inicio", "I5", "Quiénes somos", "/", "inicio.quien",
      [q.get("titulo"), q.get("texto")] + [f"{x['valor']} {x['etiqueta']}" for x in q.get("cifras", [])],
      falta_img(q.get("imagen"), q.get("imagen_alt"), "quiénes somos"),
      ["Agrega mi foto con el equipo", "Corrige el año en que abrimos"])
    z("inicio", "I6", "Catálogo (tarjetas)", "/#catalogo", "catalogo",
      [f"• {x['nombre']}" for x in s.get("catalogo", [])], (),
      ["Pon primero los servicios", "Agrega un producto nuevo: …"])
    z("inicio", "I7", "Cómo comprar", "/", "inicio.oferta",
      [o.get("titulo"), o.get("texto"), o.get("garantia")], (),
      ["Agrega que aceptamos tarjeta", "Aclara la política de devoluciones"])
    z("inicio", "I8", "Testimonios", "/", "inicio.testimonios",
      [f"“{corto(x.get('texto'), 90)}” — {x.get('nombre')}" for x in i.get("testimonios", [])]
      or ["Aún no hay testimonios: la sección muestra un aviso de pendiente."],
      [] if i.get("testimonios") else ["Faltan testimonios reales de clientes, con su permiso."],
      ["Agrega este testimonio: …, de …", "Quita el aviso de testimonios pendientes"])
    z("inicio", "I9", "Preguntas frecuentes", "/#preguntas", "inicio.faq",
      [f"• {x['pregunta']}" for x in i.get("faq", [])], (),
      ["Agrega la pregunta: ¿…?", "Cambia la respuesta sobre …"])
    z("inicio", "I10", "Cierre", "/", "inicio.cierre",
      [c.get("titulo"), c.get("texto"), f"Botón: {c.get('cta')}"], (),
      ["Cambia el texto del botón", "Haz la invitación más directa"])
    # ---------------- Productos y servicios
    for k, it in enumerate(s.get("catalogo", []), 1):
        precio = it.get("precio_texto") or (f"${it['precio']:,} {it.get('moneda', 'MXN')}" if it.get("precio") else "Por cotización")
        z("catalogo", f"P{k}", it["nombre"], f"/{TIPOS.get(it['tipo'], 'productos')}/{it['slug']}/",
          f"catalogo[{k - 1}]",
          [it.get("resumen"), f"Precio: {precio}", f"Ideal para: {it.get('para_quien')}",
           ("Opciones: " + ", ".join(it.get("variantes", []))) if it.get("variantes") else "",
           it.get("entrega")],
          falta_img(it.get("imagen"), it.get("imagen_alt"), it["nombre"]),
          ["Cambia el precio a …", "Agrega la opción …"])
    # ---------------- Contacto
    d = n.get("direccion") or {}
    hor = "; ".join(f"{h['dias']} {h['horas']}" for h in n.get("horario", []))
    conf = s.get("configuracion", {})
    z("contacto", "C1", "Contacto y formulario", "/contacto/", "negocio + configuracion.correo_formulario",
      [f"WhatsApp: {n.get('telefono') or n.get('whatsapp')}", f"Correo: {n.get('correo')}", f"Horario: {hor}",
       ", ".join(x for x in [d.get("calle"), d.get("ciudad"), d.get("estado")] if x)],
      ([] if d.get("cp") else ["Falta el código postal."]) +
      ([] if (conf.get("correo_formulario") or conf.get("web3forms_clave")) else ["Falta el correo que recibe el formulario."]),
      ["Cambia el horario del domingo", "Agrega la liga de Google Maps"])
    # ---------------- En todo el sitio
    z("todo", "G1", "Encabezado y menú", "/", "negocio.logo",
      [f"Logo: {n.get('logo') or 'texto con el nombre'}", "Menú: Catálogo, Preguntas, Contacto"], (),
      ["Agranda el logo", "Agrega «Servicios» al menú"])
    z("todo", "G2", "Pie de página", "/", "negocio",
      [n.get("lema"), n.get("zona_servicio")] +
      [f"{r.capitalize()}: {u}" for r, u in (n.get("redes") or {}).items() if u], (),
      ["Agrega mi Instagram: …", "Cambia la frase del pie"])
    z("todo", "G3", "Botón flotante de WhatsApp", "/", "negocio.whatsapp",
      [f"Abre el chat con {n.get('whatsapp')}"], (),
      ["Cambia el mensaje que se escribe solo", "Cambia el número"])
    z("todo", "G4", "Colores y letras", "/", "marca",
      [f"Color principal {m.get('color_primario')}", f"Color de acento {m.get('color_secundario')}",
       f"Letra de títulos: {corto(m.get('fuente_titulos'), 40)}"], (),
      ["Usa un azul más claro", "Cambia la letra de los títulos por una más moderna"])
    # ---------------- Lo que no se ve
    seo = s.get("seo", {})
    z("invisible", "B1", "Cómo apareces en Google", "/", "seo",
      [f"Título: {seo.get('titulo_inicio')}", f"Descripción: {seo.get('descripcion_inicio')}",
       "Visible para Google: " + ("sí" if conf.get("indexable") else "todavía no")], (),
      ["Mi sitio ya está listo, déjalo visible para Google", "Agrega «tlapalería» a las palabras clave"])
    z("invisible", "B2", "Datos para buscadores y asistentes de IA", "/llms.txt", "negocio + catalogo + inicio.faq",
      ["Ficha del negocio, productos y preguntas frecuentes en formato que leen Google y las IA (se genera solo)."], (),
      ["Revisa que mi horario esté bien en los datos para Google"])
    ag = s.get("agente", {})
    z("invisible", "A1", "Tu agente de WhatsApp", "", "agente",
      [f"Tono: {ag.get('tono')}", f"Objetivo: {ag.get('objetivo')}"], (),
      ["Que el agente hable de tú", "Dame el manual de mi agente actualizado"])
    z("legal", "L1", "Aviso de privacidad", "/aviso-de-privacidad/", "legal",
      [f"Responsable: {s.get('legal', {}).get('responsable')}", f"Actualizado: {s.get('legal', {}).get('fecha_actualizacion')}"],
      ["El domicilio legal tiene datos pendientes."] if "[pendiente" in json.dumps(s.get("legal", {}), ensure_ascii=False) else [],
      ["Cambia el correo de privacidad"])
    z("legal", "L2", "Términos y condiciones", "/terminos/", "legal + inicio.oferta",
      ["Condiciones de compra, entregas y garantía."], (), ["Agrega el tiempo de entrega"])
    return Z


GRUPOS = [("inicio", "Página de inicio"), ("catalogo", "Productos y servicios"), ("contacto", "Contacto"),
          ("todo", "En todo el sitio"), ("legal", "Páginas legales"), ("invisible", "Lo que no se ve")]


def generar(s):
    n, m = s["negocio"], s.get("marca", {})
    datos = {"negocio": n["nombre"], "dominio": s.get("configuracion", {}).get("dominio", "").rstrip("/"),
             "zonas": zonas(s), "grupos": GRUPOS}
    prim = m.get("color_primario") or "#1F3A5F"
    acento = m.get("color_secundario") or "#8A5D00"
    plantilla = (Path(__file__).resolve().parent / "mapa-base.html").read_text(encoding="utf-8")
    return (plantilla.replace("__TITULO__", html.escape(f"Mapa de tu sitio · {n['nombre']}"))
            .replace("__NEGOCIO__", html.escape(n["nombre"]))
            .replace("__PRIM__", prim).replace("__ACENTO__", acento)
            .replace("__DATOS__", json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")))


if __name__ == "__main__":
    s = json.loads(FUENTE.read_text(encoding="utf-8"))
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(generar(s), encoding="utf-8")
    print(f"Mapa escrito en {SALIDA.relative_to(RAIZ)} con {len(zonas(s))} zonas.")
