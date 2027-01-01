#!/usr/bin/env python3
"""Genera las páginas de la web a partir del Markdown.

  python3 build.py            # pide la contraseña de las soluciones
  IA_SOL_PASS=... python3 build.py

Necesita pandoc (>= 2.x) y la librería `cryptography` (pip install cryptography).

Las fuentes con soluciones (`contenidos/*.md`) NO se suben al repositorio
público (están en .gitignore). En la web, cada bloque
<details class="sol">…</details> se cifra con AES-256-GCM y una clave derivada
de la contraseña con PBKDF2-SHA256: el texto de las soluciones no aparece en el
HTML publicado y solo se descifra en el navegador con la contraseña.
"""
import base64
import getpass
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

RAIZ = Path(__file__).resolve().parent
PLANTILLA = RAIZ / "assets" / "plantilla.html"
ITERACIONES = 250_000

# (fuente, salida, clave de navegación)
PAGINAS = [
    ("contenidos/ud1.md", "ud1.html", "ud1"),
    ("contenidos/ejercicios.md", "ejercicios.html", "ejercicios"),
    ("contenidos/ud3-vision.md", "ud3-vision.html", "ud3-vision"),
    ("contenidos/ud4-lenguaje.md", "ud4-lenguaje.html", "ud4-lenguaje"),
    ("contenidos/ud5-ml.md", "ud5-ml.html", "ud5-ml"),
    ("contenidos/asignatura.md", "asignatura.html", "asignatura"),
    ("contenidos/datos.md", "datos.html", "datos"),
    ("contenidos/libro.md", "libro.html", "libro"),
    ("contenidos/apps.md", "apps.html", "apps"),
    ("contenidos/chuletas.md", "chuletas.html", "chuletas"),
    ("contenidos/itinerario.md", "itinerario.html", "itinerario"),
    ("contenidos/algoritmos.md", "algoritmos.html", "algoritmos"),
    ("contenidos/recursos.md", "recursos.html", "recursos"),
    ("contenidos/ampliacion.md", "ampliacion.html", "ampliacion"),
    ("descargas/Teoria_Fundamental_Conceptos_UD2.md", "teoria.html", "teoria"),
]

SOL = re.compile(r'<details class="sol">\s*<summary>(.*?)</summary>.*?</details>', re.S)


