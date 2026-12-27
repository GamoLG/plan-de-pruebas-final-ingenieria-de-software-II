"""Verificación de los defectos BUG-01 a BUG-06 (casos EX-01 a EX-06 del plan)."""
from conftest import client


def sesion_a():
    r = client.post("/auth/login", json={"username": "estudiante_a", "password": "Password123!"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_ex01_registro_publico_no_otorga_roles():
    """BUG-01: el registro público solo crea estudiantes."""
    for rol in ("administrador", "docente"):
        datos = {"username": f"intruso_{rol}", "password": "Password123!", "role": rol}
        assert client.post("/auth/register", json=datos).status_code == 403
        datos.pop("role")
        assert client.post("/auth/login", json=datos).status_code == 401


def test_ex02_token_de_restablecimiento_no_se_expone(estudiante_a, correo):
    """BUG-02: la respuesta es igual exista o no la cuenta y no contiene el token."""
    existe = client.post("/auth/forgot-password", json={"username": "estudiante_a"})
    no_existe = client.post("/auth/forgot-password", json={"username": "usuario_fantasma"})
    assert existe.status_code == no_existe.status_code == 200
    assert existe.json() == no_existe.json()
    assert correo["estudiante_a"] not in existe.text


def test_ex03_titulo_solo_espacios(estudiante_a):
    """BUG-04: un título con solo espacios se rechaza con 422."""
    h = sesion_a()
    assert client.post("/tasks", json={"title": "   "}, headers=h).status_code == 422
    task_id = client.post("/tasks", json={"title": "Tarea válida"}, headers=h).json()["task_id"]
    assert client.put(f"/tasks/{task_id}", json={"title": "   "}, headers=h).status_code == 422


def test_ex04_contrasena_mayor_a_72_bytes(estudiante_a, correo):
    """BUG-03: más de 72 bytes se rechaza sin error interno."""
    def registrar(usuario, largo):
        clave = "Aa1!" + "x" * (largo - 4)
        return client.post("/auth/register", json={"username": usuario, "password": clave}).status_code

    assert registrar("limite_72", 72) == 201
    assert registrar("limite_73", 73) == 422
    assert registrar("limite_128", 128) == 422

    clave_larga = "Aa1!" + "x" * 96
    r = client.post("/auth/login", json={"username": "estudiante_a", "password": clave_larga})
    assert r.status_code == 401

    client.post("/auth/forgot-password", json={"username": "estudiante_a"})
    r = client.post("/auth/reset-password", json={"token": correo["estudiante_a"], "new_password": clave_larga})
    assert r.status_code == 422


def test_ex05_id_fuera_de_rango(estudiante_a):
    """BUG-05: un ID mayor al que admite SQLite se rechaza con 422."""
    h = sesion_a()
    url = "/tasks/99999999999999999999"
    assert client.get(url, headers=h).status_code == 422
    assert client.put(url, json={"title": "Prueba"}, headers=h).status_code == 422
    assert client.delete(url, headers=h).status_code == 422


def test_ex06_cors_solo_origenes_autorizados(estudiante_a):
    """BUG-06: solo se autorizan los orígenes configurados."""
    h = sesion_a()
    malo = client.get("/tasks", headers={**h, "Origin": "http://malo.example"})
    assert "access-control-allow-origin" not in malo.headers
    bueno = client.get("/tasks", headers={**h, "Origin": "http://127.0.0.1:8000"})
    assert bueno.headers["access-control-allow-origin"] == "http://127.0.0.1:8000"
