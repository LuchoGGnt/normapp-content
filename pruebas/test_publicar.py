"""Publicar: firma, comprueba y deja la carpeta del sitio."""

import json

import pytest
from cryptography.exceptions import InvalidSignature
from muestras_al import clave_de_prueba, paquete_de_prueba

from contenido import config, firma, publicar


@pytest.fixture
def caso(tmp_path):
    _, publica = clave_de_prueba(tmp_path)
    registro = tmp_path / "publicas.json"
    registro.write_text(json.dumps({config.KEY_ID: publica}), encoding="utf-8")
    paquete = paquete_de_prueba(tmp_path)
    opciones = ["--paquete", str(paquete), "--sitio", str(tmp_path / "sitio")]
    return tmp_path, publica, registro, opciones

def test_deja_la_hoja_firmada(caso):
    carpeta, publica, registro, opciones = caso
    publicar.main([*opciones, "--clave", str(carpeta / "k.pem")], registro)
    hoja = (carpeta / "sitio" / "manifest.json").read_bytes()
    sello = (carpeta / "sitio" / "manifest.json.sig").read_bytes()
    firma.verificar_sello(sello, hoja, publica)
    assert json.loads(hoja)["paquetes"][0]["url"] == config.URL_PAQUETE


def test_lee_la_clave_de_la_variable(caso, monkeypatch):
    carpeta, _, registro, opciones = caso
    monkeypatch.setenv("CLAVE_DE_FIRMA", (carpeta / "k.pem").read_text())
    publicar.main(opciones, registro)
    assert (carpeta / "paquete.firma.json").exists()

def test_sin_clave_se_niega(caso, monkeypatch):
    monkeypatch.delenv("CLAVE_DE_FIRMA", raising=False)
    with pytest.raises(SystemExit, match="Falta la clave"):
        publicar.main(caso[3], caso[2])


def test_con_otra_clave_se_niega(caso):
    carpeta, _, registro, opciones = caso
    clave_de_prueba(carpeta, "otra.pem")
    with pytest.raises(SystemExit, match="no es la registrada"):
        publicar.main([*opciones, "--clave", str(carpeta / "otra.pem")], registro)


def test_con_otra_version_se_niega(caso):
    carpeta, _, registro, opciones = caso
    (carpeta / "paquete.sqlite").unlink()
    paquete_de_prueba(carpeta, "9.9.9")
    with pytest.raises(SystemExit, match="config dice"):
        publicar.main([*opciones, "--clave", str(carpeta / "k.pem")], registro)


def test_al_renovar_rechaza_un_paquete_cambiado(caso):
    carpeta, _, registro, opciones = caso
    argumentos = [*opciones, "--clave", str(carpeta / "k.pem")]
    publicar.main(argumentos, registro)
    with (carpeta / "paquete.sqlite").open("ab") as archivo:
        archivo.write(b"x")
    with pytest.raises(InvalidSignature):
        publicar.main([*argumentos, "--ya-publicado"], registro)
