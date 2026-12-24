"""Parte cada artículo en trozos (chunks) por sus incisos."""

from __future__ import annotations

import re
from dataclasses import dataclass

MAX_PALABRAS = 300

_INCISO = re.compile(r"(?:(?<=\s)|^)([a-z])\)\s")
_FIN_FRASE = re.compile(r"(?<=[.;:])\s+(?=[A-ZÁÉÍÓÚÑ0-9¿(])")


@dataclass(frozen=True)
class Trozo:
    orden: int
    etiqueta: str
    texto: str


def _marcas(texto: str) -> list[tuple[int, str]]:
    """Posición y letra de las listas a), b), c)… de al menos dos elementos."""
    listas: list[list[tuple[int, str]]] = [[]]
    esperada = "a"
    for m in _INCISO.finditer(texto):
        letra, pos = m.group(1), m.start(1)
        antes = texto[:pos].rstrip()
        if antes and antes[-1] not in ":;.":
            continue  # es una cita: «el inciso a) del artículo 2»
        if letra == "a":
            listas.append([(pos, letra)])
            esperada = "b"
        elif letra == esperada:
            listas[-1].append((pos, letra))
            esperada = chr(ord(letra) + 1)
    return [marca for lista in listas if len(lista) >= 2 for marca in lista]


def _partir(texto: str, maximo: int) -> list[str]:
    """Agrupa frases sin pasar de `maximo` palabras."""
    if len(texto.split(" ")) <= maximo:
        return [texto]
    piezas: list[str] = []
    for frase in _FIN_FRASE.split(texto):
        palabras = frase.split(" ")
        for i in range(0, len(palabras), maximo):
            piezas.append(" ".join(palabras[i : i + maximo]))
    grupos = [piezas[0]]
    for pieza in piezas[1:]:
        if len(grupos[-1].split(" ")) + len(pieza.split(" ")) <= maximo:
            grupos[-1] += " " + pieza
        else:
            grupos.append(pieza)
    return grupos


def dividir(texto: str, maximo: int = MAX_PALABRAS) -> list[Trozo]:
    """Los trozos, unidos con un espacio, reproducen el artículo exactamente."""
    marcas = _marcas(texto)
    segmentos: list[tuple[str, str]] = []
    if not marcas:
        segmentos.append(("artículo", texto))
    else:
        preambulo = texto[: marcas[0][0]].strip()
        if preambulo:
            segmentos.append(("preámbulo", preambulo))
        fines = [pos for pos, _ in marcas[1:]] + [len(texto)]
        for (pos, letra), fin in zip(marcas, fines, strict=True):
            segmentos.append((f"inciso {letra}", texto[pos:fin].strip()))

    trozos: list[Trozo] = []
    for etiqueta, cuerpo in segmentos:
        partes = _partir(cuerpo, maximo)
        for i, parte in enumerate(partes, start=1):
            nombre = etiqueta if len(partes) == 1 else f"{etiqueta} (parte {i}/{len(partes)})"
            trozos.append(Trozo(len(trozos) + 1, nombre, parte))
    return trozos
