"""Configuración del motor de base de datos SQLite en modo WAL."""

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings


engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False, "timeout": 15},
)


@event.listens_for(engine, "connect")
def configurar_sqlite_pragma(dbapi_connection, connection_record):
    """Activa modo WAL, claves foráneas y timeout de espera en cada conexión."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA synchronous=NORMAL;")
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.execute("PRAGMA busy_timeout=10000;")
    cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Clase base declarativa para todos los modelos ORM."""
    pass


def inicializar_bd(target_engine: Engine | None = None) -> None:
    """Crea las tablas y asegura índices añadidos sobre esquemas existentes."""
    motor = target_engine or engine
    Base.metadata.create_all(bind=motor)
    with motor.begin() as conn:
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_notificaciones_creada_en "
                "ON notificaciones (creada_en)"
            )
        )


def obtener_sesion():
    """Generador de sesiones para inyección de dependencias de FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