# --- Unidad de cada sección (teoría y ejercicios son comunes a todo el curso) ---
UNIDADES = {
    "UD1": "ud1.html",
    "UD2": "asignatura.html#las-cinco-unidades",   # la UD2 no tiene página propia
    "UD3": "ud3-vision.html",
    "UD4": "ud4-lenguaje.html",
    "UD5": "ud5-ml.html",
    "Todas": "asignatura.html#las-cinco-unidades",
    "Extra": "ampliacion.html",                    # fuera del temario de 1.º de Bachillerato
}
# Teoría: por número de sección (h2) o de apartado (h3, solo si cambia respecto a su sección)
UD_TEORIA = {
    "0": ["UD1"], "1": ["UD2"], "2": ["UD2"], "3": ["UD2"], "4": ["UD2"], "5": ["UD2"],
    "6": ["UD2"], "7": ["UD2"], "8": ["UD2"], "9": ["UD2"], "10": ["UD5"],
    "11": ["UD2", "UD5"], "12": ["UD2", "UD3", "UD5"], "13": ["UD2", "UD5"], "14": ["Todas"],
    "12.1": ["UD2"], "12.2": ["UD3", "UD5"], "12.3": ["UD2", "UD5"], "12.4": ["UD2"],
    "13.7": ["UD5"], "13.8": ["UD5"],
    "14.1": ["UD1"], "14.2": ["UD1"], "14.3": ["UD2"], "14.4": ["UD5"], "14.5": ["UD2"],
    "14.6": ["UD2"], "14.7": ["UD3", "UD5"], "14.8": ["UD4"], "14.9": ["UD2"],
    "14.10": ["UD2"], "14.11": ["UD2"], "14.12": ["UD1", "UD2"], "14.13": ["UD2"],
    "14.14": ["UD2"], "14.17": ["UD1", "UD2"], "14.18": ["UD2"], "14.19": ["UD2", "UD4", "UD5"], "14.20": ["UD1", "UD2"], "14.21": ["UD2", "UD5"],
}
# Ejercicios: por letra de bloque
UD_EJERCICIOS = {
    "A": ["UD2"],
    "B": ["UD2"],
    "C": ["UD2"],
    "D": ["UD2"],
    "E": ["UD2", "UD5"],
    "F": ["UD2"],
    "G": ["UD2"],
    "H": ["UD1", "UD4"],
    "I": ["UD2", "UD5", "Extra"],
    "J": ["UD2"],
    "K": ["UD2"],
    "L": ["UD3", "UD5"],
    "M": ["UD2"],
    "N": ["UD1", "UD2", "UD5"],
    "O": ["UD5"],
    "P": ["UD2"],
    "Q": ["UD2", "UD3", "UD5", "Extra"],
    "R": ["UD5"],
    "S": ["UD2"],
    "T": ["UD5"],
    "U": ["UD4", "Extra"],
    "V": ["Extra"],
    "W": ["UD4", "UD5"],
    "X": ["UD1", "Extra"],
    "Y": ["UD4"],
    "Z": ["UD2"],
    "AA": ["UD5"],
    "AB": ["UD2", "UD4"],
    "AC": ["UD4", "Extra"],
    "AD": ["UD5"],
    "AE": ["UD2", "UD5"],
    "AF": ["UD2", "UD3", "UD4", "UD5", "Extra"],
    "AG": ["UD1", "UD2"],
    "AH": ["UD5", "Extra"],
    "AI": ["UD4"],
    "AJ": ["UD2"],
    "AK": ["UD2"],
    "AL": ["UD2"],
    "AM": ["UD2", "UD5", "Extra"],
    "AN": ["UD2", "UD5"],
    "AO": ["UD4"],
    "AP": ["UD2", "UD5"],
    "AQ": ["UD2", "UD5", "Extra"],
    "AR": ["UD2"],
    "AS": ["UD5"],
    "AT": ["UD3", "UD5"],
    "AU": ["UD5"],
    "AV": ["UD4"],
    "AW": ["Extra"],
    "AX": ["UD2"],
    "AY": ["UD3", "UD5"],
    "AZ": ["UD1", "UD4", "UD5"],
    "BA": ["Extra"],
    "BB": ["UD5"],
    "BC": ["Extra"],
    "BD": ["UD5"],
    "BE": ["UD4"],
    "BF": ["UD5"],
    "BG": ["UD4", "UD5"],
    "BH": ["UD2"],
    "BI": ["UD2"],
    "BJ": ["UD1", "UD5"],
    "BK": ["UD2"],
    "BL": ["UD2"],
    "BM": ["Extra"],
    "BN": ["UD2"],
    "BO": ["UD5"],
    "BP": ["UD4"],
    "BQ": ["UD4"],
    "BR": ["UD5"],
    "BS": ["UD4"],
    "BT": ["UD4", "UD5"],
    "BU": ["UD5"],
    "BV": ["UD2", "UD5"],
    "BW": ["UD2", "UD5"],
    "BX": ["UD4"],
    "BY": ["UD1", "UD2"],
    "BZ": ["UD2", "UD5"],
    "CA": ["UD4"],
    "CB": ["UD2", "UD5"],
    "CC": ["UD1", "UD4", "UD5"],
    "CD": ["UD1", "UD4"],
    "prompt": ["UD2"],
}
# Cada ejercicio (h3 «En ·»): la UD donde se recomienda, o «Extra» si queda fuera del temario
UD_EJERCICIO = {
    "E1": ["UD2"],
    "E2": ["UD2"],
    "E3": ["UD2"],
    "E4": ["UD2"],
    "E5": ["UD2"],
    "E6": ["UD2"],
    "E7": ["UD2"],
    "E8": ["UD2"],
    "E9": ["UD2"],
    "E10": ["UD2"],
    "E11": ["UD2"],
    "E12": ["UD2"],
    "E13": ["UD2"],
    "E14": ["UD2"],
    "E15": ["UD2"],
    "E16": ["UD2"],
    "E17": ["UD2"],
    "E18": ["UD2"],
    "E19": ["UD2"],
    "E20": ["UD2"],
    "E21": ["UD2"],
    "E22": ["UD2"],
    "E23": ["UD2"],
    "E24": ["UD2"],
    "E25": ["UD2"],
    "E26": ["UD2", "UD5"],
    "E27": ["UD2", "UD5"],
    "E28": ["UD2"],
    "E29": ["UD2"],
    "E30": ["UD2"],
    "E31": ["UD2"],
    "E32": ["UD2"],
    "E33": ["UD2"],
    "E34": ["UD2"],
    "E35": ["UD2"],
    "E36": ["UD2"],
    "E37": ["UD2"],
    "E38": ["UD2"],
    "E39": ["UD2"],
    "E40": ["UD2"],
    "E41": ["UD2"],
    "E42": ["UD4"],
    "E43": ["UD4"],
    "E44": ["UD4"],
    "E45": ["UD4"],
    "E46": ["UD4"],
    "E47": ["UD2"],
    "E48": ["UD2"],
    "E49": ["UD2", "UD5"],
    "E50": ["UD2"],
    "E51": ["Extra"],
    "E52": ["UD2"],
    "E53": ["UD2"],
    "E54": ["UD2"],
    "E55": ["UD2"],
    "E56": ["UD2"],
    "E57": ["UD2"],
    "E58": ["UD2"],
    "E59": ["UD2"],
    "E60": ["UD2"],
    "E61": ["UD2"],
    "E62": ["UD5"],
    "E63": ["UD5"],
    "E64": ["UD5"],
    "E65": ["UD5"],
    "E66": ["UD5"],
    "E67": ["UD5"],
    "E68": ["UD3", "UD5"],
    "E69": ["UD5"],
    "E70": ["UD2"],
    "E71": ["UD2"],
    "E72": ["UD2"],
    "E73": ["UD2"],
    "E74": ["UD2"],
    "E75": ["UD2"],
    "E76": ["UD2"],
    "E77": ["UD2", "UD5"],
    "E78": ["UD1"],
    "E79": ["UD2"],
    "E80": ["UD5"],
    "E81": ["UD5"],
    "E82": ["UD5"],
    "E83": ["UD2"],
    "E84": ["UD2"],
    "E85": ["UD2"],
    "E86": ["UD2"],
    "E87": ["UD2"],
    "E88": ["UD2"],
    "E89": ["UD3", "UD5"],
    "E90": ["Extra"],
    "E91": ["UD5"],
    "E92": ["UD5"],
    "E93": ["UD5"],
    "E94": ["UD5"],
    "E95": ["UD2"],
    "E96": ["UD2"],
    "E97": ["UD2"],
    "E98": ["UD2"],
    "E99": ["UD5"],
    "E100": ["Extra"],
    "E101": ["Extra"],
    "E102": ["UD4"],
    "E103": ["UD4"],
    "E104": ["UD4"],
    "E105": ["Extra"],
    "E106": ["Extra"],
    "E107": ["Extra"],
    "E108": ["Extra"],
    "E109": ["UD4"],
    "E110": ["UD5"],
    "E111": ["UD1"],
    "E112": ["Extra"],
    "E113": ["UD4"],
    "E114": ["UD4"],
    "E115": ["UD2"],
    "E116": ["UD2"],
    "E117": ["UD5"],
    "E118": ["UD2", "UD4"],
    "E119": ["UD2"],
    "E120": ["UD4"],
    "E121": ["Extra"],
    "E122": ["UD4"],
    "E123": ["UD4"],
    "E124": ["UD5"],
    "E125": ["UD5"],
    "E126": ["UD5"],
    "E127": ["Extra"],
    "E128": ["UD2", "UD5"],
    "E129": ["UD5"],
    "E130": ["Extra"],
    "E131": ["Extra"],
    "E132": ["UD4"],
    "E133": ["UD2"],
    "E134": ["UD2"],
    "E135": ["UD4"],
    "E136": ["UD1", "UD4"],
    "E137": ["UD4"],
    "E138": ["UD4"],
    "E139": ["UD2"],
    "E140": ["UD2"],
    "E141": ["UD2"],
    "E142": ["UD2"],
    "E143": ["UD5"],
    "E144": ["UD5"],
    "E145": ["UD2"],
    "E146": ["UD2"],
    "E147": ["UD2", "UD3", "UD4", "UD5"],
    "E148": ["Extra"],
    "E149": ["UD4"],
    "E150": ["UD3"],
    "E151": ["UD3"],
    "E152": ["UD2"],
    "E153": ["UD5"],
    "E154": ["UD4"],
    "E155": ["UD4"],
    "E156": ["UD1"],
    "E157": ["UD1", "UD2"],
    "E158": ["UD5"],
    "E159": ["UD5"],
    "E160": ["UD5"],
    "E161": ["UD5"],
    "E162": ["UD4"],
    "E163": ["UD4"],
    "E164": ["UD5"],
    "E165": ["Extra"],
    "E166": ["UD4"],
    "E167": ["UD4"],
    "E168": ["UD2"],
    "E169": ["UD2"],
    "E170": ["UD2"],
    "E171": ["UD2"],
    "E172": ["UD2"],
    "E173": ["UD2"],
    "E174": ["Extra"],
    "E175": ["Extra"],
    "E176": ["UD5"],
    "E177": ["UD2"],
    "E178": ["UD5"],
    "E179": ["UD2", "UD5"],
    "E180": ["UD2", "UD5"],
    "E181": ["UD4"],
    "E182": ["UD4"],
    "E183": ["UD2", "UD5"],
    "E184": ["UD2", "UD5"],
    "E185": ["Extra"],
    "E186": ["UD5"],
    "E187": ["UD5"],
    "E188": ["UD2"],
    "E189": ["UD2"],
    "E190": ["UD2"],
    "E191": ["UD5"],
    "E192": ["UD5"],
    "E193": ["UD3", "UD5"],
    "E194": ["UD3", "UD5"],
    "E195": ["UD5"],
    "E196": ["UD4"],
    "E197": ["Extra"],
    "E198": ["UD2"],
    "E199": ["UD3", "UD5"],
    "E200": ["UD1", "UD4", "UD5"],
    "E201": ["Extra"],
    "E202": ["UD5"],
    "E203": ["Extra"],
    "E204": ["UD5"],
    "E205": ["UD4"],
    "E206": ["UD5"],
    "E207": ["UD4", "UD5"],
    "E208": ["UD2"],
    "E209": ["UD2"],
    "E210": ["UD1", "UD5"],
    "E211": ["UD2"],
    "E212": ["UD2"],
    "E213": ["Extra"],
    "E214": ["UD2"],
    "E215": ["UD5"],
    "E216": ["UD4"],
    "E217": ["UD4"],
    "E218": ["UD5"],
    "E219": ["UD4"],
    "E220": ["UD4", "UD5"],
    "E221": ["UD5"],
    "E222": ["UD2", "UD5"],
    "E223": ["UD2", "UD5"],
    "E224": ["UD4"],
    "E225": ["UD1", "UD2"],
    "E226": ["UD2", "UD5"],
    "E227": ["UD4"],
    "E228": ["UD5"],
    "E229": ["UD2"],
    "E230": ["UD1", "UD4", "UD5"],
    "E231": ["UD1", "UD4"],
}
UD_EJERCICIOS.update(UD_EJERCICIO)
CABECERA = re.compile(r'<(h[23])\s+id="([^"]+)">(.*?)</\1>', re.S)


