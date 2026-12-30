"""Firma el paquete y prepara lo que se publica. No descarga ni sube nada."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from . import config, firma, manifest

RAIZ = Path(__file__).resolve().parent.parent
REGISTRO = RAIZ / "datos" / "claves-publicas.json"

def leer_opciones(argumentos: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="contenido.publicar", description=__doc__)
    p.add_argument("--paquete", type=Path, default=RAIZ / "salida" / "paquete.sqlite")
    p.add_argument("--clave", type=Path, help="si falta, se usa la variable CLAVE_DE_FIRMA")
    p.add_argument("--sitio", type=Path, default=RAIZ / "sitio")
    p.add_argument("--ya-publicado", action="store_true", help="exige su firma anterior")
    return p.parse_args(argumentos)


def cargar_clave(ruta: Path | None):
    pem = ruta.read_bytes() if ruta else os.environ.get("CLAVE_DE_FIRMA", "").encode()
    if not pem.strip():
        raise SystemExit("Falta la clave: usa --clave o la variable CLAVE_DE_FIRMA")
    return firma.clave_desde_pem(pem)

def comprobar_clave(clave, registro: Path) -> str:
    publica = firma.publica_en_base64(clave)
    esperada = json.loads(registro.read_text(encoding="utf-8")).get(config.KEY_ID)
    if publica != esperada:
        raise SystemExit(f"Esta clave no es la registrada como «{config.KEY_ID}» en {registro.name}")
    return publica


def escribir_sitio(sitio: Path, paquete: Path, clave, publica: str, ahora: datetime) -> None:
    ficha = manifest.entrada(paquete, config.URL_PAQUETE, clave, config.KEY_ID)
    hoja = manifest.construir([ficha], ahora)
    sello = firma.sello(clave, hoja, config.KEY_ID)
    firma.verificar_sello(sello, hoja, publica)
    sitio.mkdir(parents=True, exist_ok=True)
    (sitio / "manifest.json").write_bytes(hoja)
    (sitio / "manifest.json.sig").write_bytes(sello)

def main(argumentos: list[str], registro: Path = REGISTRO) -> None:
    opciones = leer_opciones(argumentos)
    clave = cargar_clave(opciones.clave)
    publica = comprobar_clave(clave, registro)
    version = manifest.leer_meta(opciones.paquete)["pack_version"]
    if version != config.PACK_VERSION:
        raise SystemExit(f"El paquete es {version} y config dice {config.PACK_VERSION}")
    if opciones.ya_publicado:
        firma.verificar(opciones.paquete, opciones.paquete.with_suffix(".firma.json"), publica)
    sello = firma.firmar(opciones.paquete, clave, config.KEY_ID)
    firma.verificar(opciones.paquete, sello, publica)
    escribir_sitio(opciones.sitio, opciones.paquete, clave, publica, datetime.now(UTC))
    print(f"Listo: {version} firmado; manifest en {opciones.sitio}")


if __name__ == "__main__":
    main(sys.argv[1:])
