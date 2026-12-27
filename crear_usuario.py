"""Crea un docente o administrador desde el servidor.

Uso: python crear_usuario.py <usuario> <docente|administrador>
"""
import getpass
import sqlite3
import sys

from src.main import DB_FILE, UserRegisterSchema, hash_password, init_db


def main():
    if len(sys.argv) != 3 or sys.argv[2] not in ("docente", "administrador"):
        sys.exit(__doc__)
    clave = getpass.getpass("Contraseña: ")
    try:
        datos = UserRegisterSchema(username=sys.argv[1], password=clave, role=sys.argv[2])
    except ValueError:
        sys.exit("Datos inválidos: usuario de 3 a 50 caracteres; contraseña de 8 a 72 con "
                 "mayúscula, número y carácter especial.")
    init_db()
    conn = sqlite3.connect(DB_FILE)
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (datos.username, hash_password(datos.password), datos.role.value),
        )
        conn.commit()
        print(f"Usuario {datos.username} creado con rol {datos.role.value}")
    except sqlite3.IntegrityError:
        sys.exit("El nombre de usuario ya está registrado")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
