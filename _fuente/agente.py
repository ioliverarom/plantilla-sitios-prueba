"""Genera el manual del agente de IA (Meta Business Agent en WhatsApp Business)
a partir de los mismos datos del sitio (sitio.json).

Salida en _agente/ (bloqueada en el servidor por .htaccess):
  LEEME.md                       guía para cargar todo en WhatsApp Business
  1-instrucciones.txt            se pega en "Instrucciones" del agente
  2-informacion-del-negocio.txt  se pega en "Información del negocio"
  3-preguntas-frecuentes.txt     se agregan una por una como preguntas frecuentes
  4-catalogo.docx                se sube como documento de conocimiento
  4-catalogo.csv                 alternativa en tabla (si la opción de hojas está disponible)
"""
import csv
import io
import os
import zipfile
from xml.sax.saxutils import escape as xesc


def _precio(item):
    if not item.get("precio"):
        return "Precio por cotización"
    monto = f"${item['precio']:,.0f} {item.get('moneda', 'MXN')}"
    return f"Desde {monto}" if item.get("precio_desde") else monto


def _url(s, ruta):
    return s["configuracion"]["dominio"].rstrip("/") + ruta


def _ruta_item(item):
    return f"/{'productos' if item['tipo'] == 'producto' else 'servicios'}/{item['slug']}/"


def _vinetas(lista):
    return "\n".join(f"- {x}" for x in lista)


# ---------------------------------------------------------------- contenidos
def instrucciones(s):
    n, a = s["negocio"], s.get("agente", {})
    horario = "; ".join(f"{h['dias']} {h['horas']}" for h in n.get("horario", []))
    quien = f"{a['nombre']}, el asistente virtual" if a.get("nombre") else "el asistente virtual"
    return f"""Eres {quien} de {n['nombre']} ({n.get('lema', '')}).

OBJETIVO
{a.get('objetivo', 'Resolver dudas y guiar al cliente a pedir su cotización.')}

TONO
{a.get('tono', 'Amable, claro y breve.')}

CÓMO ATENDER
1. Saluda y pregunta en qué puedes ayudar.
2. Responde solo con la información que tienes del negocio (preguntas frecuentes, catálogo e información del negocio).
3. Cuando el cliente quiera comprar o cotizar, pide estos datos uno por uno:
{_vinetas(a.get('datos_para_cotizar', []))}
4. Con esos datos, resume la solicitud y avisa que una persona del equipo enviará la cotización final.
5. Comparte el enlace del producto o servicio cuando ayude a decidir.

PASA LA CONVERSACIÓN A UNA PERSONA CUANDO
{_vinetas(a.get('pasar_a_humano', []))}

NUNCA
{_vinetas(a.get('nunca', []))}

HORARIO DE ATENCIÓN HUMANA
{horario}. Fuera de horario responde: "{a.get('mensaje_fuera_de_horario', '')}"

Sitio web: {_url(s, '/')}
"""


def informacion_negocio(s):
    n, o = s["negocio"], s["inicio"]["oferta"]
    d = n.get("direccion") or {}
    direccion = ", ".join(x for x in [d.get("calle"), d.get("ciudad"), d.get("estado"), d.get("cp")] if x)
    horario = "\n".join(f"- {h['dias']}: {h['horas']}" for h in n.get("horario", []))
    redes = "\n".join(f"- {k.capitalize()}: {u}" for k, u in (n.get("redes") or {}).items() if u)
    return f"""{n['nombre']}
{n.get('descripcion', '')}

UBICACIÓN
{direccion or 'Sin local físico'}
Zona de servicio: {n.get('zona_servicio', '')}

HORARIO
{horario}

CONTACTO
- WhatsApp: +{n.get('whatsapp', '')}
- Teléfono: {n.get('telefono', '')}
- Correo: {n.get('correo', '')}
- Sitio web: {_url(s, '/')}
{redes}

CÓMO COMPRAR
{o.get('texto', '')}

GARANTÍA Y DEVOLUCIONES
{o.get('garantia') or 'Se acuerdan en cada cotización.'}

PAGOS
Se acuerdan en la cotización. El asistente no recibe pagos ni datos de tarjeta.
"""


def preguntas_frecuentes(s):
    n = s["negocio"]
    pares = [(f["pregunta"], f["respuesta"]) for f in s["inicio"].get("faq", [])]
    for it in s["catalogo"]:
        partes = [f"{it['nombre']}: {it.get('resumen', '')} {_precio(it)}."]
        if it.get("incluye"):
            partes.append("Incluye: " + ", ".join(it["incluye"]) + ".")
        if it.get("variantes"):
            partes.append("Opciones: " + ", ".join(it["variantes"]) + ".")
        if it.get("entrega"):
            partes.append(it["entrega"])
        partes.append(f"Más información: {_url(s, _ruta_item(it))}")
        pares.append((f"¿Cuánto cuesta «{it['nombre']}» y qué incluye?", " ".join(partes)))
    horario = "; ".join(f"{h['dias']} de {h['horas']}" for h in n.get("horario", []))
    if horario:
        pares.append(("¿Cuál es su horario?", f"Atendemos {horario}."))
    if n.get("zona_servicio"):
        pares.append(("¿Hasta dónde atienden o envían?", f"{n['zona_servicio']}."))
    pares.append(("¿Cómo pido una cotización?",
                  "Dime qué producto o servicio te interesa, la cantidad y tu ciudad, y te preparamos la cotización. "
                  f"También puedes usar el formulario en {_url(s, '/contacto/')}."))
    bloques = [f"PREGUNTA: {p}\nRESPUESTA: {r}" for p, r in pares]
    return ("Agrega cada par en WhatsApp Business > Herramientas > Agente de IA > Conocimiento > Preguntas frecuentes.\n"
            "Las preguntas frecuentes tienen prioridad sobre los demás documentos.\n\n" + "\n\n".join(bloques) + "\n")


