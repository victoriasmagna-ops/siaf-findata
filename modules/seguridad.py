"""
Módulo de Seguridad y Persistencia (RA1 / RA4).
Gestiona autenticación con bcrypt, cifrado Fernet, integridad SHA-256 y auditoría en SQLite.
"""
import os
import sqlite3
import hashlib
from datetime import datetime
import bcrypt
from cryptography.fernet import Fernet

DB_PATH = os.path.join("database", "siaf.db")
KEY_PATH = os.path.join("database", "secret.key")


def obtener_clave_fernet() -> bytes:
    """Carga o genera una clave simétrica Fernet para cifrar datos sensibles."""
    os.makedirs("database", exist_ok=True)
    if not os.path.exists(KEY_PATH):
        clave = Fernet.generate_key()
        with open(KEY_PATH, "wb") as f:
            f.write(clave)
    with open(KEY_PATH, "rb") as f:
        return f.read()


def cifrar_dato(texto: str) -> str:
    """Cifra un texto sensible (ej. RUT o cuenta bancaria) usando AES-128 (Fernet)."""
    f = Fernet(obtener_clave_fernet())
    return f.encrypt(texto.encode("utf-8")).decode("utf-8")


def descifrar_dato(token: str) -> str:
    """Descifra un dato previamente cifrado con Fernet."""
    f = Fernet(obtener_clave_fernet())
    return f.decrypt(token.encode("utf-8")).decode("utf-8")


def generar_hash_integridad(contenido_bytes: bytes) -> str:
    """Genera una huella digital SHA-256 para garantizar que un archivo no fue alterado."""
    return hashlib.sha256(contenido_bytes).hexdigest()


def inicializar_bd(db_path: str = DB_PATH) -> None:
    """Crea las tablas de usuarios y auditoría en SQLite e inserta un usuario admin por defecto."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL,
            rol TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS auditoria (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            usuario TEXT NOT NULL,
            accion TEXT NOT NULL,
            detalle TEXT
        )
    """)

    # Usuario inicial seguro: admin / FinanData2026!
    cursor.execute("SELECT id FROM usuarios WHERE username = ?", ("admin",))
    if not cursor.fetchone():
        pw_hash = bcrypt.hashpw("FinanData2026!".encode("utf-8"), bcrypt.gensalt())
        cursor.execute(
            "INSERT INTO usuarios (username, password_hash, rol) VALUES (?, ?, ?)",
            ("admin", pw_hash, "Analista Senior"),
        )

    conn.commit()
    conn.close()


def autenticar_usuario(username: str, password: str, db_path: str = DB_PATH) -> tuple[bool, str]:
    """Verifica credenciales usando bcrypt. Retorna (exito, rol)."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash, rol FROM usuarios WHERE username = ?", (username,))
    fila = cursor.fetchone()
    conn.close()

    if fila and bcrypt.checkpw(password.encode("utf-8"), fila[0]):
        registrar_auditoria(username, "LOGIN_EXITOSO", "Acceso autorizado al SIAF", db_path)
        return True, fila[1]

    registrar_auditoria(username, "LOGIN_FALLIDO", "Credenciales incorrectas", db_path)
    return False, ""


def registrar_auditoria(usuario: str, accion: str, detalle: str, db_path: str = DB_PATH) -> None:
    """Registra eventos críticos en SQLite para trazabilidad (RA4)."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO auditoria (fecha, usuario, accion, detalle) VALUES (?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), usuario, accion, detalle),
    )
    conn.commit()
    conn.close()
    
