from database_pg import obtener_productos_pg
from usuarios_pg import obtener_usuario_por_nombre
from seguridad import verificar_password

# PRUEBA DE PRODUCTOS
try:
    productos = obtener_productos_pg()

    print("Productos registrados en PostgreSQL:")

    for producto in productos:
        print(producto)

except Exception as error:
    print("Error al consultar los productos:")
    print(error)


# PRUEBA DE USUARIOS
print("\nPrueba de consulta de usuarios:")

try:
    usuario = obtener_usuario_por_nombre("admin_prueba")

    if usuario:
        print("Usuario encontrado:")
        print("¿Contraseña correcta?:", verificar_password(
            "AdminDemo#2026",
            usuario["password_hash"]
        ))
    else:
        print("No se encontró el usuario.")

except Exception as error:
    print("Error al consultar el usuario:")
    print(error)