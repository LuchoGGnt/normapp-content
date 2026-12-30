"""Descarga el PDF oficial y el modelo, y comprueba sus huellas."""

from __future__ import annotations

import shutil
import urllib.request
from pathlib import Path

from . import config, fuente

RAIZ = Path(__file__).resolve().parent.parent


def descargar(url: str, destino: Path, esperada: str) -> None:
    if destino.exists() and fuente.huella(destino) == esperada:
        print(f"Ya está: {destino.name}")
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parcial")
    print(f"Descargando {destino.name}…")

    with urllib.request.urlopen(url, timeout=60) as respuesta, parcial.open("wb") as salida:
        shutil.copyfileobj(respuesta, salida)
    real = fuente.huella(parcial)
    if real != esperada:
        parcial.unlink()
        raise SystemExit(f"{destino.name} no es el esperado.\n   recibido: {real}")
    parcial.replace(destino)


def main() -> None:
    descargar(config.FUENTE_URL, RAIZ / "reglamento.pdf", config.FUENTE_SHA256)
    for ruta, esperada in config.MODELO_ARCHIVOS.items():
        descargar(config.MODELO_URL + ruta, RAIZ / "modelo" / Path(ruta).name, esperada)


if __name__ == "__main__":
    main()
