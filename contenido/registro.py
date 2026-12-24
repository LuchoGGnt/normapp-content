"""Lo que se encuentra entre versiones: claves de artículos y decretos modificatorios."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .config import NORMA

_DECRETO = re.compile(r"D\.\s*S\.\s*N\s*[°º]?\s*(\d{3}-\d{4}-EM)")


def cargar_claves(ruta: Path) -> dict[str, str]:
    """número de artículo -> clave. Si el archivo no existe, aún no hay ninguna."""
    if not ruta.exists():
        return{}
    return json.loads(ruta.read_text(encoding="utf-8"))


def asignar_claves(
    numeros: list[int], registro: dict[str, str], registrar: bool
) -> dict[str, str]:
    """Devuelve el registro con una clave por número. Las que existen no se tocan."""
    nuevos = [n for n in numeros if str(n) not in registro]
    if nuevos and not registrar:
        raise ValueError(
            f"Artículos sin clave: {nuevos[:10]} ({len(nuevos)}). "
            "Si es correcto, repite con --registrar-claves."
        )
    completo = dict(registro)
    for n in nuevos:
        completo[str(n)] = f"{NORMA}:art-{n}"
    if len(set(completo.values())) != len(completo):
        raise ValueError("Hay claves repetidas en el registro")
    return completo


def guardar_claves(ruta: Path, registro: dict[str, str]) -> None:
    ordenado = dict(sorted(registro.items(), key=lambda par: int(par[0])))
    ruta.write_text(
        json.dumps(ordenado, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


def cargar_decretos(ruta: Path) -> list[dict]:
    return json.loads(ruta.read_text(encoding="utf-8"))["normas"]


def decretos_de(notas: list[str]) -> list[str]:
    """Los decretos citados en las notas, del más antiguo al más nuevo."""
    codigos = {f"DS-{c}" for nota in notas for c in _DECRETO.findall(nota)}
    return sorted(codigos, key=lambda c: (c.split("-")[2], c))
