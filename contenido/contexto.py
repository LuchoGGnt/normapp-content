"""Arma el texto que se indexa y se vectoriza. El texto que se muestra no cambia."""

from __future__ import annotations

import re

from .estructura import Seccion
from .trocear import Trozo

MAX_PREAMBULO = 40
_NOTA = re.compile(r"\s*\((?:Artículo|Definición|Literal|Numeral|Párrafo)[^()]*D\.S\.[^()]*\)\.?")


def ruta_de(seccion: int | None, secciones: dict[int, Seccion]) -> str:
    """«CAPÍTULO. SUBCAPÍTULO», sin numeración ni el título."""
    partes: list[str] = []
    while seccion is not None:
        s = secciones[seccion]
        if s.nivel != "titulo":
            partes.append(s.rotulo.split(" - ", 1)[-1])
        seccion = s.padre
    return ". ".join(reversed(partes))


def sin_notas(texto: str) -> str:
    """Quita «(Artículo modificado por …)»: ensucia la búsqueda."""
    return _NOTA.sub("", texto).strip()


def texto_indexado(trozo: Trozo, trozos: list[Trozo], ruta: str) -> str:
    partes = [ruta]
    preambulo = next((t for t in trozos if t.etiqueta.startswith("preámbulo")), None)
    if trozo.etiqueta.startswith("inciso") and preambulo is not None:
        palabras = sin_notas(preambulo.texto).split(" ")
        partes.append(" ".join(palabras[:MAX_PREAMBULO]))
    partes.append(sin_notas(trozo.texto))
    return ". ".join(p for p in partes if p)
