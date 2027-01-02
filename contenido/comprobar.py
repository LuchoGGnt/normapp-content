"""Comprueba lo publicado como lo hará la app: firma, huella y versión."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from . import config, firma, manifest
from .publicar import REGISTRO

def bajar(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as respuesta:
        return respuesta.read()

def comprobar(base: str, publica: str) -> dict:
    hoja = bajar(f"{base}/manifest.json")
    firma.verificar_sello(bajar(f"{base}/manifest.json.sig"), hoja, publica)
    datos = json.loads(hoja)
    vence = datetime.strptime(datos["valido_hasta"], manifest.FORMATO_FECHA).replace(tzinfo=UTC)
    if vence < datetime.now(UTC):
        raise SystemExit(f"El manifest venció el {datos['valido_hasta']}: renuévalo")
    for ficha in datos["paquetes"]:
        _comprobar_paquete(ficha, publica)
    return datos


def _comprobar_paquete(ficha: dict, publica: str) -> None:
    contenido = bajar(ficha["url"])
    huella = hashlib.sha256(contenido).hexdigest()
    if len(contenido) != ficha["tamano_bytes"] or huella != ficha["sha256"]:
        raise SystemExit("El paquete descargado no coincide con el manifest")
    with tempfile.TemporaryDirectory() as carpeta:
        archivo = Path(carpeta) / "paquete.sqlite"
        archivo.write_bytes(contenido)
        sello = json.dumps({"alg": "ed25519", "valor": ficha["firma"]}).encode()
        firma.verificar_sello(sello, firma.mensaje_de(archivo), publica)
        if manifest.leer_meta(archivo)["pack_version"] != ficha["version"]:
            raise SystemExit("La versión de dentro del paquete no es la del manifest")


def main(argumentos: list[str]) -> None:
    p = argparse.ArgumentParser(prog="contenido.comprobar", description=__doc__)
    p.add_argument("--base", default=config.URL_PUBLICA)
    base = p.parse_args(argumentos).base
    publica = json.loads(REGISTRO.read_text(encoding="utf-8"))[config.KEY_ID]
    for ficha in comprobar(base, publica)["paquetes"]:
        print(f"Correcto: {ficha['pais']} {ficha['version']} ({ficha['tamano_bytes']:,} bytes)")


if __name__ == "__main__":
    main(sys.argv[1:])
