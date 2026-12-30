"""El manifest describe el paquete y queda firmado."""

import hashlib
import json
from datetime import UTC, datetime

import pytest
from cryptography.exceptions import InvalidSignature
from muestras_al import clave_de_prueba, paquete_de_prueba

from contenido import config, firma, manifest


def test_la_ficha_sale_del_paquete(tmp_path):
    paquete = paquete_de_prueba(tmp_path)
    clave, _ = clave_de_prueba(tmp_path)
    ficha = manifest.entrada(paquete, "https://x/p.sqlite", clave, "k")
    assert (ficha["pais"], ficha["version"], ficha["schema_version"]) == ("pe", config.PACK_VERSION, 2)
    assert ficha["tamano_bytes"] == paquete.stat().st_size
    assert ficha["sha256"] == hashlib.sha256(paquete.read_bytes()).hexdigest()

def test_la_firma_de_la_ficha_es_la_del_paquete(tmp_path):
    paquete = paquete_de_prueba(tmp_path)
    clave, _ = clave_de_prueba(tmp_path)
    ficha = manifest.entrada(paquete, "https://x/p.sqlite", clave, "k")
    archivo = firma.firmar(paquete, clave, "k")
    assert json.loads(archivo.read_bytes())["valor"] == ficha["firma"]


def test_vence_a_los_180_dias():
    hoja = json.loads(manifest.construir([], datetime(2027, 1, 1, tzinfo=UTC)))
    assert hoja["generado_el"] == "2027-01-01T00:00:00Z"
    assert hoja["valido_hasta"] == "2027-06-30T00:00:00Z"


def test_una_hoja_alterada_no_verifica(tmp_path):
    clave, publica = clave_de_prueba(tmp_path)
    sello = firma.sello(clave, b"hoja", "k")
    firma.verificar_sello(sello, b"hoja", publica)
    with pytest.raises(InvalidSignature):
        firma.verificar_sello(sello, b"Hoja", publica)
