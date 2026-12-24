"""Convierte las líneas en el árbol de secciones y la lista de artículos."""

from __future__ import annotations

from dataclasses import dataclass, field

from . import clasificar
from .fuente import Linea
from .texto import unir, vocabulario


@dataclass
class Seccion:
    id: int
    padre: int | None
    nivel: str
    rotulo: str


@dataclass
class Articulo:
    numero: int
    seccion: int | None
    texto: str = ""
    notas: list[str] = field(default_factory=list)


@dataclass
class Norma:
    secciones: list[Seccion]
    articulos: list[Articulo]
    sueltas: list[str]  # líneas que no se sabe dónde poner (debe estar vacía)


def recortar(lineas: list[Linea]) -> list[Linea]:
    """Desde «TÍTULO PRIMERO» hasta antes de las disposiciones complementarias."""
    limpias = [x for x in lineas if not clasificar.es_adorno(x)]
    primero = next(
        i for i, x in enumerate(limpias)
        if (clasificar.inicio_de_articulo(x) or (0, ""))[0] == 1 and x.texto.startswith("ART.")
    )
    inicio = max(i for i in range(primero) if limpias[i].texto == "TÍTULO PRIMERO")
    fin = next(
        (i for i in range(primero, len(limpias)) if clasificar.es_fin_del_articulado(limpias[i])),
        len(limpias),
    )
    return limpias[inicio:fin]


class _Constructor:
    def __init__(self, conocidas: set[str]):
        self.conocidas = conocidas
        self.secciones: list[Seccion] = []
        self.articulos: list[Articulo] = []
        self.abiertas: dict[str, int] = {}
        self.cuerpo: list[str] = []
        self.sueltas: list[str] = []
        self.actual: Articulo | None = None

    def cerrar_articulo(self) -> None:
        if self.actual is not None:
            self.actual.texto = unir(self.cuerpo, self.conocidas)
        self.actual, self.cuerpo = None, []

    def abrir_seccion(self, nivel: str, rotulo: str) -> None:
        self.cerrar_articulo()
        orden = ["titulo", "capitulo", "subcapitulo"]
        for otro in orden[orden.index(nivel):]:
            self.abiertas.pop(otro, None)
        padre = next((self.abiertas[n] for n in reversed(orden) if n in self.abiertas), None)
        nueva = Seccion(len(self.secciones) + 1, padre, nivel, rotulo)
        self.secciones.append(nueva)
        self.abiertas[nivel] = nueva.id

    def abrir_articulo(self, numero: int, resto: str) -> None:
        self.cerrar_articulo()
        padre = self.secciones[-1].id if self.secciones else None
        self.actual = Articulo(numero, padre)
        self.articulos.append(self.actual)
        self.cuerpo = [resto] if resto else []


def estructurar(lineas: list[Linea]) -> Norma:
    conocidas = vocabulario([x.texto for x in lineas])
    utiles = recortar(lineas)
    c = _Constructor(conocidas)
    i = 0
    while i < len(utiles):
        linea = utiles[i]
        nivel = clasificar.nivel_de_encabezado(linea)
        inicio = clasificar.inicio_de_articulo(linea)
        if nivel:
            nombre: list[str] = []
            while i + 1 < len(utiles) and _es_nombre(utiles[i + 1]):
                i += 1
                nombre.append(utiles[i].texto)
            rotulo = f"{linea.texto} - {unir(nombre, conocidas)}"
            c.abrir_seccion(nivel, rotulo.upper())
        elif inicio and inicio[0] == len(c.articulos) + 1:
            c.abrir_articulo(*inicio)
        elif clasificar.es_inicio_de_nota(linea):
            i = _leer_nota(utiles, i, c)
        elif c.actual is not None:
            c.cuerpo.append(linea.texto)
        else:
            c.sueltas.append(linea.texto)
        i += 1
    c.cerrar_articulo()
    return Norma(c.secciones, c.articulos, c.sueltas)


def _es_nombre(linea: Linea) -> bool:
    return (
        clasificar.es_nombre_de_encabezado(linea)
        and clasificar.nivel_de_encabezado(linea) is None
        and not clasificar.es_fin_del_articulado(linea)
    )


def _abierta(partes: list[str]) -> bool:
    """¿Falta cerrar algún paréntesis?"""
    junto = " ".join(partes)
    return junto.count("(") > junto.count(")")


def _leer_nota(lineas: list[Linea], i: int, c: _Constructor) -> int:
    """La nota puede ocupar varias líneas: se lee hasta cerrar el paréntesis.

    La nota se queda dentro del texto (es parte de la publicación oficial) y
    además se guarda aparte para saber qué decreto modificó el artículo.
    """
    partes = [lineas[i].texto]
    while _abierta(partes) and i + 1 < len(lineas):
        i += 1
        partes.append(lineas[i].texto)
    nota = unir(partes, c.conocidas)
    if c.actual is not None:
        c.actual.notas.append(nota)
        c.cuerpo.append(nota)
    return i
