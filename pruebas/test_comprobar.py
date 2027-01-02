"""Comprobar lo publicado, con un sitio de mentira en una carpeta. Sin internet."""

import json

import pytest
from cryptography.exceptions import InvalidSignature
from muestras_al import clave_de_prueba, paquete_de_prueba

from contenido import comprobar, config, firma, publicar


@pytest.fixture
def sitio(tmp_path, monkeypatch):
    _, publica = clave_de_prueba(tmp_path)
    registro = tmp_path / "publicas.json"
    registro.write_text(json.dumps({config.KEY_ID: publica}), encoding="utf-8")
    paquete = paquete_de_prueba(tmp_path)
    monkeypatch.setattr(config, "URL_PAQUETE", paquete.as_uri())
    destino = tmp_path / "sitio"
    opciones = ["--paquete", str(paquete), "--clave", str(tmp_path / "k.pem")]
    publicar.main([*opciones, "--sitio", str(destino)], registro)
    return destino.as_uri(), publica, paquete


def test_lo_publicado_pasa(sitio):
    base, publica, _ = sitio
    assert comprobar.comprobar(base, publica)["paquetes"][0]["pais"] == "pe"


def test_un_paquete_cambiado_no_pasa(sitio):
    base, publica, paquete = sitio
    paquete.write_bytes(paquete.read_bytes() + b"x")
    with pytest.raises(SystemExit, match="no coincide"):
        comprobar.comprobar(base, publica)


def test_una_hoja_cambiada_no_pasa(sitio, tmp_path):
    base, publica, _ = sitio
    hoja = tmp_path / "sitio" / "manifest.json"
    hoja.write_bytes(hoja.read_bytes().replace(b'"pe"', b'"cl"'))
    with pytest.raises(InvalidSignature):
        comprobar.comprobar(base, publica)


def test_una_hoja_vencida_no_pasa(tmp_path, monkeypatch, request):
    monkeypatch.setattr(config, "DIAS_DE_VALIDEZ", -1)
    base, publica, _ = request.getfixturevalue("sitio")
    with pytest.raises(SystemExit, match="venció"):
        comprobar.comprobar(base, publica)


def rehacer_hoja(carpeta, cambio):
    """Cambia la ficha y vuelve a firmar la hoja, como haría quien tuviera la clave."""
    hoja = carpeta / "sitio" / "manifest.json"
    datos = json.loads(hoja.read_bytes())
    datos["paquetes"][0].update(cambio)
    hoja.write_bytes(json.dumps(datos).encode())
    clave = firma.cargar_clave(carpeta / "k.pem")
    sello = firma.sello(clave, hoja.read_bytes(), "x")
    hoja.with_name("manifest.json.sig").write_bytes(sello)


def test_una_firma_de_paquete_falsa_no_pasa(sitio, tmp_path):
    rehacer_hoja(tmp_path, {"firma": "A" * 86 + "=="})
    with pytest.raises(InvalidSignature):
        comprobar.comprobar(sitio[0], sitio[1])


def test_una_version_distinta_a_la_de_dentro_no_pasa(sitio, tmp_path):
    rehacer_hoja(tmp_path, {"version": "9.9.9"})
    with pytest.raises(SystemExit, match="de dentro"):
        comprobar.comprobar(sitio[0], sitio[1])
