"""Backup do SQLite para pasta backups/."""

from pathlib import Path

import src.services.backup_service as backup_mod
from src.services.backup_service import BackupService, BackupServiceError


def test_gerar_backup_copia_banco(tmp_path, monkeypatch):
    origem = tmp_path / "motorcontrol.db"
    origem.write_bytes(b"sqlite-fake")
    pasta = tmp_path / "backups"

    monkeypatch.setattr(backup_mod, "get_database_path", lambda: origem)
    monkeypatch.setattr(backup_mod, "get_backups_dir", lambda: pasta)

    destino = BackupService.gerar_backup()
    assert destino.exists()
    assert destino.parent == pasta
    assert destino.name.startswith("backup_motorcontrol_")
    assert destino.read_bytes() == b"sqlite-fake"


def test_gerar_backup_com_etiqueta_saida(tmp_path, monkeypatch):
    origem = tmp_path / "motorcontrol.db"
    origem.write_bytes(b"x")
    pasta = tmp_path / "backups"
    monkeypatch.setattr(backup_mod, "get_database_path", lambda: origem)
    monkeypatch.setattr(backup_mod, "get_backups_dir", lambda: pasta)

    destino = BackupService.gerar_backup(etiqueta="saida")
    assert "saida" in destino.name
    assert destino.exists()


def test_gerar_backup_sem_banco_erra(tmp_path, monkeypatch):
    monkeypatch.setattr(
        backup_mod, "get_database_path", lambda: tmp_path / "inexistente.db"
    )
    monkeypatch.setattr(backup_mod, "get_backups_dir", lambda: tmp_path / "backups")
    try:
        BackupService.gerar_backup()
        assert False, "deveria ter levantado BackupServiceError"
    except BackupServiceError:
        pass


def test_backup_ao_sair_nao_propaga(tmp_path, monkeypatch):
    monkeypatch.setattr(
        backup_mod, "get_database_path", lambda: tmp_path / "inexistente.db"
    )
    monkeypatch.setattr(backup_mod, "get_backups_dir", lambda: tmp_path / "backups")
    assert BackupService.backup_ao_sair() is None