def clave_teoria(nivel, texto):
    t = texto.replace("🔟", "10")
    t = re.sub(r"(\d)\ufe0f\u20e3", r"\1", t)
    m = re.match(r"\s*(\d+(?:\.\d+)?)", t)
    if not m:
        return None
    return m.group(1) if (nivel == "h2" or "." in m.group(1)) else None


def clave_ejercicios(nivel, texto):
    if nivel == "h3":
        m = re.match(r"\s*(E\d+)\s*·", texto)
        return m.group(1) if m else None
    if nivel != "h2":
        return None
    m = re.match(r"\s*Bloque\s+([A-Z]{1,2})\s", texto)
    if m:
        return m.group(1)
    return "prompt" if "prompt" in texto else None


def etiquetas(uds):
    enlaces = "".join(f'<a class="ud-tag" data-ud="{u}" href="{UNIDADES[u]}" title="{'Todas las unidades' if u == 'Todas' else 'Fuera del temario de 1.º de Bachillerato' if u == 'Extra' else 'Ir a la ' + u}">{u}</a>' for u in uds)
    return f'<span class="ud-tags">{enlaces}</span>'


def marcar_unidades(html, nav):
    if nav == "teoria":
        tabla, clave = UD_TEORIA, clave_teoria
    elif nav == "ejercicios":
        tabla, clave = UD_EJERCICIOS, clave_ejercicios
    else:
        return html
    marcadas = {}

    def cabecera(m):
        nivel, ident, texto = m.groups()
        k = clave(nivel, re.sub(r"<[^>]+>", "", texto))
        if k is None or k not in tabla:
            return m.group(0)
        if nivel == "h2":   # en el índice lateral, solo los bloques
            marcadas[ident] = tabla[k]
        return f'<{nivel} id="{ident}">{texto}{etiquetas(tabla[k])}</{nivel}>'

    html = CABECERA.sub(cabecera, html)
    for ident, uds in marcadas.items():
        patron = re.compile(r'(<a\s+href="#' + re.escape(ident) + r'"\s+id="toc-[^"]*">.*?</a>)', re.S)
        html = patron.sub(lambda m: m.group(1) + etiquetas(uds), html, count=1)
    return html


