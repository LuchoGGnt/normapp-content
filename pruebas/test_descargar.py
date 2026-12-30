"""Descargar: solo se acepta el archivo con la huella esperada. Sin internet."""

import hashlib

import pytest

from contenido import descargar

HUELLA = hashlib.sha256(b"bueno").hexdigest()


def test_acepta_el_archivo_correcto(tmp_path):
    (tmp_path / "origen").write_bytes(b"bueno")
    descargar.descargar((tmp_path / "origen").as_uri(), tmp_path / "copia", HUELLA)
    assert (tmp_path / "copia").read_bytes() == b"bueno"


def test_rechaza_y_no_deja_restos(tmp_path):
    (tmp_path / "origen").write_bytes(b"cambiado")
    with pytest.raises(SystemExit, match="no es el esperado"):
        descargar.descargar((tmp_path / "origen").as_uri(), tmp_path / "copia", HUELLA)
    assert [p.name for p in tmp_path.iterdir()] == ["origen"]


def test_no_descarga_dos_veces(tmp_path):
    (tmp_path / "copia").write_bytes(b"bueno")
    descargar.descargar((tmp_path / "no-existe").as_uri(), tmp_path / "copia", HUELLA)
