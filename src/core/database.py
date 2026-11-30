from sqlalchemy import event
from sqlmodel import SQLModel, create_engine, Session
from src.models.entities import Cliente, Motor
from src.core.paths import get_database_path

DATABASE_PATH = get_database_path()
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

# engine com eco desativado para produção, mas configurado para SQLite standalone
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def _configurar_sqlite(dbapi_connection, connection_record):
    """WAL + foreign_keys em toda conexão SQLite."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def init_db():
    """Cria o banco de dados e as tabelas automaticamente se não existirem."""
    SQLModel.metadata.create_all(engine)
    from src.migration import migrate_db
    migrate_db()

def get_session():
    """Gera uma nova sessão de banco de dados para operações."""
    return Session(engine)
