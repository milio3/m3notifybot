"""Fixtures y configuración aislada en memoria para la suite de pruebas."""

import os

os.environ["TELEGRAM_BOT_TOKEN"] = "123456:token-falso-para-tests"
os.environ["TELEGRAM_CHAT_ID"] = "123456789"
os.environ["NOTIFICATION_API_KEY"] = "clave-test"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import (
    Base,
    configurar_sqlite_pragma,
    inicializar_bd,
    obtener_sesion,
)
from app.main import app

test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
event.listen(test_engine, "connect", configurar_sqlite_pragma)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture
def db_session():
    """Inicializa el esquema en memoria por cada test y lo limpia al finalizar."""
    inicializar_bd(test_engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client(db_session):
    """Cliente HTTP de prueba con dependencia de BD aislada en memoria."""

    def _override_obtener_sesion():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[obtener_sesion] = _override_obtener_sesion
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
