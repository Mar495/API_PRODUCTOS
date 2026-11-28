from pwdlib import PasswordHash

# Configuración para proteger las contraseñas
password_hash = PasswordHash.recommended()


def encriptar_password(password: str) -> str:
    """Genera un hash seguro de la contraseña."""
    return password_hash.hash(password)


def verificar_password(password: str, password_hash_guardado: str) -> bool:
    """Comprueba si la contraseña coincide con el hash guardado."""
    return password_hash.verify(password, password_hash_guardado)