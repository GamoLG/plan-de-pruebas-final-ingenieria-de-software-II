"""Configuración común: base de datos de prueba y usuarios independientes por caso (BUG-07)."""
import os
import sqlite3
import sys
import tempfile

# Base de datos exclusiva para pruebas: no toca tasks.db
os.environ["DB_FILE"] = os.path.join(tempfile.mkdtemp(prefix="pruebas_api_"), "test.db")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient

from src import main

# raise_server_exceptions=False: un error interno se observa como HTTP 500
client = TestClient(main.app, raise_server_exceptions=False)


def crear_usuario(username, password, role):
    """Crea un usuario directamente en la base de datos de prueba."""
    conn = sqlite3.connect(main.DB_FILE)
    conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, main.hash_password(password), role),
    )
    conn.commit()
    conn.close()


@pytest.fixture(autouse=True)
def entorno_limpio():
    """Cada caso empieza sin datos ni bloqueos."""
    main.init_db()
    conn = sqlite3.connect(main.DB_FILE)
    for tabla in ("password_reset_tokens", "tasks", "users"):
        conn.execute(f"DELETE FROM {tabla}")
    conn.commit()
    conn.close()
    main.reset_security_state()
    yield
    main.reset_security_state()


@pytest.fixture
def estudiante_a():
    crear_usuario("estudiante_a", "Password123!", "estudiante")


@pytest.fixture
def estudiante_b():
    crear_usuario("estudiante_b", "Password456!", "estudiante")


@pytest.fixture
def docente_1():
    crear_usuario("docente_1", "DocentePassword123!", "docente")


@pytest.fixture
def admin_1():
    crear_usuario("admin_1", "AdminPassword123!", "administrador")


@pytest.fixture
def correo(monkeypatch):
    """Simula el canal privado: guarda el token entregado a cada usuario."""
    buzon = {}
    monkeypatch.setattr(main, "deliver_reset_token", buzon.__setitem__)
    return buzon
