"""Decide qué es cada línea: adorno de página, encabezado, nota o texto."""

from __future__ import annotations

import re

from .fuente import Linea

_ENCABEZADO = re.compile(
    r"^(TÍTULO|CAPÍTULO|SUBCAPÍTULO|Título|Capítulo|Subcapítulo)\s+[A-ZÁÉÍÓÚ]+$"
)
_ARTICULO = re.compile(r"^(?:ART\.|Artículo)\s*(\d{1,3})\s*\.\s*-\s*(.*)$")
_NOTA = re.compile(r"^\((Artículo|Definición|Capítulo|Subcapítulo|Literal|Numeral|Párrafo)\b")
NIVELES = {"TÍTULO": "titulo", "CAPÍTULO": "capitulo", "SUBCAPÍTULO": "subcapitulo"}


def es_adorno(linea: Linea) -> bool:
    """Cabecera, pestaña lateral o número de página: no son parte de la norma."""
    if linea.arriba < 30:
        return True
    return linea.arriba > 420 and linea.texto.isdigit()


def nivel_de_encabezado(linea: Linea) -> str | None:
    """'titulo', 'capitulo', 'subcapitulo' o None."""
    m = _ENCABEZADO.match(linea.texto)
    if m is None or linea.tam < 9:
        return None
    return NIVELES[m.group(1).upper()]


def es_negrita(linea: Linea) -> bool:
    return "Bold" in linea.letra or "Black" in linea.letra


def es_nombre_de_encabezado(linea: Linea) -> bool:
    """Las líneas en negrita que siguen a un encabezado son su nombre."""
    return es_negrita(linea) and not es_inicio_de_nota(linea)


def inicio_de_articulo(linea: Linea) -> tuple[int, str] | None:
    """(número, resto de la línea) si aquí empieza un artículo."""
    m = _ARTICULO.match(linea.texto)
    return (int(m.group(1)), m.group(2)) if m else None


def es_inicio_de_nota(linea: Linea) -> bool:
    """«(Artículo modificado por D.S. …)», en negrita pequeña."""
    return linea.tam <= 7 and "Bold" in linea.letra and bool(_NOTA.match(linea.texto))


def es_fin_del_articulado(linea: Linea) -> bool:
    """Después de esto vienen disposiciones y anexos, que la v1 no incluye."""
    return linea.tam >= 9 and linea.texto.startswith("DISPOSICIÓN COMPLEMENTARIA")