def b64(b: bytes) -> str:
    return base64.b64encode(b).decode()


def cifrar_soluciones(html: str, password: str):
    sal = secrets.token_bytes(16)
    clave = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=ITERACIONES).derive(password.encode())
    aes = AESGCM(clave)
    n = 0

    def sustituir(m):
        nonlocal n
        n += 1
        iv = secrets.token_bytes(12)
        ct = aes.encrypt(iv, m.group(0).encode(), None)
        etiqueta = re.sub(r"<[^>]+>", "", m.group(1)).replace('"', "&quot;")
        return f'<div class="sol-lock" data-label="{etiqueta}" data-iv="{b64(iv)}" data-ct="{b64(ct)}"></div>'

    return SOL.sub(sustituir, html), b64(sal), n


# Menú principal: una sola definición para todas las páginas (plantilla, index.html y mapa.html).
# Cada entrada: (texto, enlace, clave de página) o (grupo, [(texto, descripción, enlace, clave), ...]).
MENU = [
    ("Inicio", "./", "index"),
    ("Unidades", [
        ("La asignatura", "Programación, criterios y evaluación", "asignatura.html", "asignatura"),
        ("UD1 · Conceptos de IA", "Qué es la IA, búsqueda, agentes, ética", "ud1.html", "ud1"),
        ("UD2 · Python y datos", "En la teoría y los ejercicios del curso", "teoria.html#1️⃣-fundamentos-de-programación", None),
        ("UD3 · Visión artificial", "Imágenes, CNN, YOLO, OCR", "ud3-vision.html", "ud3-vision"),
        ("UD4 · Lenguaje", "PLN, embeddings, Transformers", "ud4-lenguaje.html", "ud4-lenguaje"),
        ("UD5 · Aprendizaje automático", "Modelos, métricas, validación, ética", "ud5-ml.html", "ud5-ml"),
    ]),
    ("Teoría", "teoria.html", "teoria"),
    ("Ejercicios", "ejercicios.html", "ejercicios"),
    ("Git y GitHub", "teoria.html#git-y-github-paso-a-paso", None),
    ("Guías", [
        ("Itinerario IA con Python", "De Python a experto en IA en seis etapas", "itinerario.html", "itinerario"),
        ("Análisis de datos", "De los datos al modelo", "datos.html", "datos"),
        ("Algoritmos de IA", "Catálogo: qué hace cada uno y cuándo usarlo", "algoritmos.html", "algoritmos"),
        ("Mapa de librerías", "Guía visual de Python para IA", "mapa.html", "mapa"),
        ("Ampliación", "Más allá del currículo de Bachillerato", "ampliacion.html", "ampliacion"),
    ]),
    ("Recursos", [
        ("Recursos para aprender", "Vídeos, cursos y webs, por unidad", "recursos.html", "recursos"),
        ("Apps y juegos", "Proyectos con rúbrica", "apps.html", "apps"),
        ("Chuletas", "Infografías de las librerías", "chuletas.html", "chuletas"),
        ("El libro", "J. F. Puentes, capítulo a capítulo", "libro.html", "libro"),
    ]),
]


