"""Une las líneas del PDF en texto corrido."""

from __future__ import annotations

import re
import unicodedata

_PALABRAS = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
_CORTADA = re.compile(r"([^\W\d_]+)-$")
_PRIMERA = re.compile(r"^([^\W\d_]+)")


def vocabulario(lineas: list[str]) -> set[str]:
    """Las palabras que aparecen enteras (no cortadas) en el documento."""
    palabras: set[str] = set()
    for linea in lineas:
        sin_corte = _CORTADA.sub("", linea)
        palabras.update(p.lower() for p in _PALABRAS.findall(sin_corte))
    return palabras


def unir(lineas: list[str], conocidas: set[str]) -> str:
    """Une líneas con un espacio, reparando las palabras cortadas con guion.

    «ocu-» + «rrencia» -> «ocurrencia». Si el documento escribe «pre-profesionales»
    con guion en otro sitio (y no «preprofesionales»), el guion se conserva.
    """
    texto = ""
    for linea in lineas:
        cortada = _CORTADA.search(texto)
        primera = _PRIMERA.match(linea)
        siglas = cortada and primera and cortada.group(1).isupper() and primera.group(1).isupper()
        if cortada and primera and (linea[0].islower() or siglas):
            junta = (cortada.group(1) + primera.group(1)).lower()
            con_guion = f"{cortada.group(1)}-{primera.group(1)}".lower()
            if con_guion in conocidas and junta not in conocidas:
                texto += linea
            else:
                texto = texto[:-1] + linea
        else:
            texto = f"{texto} {linea}" if texto else linea
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", texto)).strip()


def normalizar_busqueda(texto: str) -> str:
    """Minúsculas y sin tildes, igual que el índice que la app ya sabe leer."""
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))