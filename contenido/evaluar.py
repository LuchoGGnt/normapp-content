"""Mide la búsqueda sobre un paquete, imitando lo que hace la app."""

from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

import numpy as np

from .texto import normalizar_busqueda
from .vectores import PREFIJO_CONSULTA, Modelo

# las mismas palabras que descarta la app
VACIAS = frozenset(
    """a al algo ante con contra cual cuales cuando cuanto cuantos cuanta cuantas de del desde donde el ella
    ellos en entre era es esta estan este esto estos fue ha hace hacer han hay la las le les lo los me mi mis
    muy no nos o para pero por porque que quien quienes se si sin sobre son su sus tambien tengo tiene tienen
    todo un una uno unos unas y ya yo debo debe deben puedo puede pueden hago hacen como cada""".split()
)


def normalizar(texto: str) -> str:
    limpio = re.sub(r"[^a-z0-9\s]", " ", normalizar_busqueda(texto))
    return " ".join(limpio.split())


def terminos(texto: str) -> list[str]:
    utiles = (t for t in normalizar(texto).split() if len(t) > 1 and t not in VACIAS)
    return list(dict.fromkeys(utiles))


def expresion_match(consulta: str, sinonimos: dict[str, list[str]]) -> str | None:
    frase = normalizar(consulta)
    extra: list[str] = []
    for clave, valores in sinonimos.items():
        if clave in frase:
            extra += [t for v in valores for t in terminos(v)]
        if any(v in frase for v in valores):
            extra += terminos(clave)
    palabras = list(dict.fromkeys(terminos(consulta) + extra))
    piezas = [f'"{t[: max(4, len(t) - 4)]}"*' if len(t) >= 5 else f'"{t}"' for t in palabras]
    return " OR ".join(piezas) or None


class Buscador:
    def __init__(self, ruta: Path, modelo: Modelo, sinonimos: dict[str, list[str]]):
        self.db = sqlite3.connect(f"{ruta.resolve().as_uri()}?mode=ro", uri=True)
        self.modelo = modelo
        self.sinonimos = sinonimos
        filas = self.db.execute(
            "SELECT chunk_id, vec_int8, escala FROM chunk_vec ORDER BY chunk_id"
        ).fetchall()
        self.ids = [f[0] for f in filas]
        self.matriz = np.stack(
            [np.frombuffer(f[1], dtype=np.int8).astype(np.float32) * f[2] for f in filas]
        )
        self.articulo_de = dict(self.db.execute(
            "SELECT c.id, a.numero FROM chunk c"
            " JOIN articulo_version v ON v.id = c.articulo_version_id"
            " JOIN articulo a ON a.id = v.articulo_id"
        ))


    def buscar(self, consulta: str, limite: int = 20) -> list[int]:
        """Números de artículo, del mejor al peor (RRF de palabras y significado)."""
        lexico: list[int] = []
        expresion = expresion_match(consulta, self.sinonimos)
        if expresion:
            lexico = [f[0] for f in self.db.execute(
                "SELECT rowid FROM chunk_fts WHERE chunk_fts MATCH ?"
                " ORDER BY bm25(chunk_fts) LIMIT 50", (expresion,))]
        q = self.modelo.vector(consulta, PREFIJO_CONSULTA)
        cercanos = np.argsort(-(self.matriz @ q), kind="stable")[:50]
        puntos: dict[int, float] = {}
        for lista in (lexico, [self.ids[i] for i in cercanos]):
            for posicion, chunk in enumerate(lista, start=1):
                puntos[chunk] = puntos.get(chunk, 0.0) + 1.0 / (60 + posicion)
        orden = sorted(puntos, key=lambda c: -puntos[c])
        return list(dict.fromkeys(int(self.articulo_de[c]) for c in orden))[:limite]


def leer_consultas(ruta: Path) -> list[tuple[str, str, set[int]]]:
    """(grupo, texto, artículos correctos) de `consultas.tsv`."""
    salida = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        campos = linea.split("\t")
        salida.append((campos[1], campos[2], {int(n) for n in campos[3].split(",")}))
    return salida


def acierto_en_5(buscador: Buscador, consultas) -> dict[str, tuple[int, int]]:
    cuenta: dict[str, list[int]] = {}
    for grupo, texto, correctos in consultas:
        aciertos = cuenta.setdefault(grupo, [0, 0])
        aciertos[0] += bool(correctos & set(buscador.buscar(texto)[:5]))
        aciertos[1] += 1
    return {g: (a, n) for g, (a, n) in cuenta.items()}


def main(argumentos: list[str]) -> None:
    paquete, consultas, sinonimos, modelo = (Path(a) for a in argumentos)
    tabla: dict[str, list[str]] = {}
    for linea in sinonimos.read_text(encoding="utf-8").splitlines():
        if linea.strip():
            clave, valores = linea.split("\t")
            tabla[clave] = valores.split("|")
    buscador = Buscador(paquete, Modelo(modelo), tabla)
    total = [0, 0]
    for grupo, (a, n) in acierto_en_5(buscador, leer_consultas(consultas)).items():
        print(f"{grupo:12} {a:5} de {n:5} = {100 * a / n:.1f} %")
        total = [total[0] + a, total[1] + n]
    print(f"{'TOTAL':12} {total[0]:5} de {total[1]:5} = {100 * total[0] / total[1]:.1f} %")


if __name__ == "__main__":
    main(sys.argv[1:])
