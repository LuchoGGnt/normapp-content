"""Lee el PDF oficila y lo convierte en líneas con su tipo de letra y posición."""

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pdfplumber


@dataclass(frozen=True)
class Linea:
    pagina: int
    x0: float
    arriba: float
    tam: float
    letra: str
    texto: str


def huella(ruta: Path) -> str:
    """La huella SHA-256 del archivo, en hexadecimal."""
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def comprobar_fuente(ruta: Path, esperada: str) -> None:
    """Se niega a seguir si el PDF no es exactamente el que se revisó."""
    real = huella(ruta)
    if real != esperada:
        raise ValueError(
            f"El PDF no es el esperado.\n   esperado: {esperada}\n   recibido: {real}"
        )


def _lo_mas_comun(valores):
    return Counter(valores).most_common(1)[0][0]


def leer_lineas(ruta: Path) -> list[Linea]:
    """Todas las líneas del PDF, en orden de lectura."""
    lineas: list[Linea] = []
    with pdfplumber.open(ruta) as pdf:
        for numero, pagina in enumerate(pdf.pages, start=1):
            for cruda in pagina.extract_text_lines(return_chars=True):
                letras = cruda["chars"]
                lineas.append(
                    Linea(
                        pagina=numero,
                        x0=round(cruda["x0"], 1),
                        arriba=round(cruda["top"], 1),
                        tam=_lo_mas_comun(round(c["size"], 1) for c in letras),
                        letra=_lo_mas_comun(c["fontname"].split("+")[-1] for c in letras),
                        texto=cruda["text"].strip(),
                    )
                )
    return lineas