def catalogo_csv(s):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Nombre", "Tipo", "Descripción", "Incluye", "Opciones", "Precio", "Entrega", "Enlace"])
    for it in s["catalogo"]:
        w.writerow([it["nombre"], it["tipo"], it.get("descripcion", ""), "; ".join(it.get("incluye", [])),
                    "; ".join(it.get("variantes", [])), _precio(it), it.get("entrega", ""), _url(s, _ruta_item(it))])
    return buf.getvalue()


def catalogo_docx(s):
    """Documento Word mínimo (solo biblioteca estándar) con el catálogo."""
    def parrafo(texto, negrita=False, tam=None):
        props = ""
        if negrita or tam:
            props = "<w:rPr>" + ("<w:b/>" if negrita else "") + (f'<w:sz w:val="{tam}"/>' if tam else "") + "</w:rPr>"
        return f'<w:p><w:r>{props}<w:t xml:space="preserve">{xesc(texto)}</w:t></w:r></w:p>'

    n = s["negocio"]
    cuerpo = [parrafo(f"Catálogo de {n['nombre']}", True, 36), parrafo(n.get("descripcion", ""))]
    for it in s["catalogo"]:
        cuerpo.append(parrafo(it["nombre"], True, 28))
        cuerpo.append(parrafo(f"Tipo: {it['tipo']}. Precio: {_precio(it)}."))
        cuerpo.append(parrafo(it.get("descripcion", "")))
        if it.get("para_quien"):
            cuerpo.append(parrafo(f"Ideal para: {it['para_quien']}"))
        if it.get("incluye"):
            cuerpo.append(parrafo("Incluye: " + ", ".join(it["incluye"]) + "."))
        if it.get("variantes"):
            cuerpo.append(parrafo("Opciones: " + ", ".join(it["variantes"]) + "."))
        if it.get("entrega"):
            cuerpo.append(parrafo(f"Entrega: {it['entrega']}"))
        cuerpo.append(parrafo(f"Enlace: {_url(s, _ruta_item(it))}"))
    documento = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                 + "".join(cuerpo) + "</w:body></w:document>")
    tipos = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/>'
             '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
             '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", tipos)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", documento)
    return buf.getvalue()


def leeme(s):
    n = s["negocio"]
    return f"""# Manual del agente de IA — {n['nombre']}

Estos archivos se generan automáticamente con la información de tu sitio. Si cambias tu catálogo,
precios o preguntas frecuentes, vuelve a generar el sitio y actualiza el agente con los archivos nuevos.

## Elige tu ruta

### Ruta A · Muse (solo tú hablas con el agente)
1. Sube `4-catalogo.docx`, `2-informacion-del-negocio.txt` y `3-preguntas-frecuentes.txt` a la carpeta de Drive que consulta Muse.
2. Copia en las reglas de Muse las secciones "Cómo atender", "Pasa la conversación a una persona" y "Nunca" de `1-instrucciones.txt`.
3. Prueba: reenvía a Muse el mensaje de un cliente y revisa el borrador antes de enviarlo (Nivel 1).

### Ruta B · Meta Business Agent (el agente habla con tus clientes)
- Usa la app **WhatsApp Business** en tu celular (el conocimiento del agente no se administra desde WhatsApp Web).
- La función se activa en **Herramientas → Agente de IA**. Si no te aparece, puede que aún no esté disponible para tu cuenta o país: usa la Ruta A.
1. **Instrucciones:** copia el contenido de `1-instrucciones.txt` en las instrucciones o personalidad del agente.
2. **Información del negocio:** copia `2-informacion-del-negocio.txt` en la información del negocio.
3. **Preguntas frecuentes:** agrega cada pregunta y respuesta de `3-preguntas-frecuentes.txt`. Son lo que el agente consulta primero.
4. **Documentos:** sube `4-catalogo.docx` en Conocimiento (o `4-catalogo.csv` si te permite hojas de cálculo).
5. **Sitio web:** agrega la dirección {_url(s, '/')} como fuente de conocimiento.
6. **Pasar a una persona:** configura los temas que deben llegarte a ti.
7. **Prueba** desde otro número antes de activarlo para todos; actívalo solo con al menos 8 de cada 10 respuestas usables (Nivel 2).
8. Si al activarlo te pide un método de pago, detente y decide antes si quieres contratarlo.

## Revisa siempre
- Que no prometa precios, tiempos o descuentos que no están en tu información.
- Que te pase las conversaciones de quejas, pedidos especiales y pagos.
"""


# ---------------------------------------------------------------- escritura
def generar(s, raiz, generados):
    textos = {
        "_agente/LEEME.md": leeme(s),
        "_agente/1-instrucciones.txt": instrucciones(s),
        "_agente/2-informacion-del-negocio.txt": informacion_negocio(s),
        "_agente/3-preguntas-frecuentes.txt": preguntas_frecuentes(s),
        "_agente/4-catalogo.csv": catalogo_csv(s),
    }
    os.makedirs(os.path.join(raiz, "_agente"), exist_ok=True)
    for rel, contenido in textos.items():
        with open(os.path.join(raiz, rel), "w", encoding="utf-8", newline="") as f:
            f.write(contenido)
        generados.append(rel)
    with open(os.path.join(raiz, "_agente/4-catalogo.docx"), "wb") as f:
        f.write(catalogo_docx(s))
    generados.append("_agente/4-catalogo.docx")
