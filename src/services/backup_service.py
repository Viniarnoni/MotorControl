"""Backup do SQLite (manual na Config e automático ao sair)."""

from __future__ import annotations

import logging
import shutil
from datetime import datetime
from pathlib import Path

from src.core.paths import get_backups_dir, get_database_path

logger = logging.getLogger(__name__)


class BackupServiceError(RuntimeError):
    """Falha ao copiar o banco para a pasta de backups."""


class BackupService:
    @staticmethod
    def gerar_backup(*, etiqueta: str | None = None) -> Path:
        """Copia motorcontrol.db para backups/. Retorna o caminho do arquivo gerado."""
        banco_origem = get_database_path()
        pasta_backup = get_backups_dir()
        pasta_backup.mkdir(parents=True, exist_ok=True)

        if not banco_origem.exists():
            raise BackupServiceError("Arquivo do banco de dados não encontrado.")

        # Manual: HHMM (compatível com docs); auto/saída: segundos para evitar colisão
        if etiqueta:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            nome = f"backup_motorcontrol_{etiqueta}_{timestamp}.db"
        else:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M")
            nome = f"backup_motorcontrol_{timestamp}.db"

        destino = pasta_backup / nome
        shutil.copy2(banco_origem, destino)
        return destino

    @staticmethod
    def backup_ao_sair() -> Path | None:
        """Backup best-effort ao fechar o app; não propaga erro."""
        try:
            caminho = BackupService.gerar_backup(etiqueta="saida")
            logger.info("Backup ao sair: %s", caminho)
            return caminho
        except Exception as ex:
            logger.warning("Backup ao sair falhou: %s", ex)
            return None
