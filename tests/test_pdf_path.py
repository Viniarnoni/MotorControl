"""Caminho de saída do PDF e sanitização de nome de arquivo."""

from pathlib import Path

from src.core.paths import get_app_root, get_orcamentos_dir
from src.services.pdf_service import PDFService


def test_orcamentos_dir_ao_lado_do_app():
    pasta = get_orcamentos_dir()
    assert pasta == get_app_root() / "orcamentos_emitidos"
    assert isinstance(pasta, Path)


def test_nome_arquivo_seguro_remove_invalidos():
    assert PDFService._nome_arquivo_seguro('João<>:"/\\|?* Silva') == "João_Silva"
    assert PDFService._nome_arquivo_seguro("  Acme Ltda  ") == "Acme_Ltda"
    assert PDFService._nome_arquivo_seguro("") == "Cliente"
    assert PDFService._nome_arquivo_seguro("   ") == "Cliente"


def test_nome_arquivo_seguro_colapsa_espacos():
    assert PDFService._nome_arquivo_seguro("A   B") == "A_B"
