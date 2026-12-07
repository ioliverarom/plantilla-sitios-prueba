# Plantilla de sitios web — versión base

Sitio estático generado a partir de un solo archivo de datos. Pensado para que Claude lo llene a partir de la entrevista con el emprendedor y lo publique en Hostinger.

## Cómo funciona

1. Todo el contenido vive en `_fuente/sitio.json` (negocio, marca, textos de cada bloque, catálogo, preguntas frecuentes, datos legales).
2. `python3 _fuente/construir.py` genera el sitio completo en la raíz del repositorio.
3. `python3 _fuente/mapa.py` genera el **Mapa de tu sitio** en `_mapa/mapa-del-sitio.html`: cada zona con su código (I1, P2, G1…), lo que dice hoy y un armador de mensajes para pedir cambios a Claude.
3. Se guarda en GitHub y Hostinger lo publica.

## Qué genera

- **Inicio** con los bloques de la estructura base: gancho, problema, tormenta, arcoíris, "Hola, somos…", catálogo, oferta, testimonios, preguntas frecuentes y cierre.
- **Una página por producto o servicio** (`/productos/…/`, `/servicios/…/`).
- **Contacto** con formulario (PHP, con casilla de aviso de privacidad y protección contra robots) y WhatsApp.
- **Aviso de privacidad** y **términos** (modelos base para revisar).
- **SEO técnico:** título, descripción, canonical, Open Graph, JSON-LD (negocio, producto o servicio, FAQ, migas), `sitemap.xml`, `robots.txt` (con opción de permitir rastreadores de IA), `llms.txt`.
- **Analítica:** Google Analytics 4 solo si se configura `ga4_id`, con banner de cookies y eventos de clic en WhatsApp y envío de formulario.
- **`.htaccess`:** página 404, caché y bloqueo de archivos internos (`_fuente`, `_agente`, `_mapa`, `.git`).
- **Manual del agente de IA** en `_agente/` (no se publica): instrucciones, información del negocio, preguntas frecuentes y catálogo (Word y CSV) listos para cargar en el agente de IA de WhatsApp Business, con una guía paso a paso (`LEEME.md`). Se configura en la sección `agente` de `sitio.json`.

## Reglas

- Imágenes en `assets/img/`. Si falta una, el sitio muestra un recuadro de **"Imagen pendiente"**.
- Sin testimonios reales, la sección muestra un aviso de pendiente: nunca se inventan.
- `indexable: false` mantiene el sitio fuera de Google hasta que esté listo.
