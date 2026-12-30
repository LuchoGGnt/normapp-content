"""El manifest: la lista de paquetes publicados (formato probado en la PoC-6)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from . import config, firma

FORMATO_FECHA = "%Y-%m-%dT%H:%M:%SZ"


def leer_meta(paquete: Path) -> dict[str, str]:
    db = sqlite3.connect(paquete.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return dict(db.execute("SELECT clave, valor FROM pack_meta"))
    finally:
        db.close()

def entrada(paquete: Path, url: str, clave: Ed25519PrivateKey, key_id: str) -> dict:
    """Lo que el manifest dice de un paquete."""
    meta = leer_meta(paquete)
    sello = json.loads(firma.sello(clave, firma.mensaje_de(paquete), key_id))
    return {
        "pais": meta["pais"].lower(),
        "version": meta["pack_version"],
        "schema_version": int(meta["schema_version"]),
        "embedding_model_id": meta["embedding_model_id"],
        "min_app_version": config.MIN_APP_VERSION,
        "url": url,
        "tamano_bytes": paquete.stat().st_size,
        "sha256": hashlib.sha256(paquete.read_bytes()).hexdigest(),
        "firma": sello["valor"],
        "key_id": key_id,
    }

def construir(paquetes: list[dict], ahora: datetime) -> bytes:
    """Los bytes exactos de `manifest.json`. Se firman tal como salen."""
    vence = ahora + timedelta(days=config.DIAS_DE_VALIDEZ)
    cuerpo = {
        "manifest_version": 1,
        "generado_el": ahora.strftime(FORMATO_FECHA),
        "valido_hasta": vence.strftime(FORMATO_FECHA),
        "paquetes": paquetes,
    }
    return (json.dumps(cuerpo, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
