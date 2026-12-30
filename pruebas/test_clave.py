"""El programa no inventa claves por su cuenta."""

import pytest

from contenido import __main__ as programa


def test_sin_clave_se_detiene_antes_de_leer_el_pdf(tmp_path):
    with pytest.raises(SystemExit, match="No hay clave"):
        programa.main(["no-existe.pdf", "--clave", str(tmp_path / "k.pem")])


def test_sin_firmar_no_pide_clave(tmp_path):
    # Pasa el control de la clave y falla después, al no hallar el PDF.
    with pytest.raises(FileNotFoundError):
        programa.main(["no-existe.pdf", "--sin-firmar", "--clave", str(tmp_path / "k.pem")])

def test_la_clave_solo_se_crea_si_se_pide(tmp_path):
    paquete = tmp_path / "paquete.sqlite"
    paquete.write_bytes(b"abc")
    with pytest.raises(FileNotFoundError):
        programa._firmar(paquete, tmp_path / "k.pem", crear=False)
    assert not (tmp_path / "k.pem").exists()
    programa._firmar(paquete, tmp_path / "k.pem", crear=True)
    assert (tmp_path / "paquete.firma.json").exists()


def test_sin_firmar_borra_la_firma_vieja(tmp_path):
    vieja = tmp_path / "paquete.firma.json"
    vieja.write_text("{}", encoding="utf-8")
    opciones = programa.leer_opciones(["x.pdf", "--sin-firmar"])
    programa._sellar(tmp_path / "paquete.sqlite", opciones)
    assert not vieja.exists()
