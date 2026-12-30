"""El programa completo: del PDF al paquete firmado."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import config, estructura, firma, fuente, paquete, registro, validar
from .vectores import Modelo

RAIZ = Path(__file__).resolve().parent.parent


def leer_opciones(argumentos: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="contenido", description=__doc__)
    p.add_argument("pdf", type=Path, help="el PDF oficial")
    p.add_argument("--modelo", type=Path, default=RAIZ / "modelo")
    p.add_argument("--salida", type=Path, default=RAIZ / "salida")
    p.add_argument("--clave", type=Path, default=RAIZ / "claves" / "desarrollo.pem")
    p.add_argument("--registrar-claves", action="store_true")
    p.add_argument("--crear-clave", action="store_true", help="clave de PRUEBA nueva")
    p.add_argument("--sin-firmar", action="store_true", help="la firma va en otro paso")
    return p.parse_args(argumentos)



def leer_norma(pdf: Path, decretos: list[dict]) -> estructura.Norma:
    print("Comprobando el PDF…")
    fuente.comprobar_fuente(pdf, config.FUENTE_SHA256)
    print("Leyendo el PDF (tarda un par de minutos)…")
    norma = estructura.estructurar(fuente.leer_lineas(pdf))
    conocidos = {d["codigo"] for d in decretos}
    hallados = validar.problemas(norma, config.ULTIMO_ARTICULO, conocidos)
    if hallados:
        raise SystemExit("No se genera el paquete:\n- " + "\n- ".join(hallados))
    print(f"{len(norma.articulos)} artículos y {len(norma.secciones)} secciones.")
    return norma


def comprobar_clave(opciones: argparse.Namespace) -> None:
    """Se detiene antes de empezar si no habrá con qué firmar."""
    if opciones.sin_firmar or opciones.crear_clave or opciones.clave.exists():
        return
    raise SystemExit(f"No hay clave en {opciones.clave}. Para una de PRUEBA: --crear-clave")


def main(argumentos: list[str]) -> None:
    opciones = leer_opciones(argumentos)
    comprobar_clave(opciones)

    datos = RAIZ / "datos"
    decretos = registro.cargar_decretos(datos / "modificatorias.json")
    norma = leer_norma(opciones.pdf, decretos)

    ruta_claves = datos / "claves-de-articulos.json"
    claves = registro.asignar_claves(
        [a.numero for a in norma.articulos],
        registro.cargar_claves(ruta_claves),
        opciones.registrar_claves,
    )
    registro.guardar_claves(ruta_claves, claves)

    print("Calculando vectores y escribiendo el paquete…")
    destino = opciones.salida / "paquete.sqlite"
    sinonimos = paquete.leer_sinonimos(datos / "sinonimos.tsv")
    trozos = paquete.construir(
        destino, norma, claves, decretos, sinonimos, Modelo(opciones.modelo)
    )
    print(f"{destino}: {trozos} trozos, {destino.stat().st_size:,} bytes")
    _sellar(destino, opciones)



def _sellar(destino: Path, opciones: argparse.Namespace) -> None:
    if opciones.sin_firmar:
        destino.with_suffix(".firma.json").unlink(missing_ok=True)
        print("Sin firmar: la firma la pone la publicación.")
    else:
        _firmar(destino, opciones.clave, opciones.crear_clave)


def _firmar(destino: Path, ruta_clave: Path, crear: bool) -> None:
    if crear and not ruta_clave.exists():
        firma.crear_clave(ruta_clave)
        print(f"Clave de DESARROLLO creada en {ruta_clave}")
    clave = firma.cargar_clave(ruta_clave)
    archivo = firma.firmar(destino, clave, config.KEY_ID)



if __name__ == "__main__":
    main(sys.argv[1:])