ICO_MENU = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true">'
            '<path d="M4 7h16M4 12h16M4 17h16"/></svg>')
ICO_FLECHA = ('<svg viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
              '<path d="M2.5 4.5 6 8l3.5-3.5"/></svg>')
ICO_LUNA = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>')
ICO_SOL = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">'
           '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>')


def menu_html(actual):
    """Navegación principal (patrón «responsive site navigation») y el interruptor claro/oscuro.

    Una sola lista: sin JavaScript es un popover nativo que abre el botón «Menú»; menu.js la pone
    en línea cuando cabe. Los grupos son un botón con aria-expanded seguido de su lista."""
    def cur(clave):
        return ' aria-current="page"' if clave == actual else ""
    li = []
    for entrada in MENU:
        if isinstance(entrada[1], str):
            texto, enlace, clave = entrada
            li.append(f'<li><a href="{enlace}"{cur(clave)}>{texto}</a></li>')
            continue
        grupo, items = entrada
        ident = "menu-" + grupo.lower()
        clase = "menu-grupo actual" if any(c == actual for *_, c in items) else "menu-grupo"
        sub = "".join(f'<li><a href="{e}"{cur(c)}>{t}<small>{d}</small></a></li>' for t, d, e, c in items)
        li.append(f'<li class="{clase}"><button type="button" class="menu-grupo-boton" aria-expanded="false" '
                  f'aria-controls="{ident}">{grupo}{ICO_FLECHA}</button><ul class="menu-sub" id="{ident}">{sub}</ul></li>')
    tema = ('<button type="button" class="tema">'
            f'<span class="a-oscuro">{ICO_LUNA}<span class="solo-lector">Cambiar a modo oscuro</span></span>'
            f'<span class="a-claro">{ICO_SOL}<span class="solo-lector">Cambiar a modo claro</span></span></button>')
    return ('<nav class="menu" aria-label="Principal">'
            '<button type="button" class="menu-boton" popovertarget="menu-lista" aria-controls="menu-lista">'
            f'{ICO_MENU}Menú</button>'
            '<ul class="menu-lista" id="menu-lista" popover="auto">' + "".join(li) + '</ul></nav>' + tema)


