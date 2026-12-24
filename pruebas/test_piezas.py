"""Pruebas de registro, trozos, contexto y firma."""

import pytest
from cryptography.exceptions import InvalidSignature

from contenido import contexto, firma, paquete, registro, trocear, vectores
from contenido.estructura import Seccion


def test_las_claves_existentes_no_cambian():
    claves = registro.asignar_claves([1, 2], {"1": "CLAVE-VIEJA"}, registrar=True)
    assert claves == {"1": "CLAVE-VIEJA", "2": "DS-024-2016-EM:art-2"}


def test_un_articulo_nuevo_exige_permiso():
    with pytest.raises(ValueError, match="sin clave"):
        registro.asignar_claves([1], {}, registrar=False)


def test_ordena_los_decretos_por_anio():
    notas = ["D.S. N° 023-2017-EM art. 1", "D.S. N° 029-2016-EM art. 1"]
    assert registro.decretos_de(notas) == ["DS-029-2016-EM", "DS-023-2017-EM"]


LISTA = "Se debe cumplir lo siguiente: a) Usar casco. b) Usar botas."


def test_los_trozos_reconstruyen_el_articulo():
    trozos = trocear.dividir(LISTA)
    assert [t.etiqueta for t in trozos] == ["preámbulo", "inciso a", "inciso b"]
    assert " ".join(t.texto for t in trozos) == LISTA


def test_una_cita_de_inciso_no_corta():
    texto = "Lista: a) Uno, según el inciso b) del artículo 2. b) Dos."
    trozos = trocear.dividir(texto)
    assert [t.texto for t in trozos][-1] == "b) Dos."
    assert len(trozos) == 3


def test_una_sola_letra_no_es_una_lista():
    assert [t.etiqueta for t in trocear.dividir("Ver esto: a) Algo.")] == ["artículo"]


def test_un_articulo_largo_se_parte_sin_perder_nada():
    texto = " ".join(f"Frase número {i}." for i in range(100))
    trozos = trocear.dividir(texto, maximo=60)
    assert len(trozos) > 1
    assert all(len(t.texto.split(" ")) <= 60 for t in trozos)
    assert " ".join(t.texto for t in trozos) == texto


def test_el_contexto_antepone_capitulo_y_preambulo():
    secciones = {
        1: Seccion(1, None, "titulo", "TÍTULO I - TODO"),
        2: Seccion(2, 1, "capitulo", "CAPÍTULO I - EQUIPOS"),
    }
    trozos = trocear.dividir(LISTA)
    texto = contexto.texto_indexado(trozos[2], trozos, contexto.ruta_de(2, secciones))
    assert texto == "EQUIPOS. Se debe cumplir lo siguiente:. b) Usar botas."


def test_la_nota_no_se_indexa():
    texto = "Usar casco. (Artículo modificado por D.S. N° 034-2023-EM art. 2)"
    assert contexto.sin_notas(texto) == "Usar casco."


def test_lee_los_sinonimos_normalizados_y_sin_repetir(tmp_path):
    archivo = tmp_path / "s.tsv"
    archivo.write_text("Arnés\tcasco|casco\n", encoding="utf-8")
    assert paquete.leer_sinonimos(archivo) == [("arnes", "casco")]


def test_cuantizar_casi_no_cambia_el_vector():
    import numpy as np

    v = np.array([0.5, -0.25, 0.1], dtype=np.float32)
    q, escala = vectores.cuantizar(v)
    assert np.allclose(np.frombuffer(q, dtype=np.int8) * escala, v, atol=escala)


def test_se_firma_la_marca_y_la_huella(tmp_path):
    import hashlib

    archivo = tmp_path / "p.sqlite"
    archivo.write_bytes(b"abc")
    esperado = b"NORMAPP-PACK-V1\x00" + hashlib.sha256(b"abc").digest()
    assert firma.mensaje_de(archivo) == esperado


def test_un_paquete_alterado_no_verifica(tmp_path):
    archivo = tmp_path / "paquete.sqlite"
    archivo.write_bytes(b"contenido original")
    firma.crear_clave(tmp_path / "k.pem")
    clave = firma.cargar_clave(tmp_path / "k.pem")
    sello = firma.firmar(archivo, clave, "prueba")
    firma.verificar(archivo, sello, firma.publica_en_base64(clave))
    archivo.write_bytes(b"contenido alterado")
    with pytest.raises(InvalidSignature):
        firma.verificar(archivo, sello, firma.publica_en_base64(clave))