MARCA_MENU = re.compile(r"<!-- menu -->.*?<!-- /menu -->", re.S)


MARCA_CABEZA = re.compile(r"<!-- cabeza -->.*?<!-- /cabeza -->", re.S)


def actualizar_menus_estaticos():
    """index.html y mapa.html no salen de pandoc: se les reescribe la cabeza (tipografías, estilos,
    esquema de color) y el menú entre las marcas, para que sean iguales que en la plantilla."""
    plantilla = PLANTILLA.read_text(encoding="utf-8")
    cabeza = MARCA_CABEZA.search(plantilla).group(0)
    for archivo, clave in [("index.html", "index"), ("mapa.html", "mapa")]:
        ruta = RAIZ / archivo
        texto = ruta.read_text(encoding="utf-8")
        nuevo = MARCA_MENU.sub(lambda m: "<!-- menu -->" + menu_html(clave) + "<!-- /menu -->", texto)
        nuevo = MARCA_CABEZA.sub(lambda m: cabeza, nuevo)
        if nuevo != texto:
            ruta.write_text(nuevo, encoding="utf-8")


def main():
    faltan = [f for f, _, _ in PAGINAS if not (RAIZ / f).exists()]
    if faltan:
        sys.exit("Faltan fuentes: " + ", ".join(faltan) + "\n(las de contenidos/ están en el Proyecto de Claude, no en GitHub)")
    password = os.environ.get("IA_SOL_PASS") or getpass.getpass("Contraseña de las soluciones: ")
    for fuente, salida, nav in PAGINAS:
        extra = ["--metadata", "title=Teoría",
                 "--metadata", "description=Teoría de todo el curso de Tecnoloxías Intelixentes, de la UD1 a la UD5: conceptos de IA, Python, NumPy, Pandas, visualización, ETL, ML, Big Data, librerías, apps, redes neuronales e IA generativa."] if nav == "teoria" else []
        html = subprocess.run(
            ["pandoc", fuente, "-f", "gfm+yaml_metadata_block", "-t", "html5", "-s",
             "--template", str(PLANTILLA), "--toc", "--toc-depth=3",
             "--highlight-style=pygments", "-V", f"menu={menu_html(nav)}", *extra],
            cwd=RAIZ, check=True, capture_output=True, text=True).stdout
        html = marcar_unidades(html, nav)
        html, sal, n = cifrar_soluciones(html, password)
        if n:
            html = html.replace('<article class="content"',
                                f'<article class="content" data-salt="{sal}" data-iter="{ITERACIONES}"', 1)
        (RAIZ / salida).write_text(html, encoding="utf-8")
        print(f"{salida:<20} {n:>3} soluciones cifradas")
    actualizar_menus_estaticos()


if __name__ == "__main__":
    main()
