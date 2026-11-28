import os
from datetime import date, datetime, timedelta, timezone
from typing import Literal

import jwt

from fastapi import (
    FastAPI,
    HTTPException,
    Response,
    Depends,
    Query,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)
from pydantic import BaseModel, Field

from ventas_pg import (
    registrar_venta,
    obtener_ventas,
    obtener_detalle_venta,
    archivar_venta,
    reactivar_venta,
    obtener_comprobante_venta,
)

from usuarios_pg import (
    obtener_usuario_por_nombre,
    obtener_usuarios_pg,
    obtener_usuario_por_id_pg,
    crear_usuario_pg,
    actualizar_usuario_pg,
    cambiar_estado_usuario_pg,
    cambiar_password_usuario_pg,
    contar_administradores_activos,
    obtener_rol_por_id_pg,
)

from seguridad import verificar_password

from inventario_pg import (
    registrar_movimiento,
    obtener_movimientos,
    obtener_movimientos_producto,
)

from database import (
    crear_tabla,
    cargar_datos_iniciales,
    actualizar_tabla,
    obtener_productos,
    obtener_producto_por_id,
    insertar_producto,
    actualizar_producto,
    desactivar_producto,
)

from models import (
    ProductoCreate,
    ProductoPostgresCreate,
    LoginRequest,
)

from database_pg import (
    obtener_productos_pg,
    obtener_producto_pg,
    insertar_producto_pg,
    actualizar_producto_pg,
    desactivar_producto_pg,
    reactivar_producto_pg,
)

from categorias_pg import (
    obtener_categorias_pg,
    obtener_categoria_pg,
    insertar_categoria_pg,
    actualizar_categoria_pg,
    desactivar_categoria_pg,
)

from clientes_pg import (
    obtener_clientes_pg,
    crear_cliente_pg,
)

from dashboard_pg import obtener_resumen_dashboard_pg



# ==================================================
# CONFIGURACIÓN GENERAL
# ==================================================

app = FastAPI(
    title="API Droguería Cristo Rey",
    version="1.0.0",
    description="API para la gestión de productos, categorías e inventario."
)


# ==================================================
# CONFIGURACIÓN JWT
# ==================================================

ALGORITMO = "HS256"
TIEMPO_TOKEN_MINUTOS = 60

ENTORNO = os.getenv("ENVIRONMENT", "development")

CLAVE_SECRETA = os.getenv(
    "JWT_SECRET_KEY",
    "clave_temporal_solo_para_desarrollo_2026"
)

if ENTORNO.lower() == "production":
    if not os.getenv("JWT_SECRET_KEY"):
        raise RuntimeError(
            "Debes configurar JWT_SECRET_KEY en el entorno de producción."
        )

oauth2_scheme = HTTPBearer()


def crear_token_acceso(datos: dict):
    datos_token = datos.copy()

    expiracion = datetime.now(timezone.utc) + timedelta(
        minutes=TIEMPO_TOKEN_MINUTOS
    )

    datos_token.update({"exp": expiracion})

    return jwt.encode(
        datos_token,
        CLAVE_SECRETA,
        algorithm=ALGORITMO
    )


# ==================================================
# AUTENTICACIÓN Y AUTORIZACIÓN
# ==================================================

def obtener_usuario_actual(
    credenciales: HTTPAuthorizationCredentials = Depends(oauth2_scheme)
):
    token = credenciales.credentials

    try:
        payload = jwt.decode(
            token,
            CLAVE_SECRETA,
            algorithms=[ALGORITMO]
        )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Token inválido o expirado"
        )

    nombre_usuario = payload.get("sub")
    rol_token = payload.get("rol")

    if not nombre_usuario or not rol_token:
        raise HTTPException(
            status_code=401,
            detail="Token inválido"
        )

    usuario = obtener_usuario_por_nombre(nombre_usuario)

    if usuario is None or not usuario["activo"]:
        raise HTTPException(
            status_code=401,
            detail="Usuario no autorizado"
        )

    if not usuario["rol_activo"] or usuario["rol"] != rol_token:
        raise HTTPException(
            status_code=401,
            detail="Rol no autorizado"
        )

    return usuario


def verificar_administrador(
    usuario: dict = Depends(obtener_usuario_actual)
):
    if usuario["rol"] != "Administrador":
        raise HTTPException(
            status_code=403,
            detail="No tienes permisos para realizar esta operación"
        )

    return usuario


# ==================================================
# MODELOS DE SOLICITUD
# ==================================================

class MovimientoInventarioRequest(BaseModel):
    id_producto: int
    tipo: Literal["ENTRADA", "SALIDA", "AJUSTE"]
    cantidad: int = Field(gt=0)
    motivo: str | None = None


class CategoriaRequest(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    descripcion: str | None = None

class ClienteCreateRequest(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    documento: str | None = Field(default=None, max_length=30)
    telefono: str | None = Field(default=None, max_length=30)
    correo: str | None = Field(default=None, max_length=100)
    direccion: str | None = Field(default=None, max_length=200)

class ProductoVentaRequest(BaseModel):
    id_producto: int
    cantidad: int


class VentaCreateRequest(BaseModel):
    id_cliente: int
    productos: list[ProductoVentaRequest]
    forma_pago: str = "CONTADO"
    medio_pago: str = "EFECTIVO"
    dinero_recibido: float | None = None


# ==================================================
# MODELOS PARA GESTIÓN DE USUARIOS
# ==================================================

class UsuarioCreateRequest(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    usuario: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)
    id_rol: int = Field(gt=0)


class UsuarioUpdateRequest(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    usuario: str = Field(min_length=3, max_length=50)
    id_rol: int = Field(gt=0)


class UsuarioEstadoRequest(BaseModel):
    activo: bool


class UsuarioPasswordRequest(BaseModel):
    nueva_password: str = Field(min_length=8, max_length=128)

# ==================================================
# CONFIGURACIÓN CORS
# ==================================================

origenes_cors = os.getenv(
    "CORS_ORIGINS",
    "*"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origen.strip() for origen in origenes_cors],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================================================
# INICIALIZACIÓN DE SQLITE ANTERIOR
# ==================================================

crear_tabla()
cargar_datos_iniciales()
actualizar_tabla()


# ==================================================
# INICIO DE SESIÓN
# ==================================================

@app.post("/api/login")
def iniciar_sesion(datos: LoginRequest):

    usuario = obtener_usuario_por_nombre(datos.usuario)

    if usuario is None:
        raise HTTPException(
            status_code=401,
            detail="Usuario o contraseña incorrectos"
        )

    if not usuario["activo"]:
        raise HTTPException(
            status_code=403,
            detail="El usuario se encuentra inactivo"
        )

    if not usuario["rol_activo"]:
        raise HTTPException(
            status_code=403,
            detail="El rol asignado al usuario se encuentra inactivo"
        )

    if not verificar_password(
        datos.password,
        usuario["password_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Usuario o contraseña incorrectos"
        )

    token = crear_token_acceso({
        "sub": usuario["usuario"],
        "rol": usuario["rol"]
    })

    return {
        "mensaje": "Inicio de sesión exitoso",
        "access_token": token,
        "token_type": "bearer",
        "usuario": usuario["usuario"],
        "nombre": usuario["nombre"],
        "rol": usuario["rol"]
    }


# ==================================================
# PRODUCTOS EN POSTGRESQL
# ==================================================

@app.get("/api/pg/productos")
def listar_productos_postgres():
    return obtener_productos_pg()


@app.get("/api/pg/productos/{id_producto}")
def consultar_producto_postgres(id_producto: int):

    producto = obtener_producto_pg(id_producto)

    if producto is None:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado en PostgreSQL"
        )

    return producto


@app.post("/api/pg/productos", status_code=201)
def crear_producto_postgres(
    producto: ProductoPostgresCreate,
    usuario: dict = Depends(verificar_administrador)
):
    return insertar_producto_pg(
        producto.nombre,
        producto.descripcion,
        producto.precio,
        producto.stock,
        producto.id_categoria,
        producto.codigo_barras,
    )


@app.put("/api/pg/productos/{id_producto}")
def modificar_producto_postgres(
    id_producto: int,
    producto: ProductoPostgresCreate,
    usuario: dict = Depends(verificar_administrador)
):

    actualizado = actualizar_producto_pg(
        id_producto,
        producto.nombre,
        producto.descripcion,
        producto.precio,
        producto.stock,
        producto.id_categoria,
        producto.codigo_barras,
    )

    if actualizado is None:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado o inactivo"
        )

    return actualizado


@app.delete("/api/pg/productos/{id_producto}", status_code=204)
def eliminar_producto_postgres(
    id_producto: int,
    usuario: dict = Depends(verificar_administrador)
):

    desactivado = desactivar_producto_pg(id_producto)

    if not desactivado:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado o ya inactivo"
        )

    return Response(status_code=204)

# Reactivar un producto en PostgreSQL.
@app.patch("/api/pg/productos/{id_producto}/reactivar")
def reactivar_producto_postgres(
    id_producto: int,
    usuario: dict = Depends(verificar_administrador)
):
    reactivado = reactivar_producto_pg(id_producto)

    if not reactivado:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado o ya activo"
        )

    return {
        "mensaje": "Producto reactivado correctamente."
    }


# ==================================================
# CATEGORÍAS EN POSTGRESQL
# ==================================================

@app.get("/api/pg/categorias")
def listar_categorias_postgres():
    return obtener_categorias_pg()


@app.get("/api/pg/categorias/{id_categoria}")
def consultar_categoria_postgres(id_categoria: int):

    categoria = obtener_categoria_pg(id_categoria)

    if categoria is None:
        raise HTTPException(
            status_code=404,
            detail="Categoría no encontrada"
        )

    return categoria


@app.post("/api/pg/categorias", status_code=201)
def crear_categoria_postgres(
    categoria: CategoriaRequest,
    usuario: dict = Depends(verificar_administrador)
):

    return insertar_categoria_pg(
        categoria.nombre,
        categoria.descripcion
    )


@app.put("/api/pg/categorias/{id_categoria}")
def modificar_categoria_postgres(
    id_categoria: int,
    categoria: CategoriaRequest,
    usuario: dict = Depends(verificar_administrador)
):

    actualizada = actualizar_categoria_pg(
        id_categoria,
        categoria.nombre,
        categoria.descripcion
    )

    if actualizada is None:
        raise HTTPException(
            status_code=404,
            detail="Categoría no encontrada o inactiva"
        )

    return actualizada


@app.delete("/api/pg/categorias/{id_categoria}", status_code=204)
def eliminar_categoria_postgres(
    id_categoria: int,
    usuario: dict = Depends(verificar_administrador)
):

    desactivada = desactivar_categoria_pg(id_categoria)

    if not desactivada:
        raise HTTPException(
            status_code=404,
            detail="Categoría no encontrada o ya inactiva"
        )

    return Response(status_code=204)


# ==================================================
# INVENTARIO EN POSTGRESQL
# ==================================================

@app.get("/api/pg/inventario/movimientos")
def listar_movimientos_inventario(
    usuario: dict = Depends(obtener_usuario_actual)
):
    return obtener_movimientos()


@app.get("/api/pg/inventario/movimientos/{id_producto}")
def listar_movimientos_por_producto(
    id_producto: int,
    usuario: dict = Depends(obtener_usuario_actual)
):
    return obtener_movimientos_producto(id_producto)


@app.post("/api/pg/inventario/movimientos", status_code=201)
def crear_movimiento_inventario(
    datos: MovimientoInventarioRequest,
    usuario: dict = Depends(verificar_administrador)
):
    try:
        return registrar_movimiento(
            datos.id_producto,
            datos.tipo,
            datos.cantidad,
            datos.motivo
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==================================================
# CLIENTES EN POSTGRESQL
# ==================================================

@app.get("/api/pg/clientes")
def listar_clientes_postgres(
    usuario: dict = Depends(obtener_usuario_actual)
):
    return obtener_clientes_pg()

# Registrar un cliente nuevo.
@app.post("/api/pg/clientes", status_code=201)
def registrar_cliente_postgres(
    datos: ClienteCreateRequest,
    usuario: dict = Depends(obtener_usuario_actual)
):
    nombre = datos.nombre.strip()

    if not nombre:
        raise HTTPException(
            status_code=400,
            detail="El nombre del cliente es obligatorio."
        )

    try:
        cliente = crear_cliente_pg(
            nombre,
            datos.documento,
            datos.telefono,
            datos.correo,
            datos.direccion
        )

        return {
            "mensaje": "Cliente registrado correctamente.",
            "cliente": cliente
        }

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"No se pudo registrar el cliente: {str(error)}"
        )


# ==================================================
# MÓDULO DE VENTAS EN POSTGRESQL
# ==================================================

from datetime import date
from fastapi import Query


# --------------------------------------------------
# REGISTRAR UNA VENTA
# --------------------------------------------------

@app.post("/api/pg/ventas", status_code=201)
def crear_venta_postgres(
    datos: VentaCreateRequest,
    usuario: dict = Depends(obtener_usuario_actual)
):
    try:
        productos = [
            {
                "id_producto": producto.id_producto,
                "cantidad": producto.cantidad
            }
            for producto in datos.productos
        ]

        return registrar_venta(
            id_cliente=datos.id_cliente,
            id_usuario=usuario["id_usuario"],
            productos=productos,
            forma_pago=datos.forma_pago,
            medio_pago=datos.medio_pago,
            dinero_recibido=datos.dinero_recibido
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# LISTAR VENTAS
# --------------------------------------------------

@app.get("/api/pg/ventas")
def listar_ventas_postgres(
    busqueda: str | None = Query(default=None),
    desde: date | None = Query(default=None),
    hasta: date | None = Query(default=None),
    usuario: dict = Depends(obtener_usuario_actual),
    archivadas: bool = Query(default=False)
):
    if desde and hasta and desde > hasta:
        raise HTTPException(
            status_code=400,
            detail="La fecha inicial no puede ser mayor que la fecha final"
        )

    return obtener_ventas(
        busqueda=busqueda,
        desde=desde,
        hasta=hasta,
        archivadas=archivadas
    )


# --------------------------------------------------
# CONSULTAR DETALLES DE UNA VENTA
# --------------------------------------------------

@app.get("/api/pg/ventas/{id_venta}")
def consultar_detalle_venta_postgres(
    id_venta: int,
    usuario: dict = Depends(obtener_usuario_actual)
):
    detalles = obtener_detalle_venta(id_venta)

    if not detalles:
        raise HTTPException(
            status_code=404,
            detail="No se encontraron detalles para esta venta"
        )

    return detalles


# --------------------------------------------------
# CONSULTAR COMPROBANTE DE UNA VENTA
# --------------------------------------------------

@app.get("/api/pg/ventas/{id_venta}/comprobante")
def consultar_comprobante_venta_postgres(
    id_venta: int,
    usuario: dict = Depends(obtener_usuario_actual)
):
    comprobante = obtener_comprobante_venta(id_venta)

    if not comprobante:
        raise HTTPException(
            status_code=404,
            detail="No se encontró la venta para generar el comprobante"
        )

    return comprobante


# --------------------------------------------------
# ARCHIVAR UNA VENTA
# --------------------------------------------------

@app.patch("/api/pg/ventas/{id_venta}/archivar")
def archivar_venta_postgres(
    id_venta: int,
    usuario: dict = Depends(obtener_usuario_actual)
):
    try:
        return archivar_venta(id_venta)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# --------------------------------------------------
# REACTIVAR UNA VENTA ARCHIVADA
# --------------------------------------------------

@app.patch("/api/pg/ventas/{id_venta}/reactivar")
def reactivar_venta_postgres(
    id_venta: int,
    usuario: dict = Depends(obtener_usuario_actual)
):
    try:
        return reactivar_venta(id_venta)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

# ==================================================
# PRODUCTOS ANTERIORES EN SQLITE
# Se conservan por compatibilidad.
# ==================================================

@app.get("/api/productos")
def listar_productos():
    return obtener_productos()

import fastapi
@app.get("/api/productos/{id}")
def obtener_producto(id: int):

    producto = obtener_producto_por_id(id)

    if producto is None:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado"
        )

    return producto


@app.post("/api/productos", status_code=201)
def crear_producto_sqlite(
    producto: ProductoPostgresCreate,
    usuario: dict = Depends(verificar_administrador)
):

    insertar_producto(
        producto.id,
        producto.nombre,
        producto.descripcion,
        producto.precio,
        producto.stock
    )

    return {
        "mensaje": "Producto creado en SQLite",
        "producto": producto
    }


@app.put("/api/productos/{id}")
def actualizar_producto_api(
    id: int,
    producto_actualizado: ProductoCreate,
    usuario: dict = Depends(verificar_administrador)
):

    actualizado = actualizar_producto(
        id,
        producto_actualizado.nombre,
        producto_actualizado.descripcion,
        producto_actualizado.precio,
        producto_actualizado.stock
    )

    if not actualizado:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado"
        )

    return {
        "mensaje": "Producto actualizado en SQLite",
        "producto": obtener_producto_por_id(id)
    }


@app.delete("/api/productos/{id}", status_code=204)
def eliminar_producto_sqlite(
    id: int,
    usuario: dict = Depends(verificar_administrador)
):

    desactivado = desactivar_producto(id)

    if not desactivado:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado"
        )

    return fastapi.Response(status_code=204)


# ==================================================
# GESTIÓN DE USUARIOS - POSTGRESQL
# ==================================================


# Consultar todos los usuarios.
@app.get("/api/pg/usuarios")
def listar_usuarios(
    usuario_actual: dict = Depends(verificar_administrador)
):
    return obtener_usuarios_pg()


# Consultar un usuario por ID.
@app.get("/api/pg/usuarios/{id_usuario}")
def consultar_usuario(
    id_usuario: int,
    usuario_actual: dict = Depends(verificar_administrador)
):
    usuario = obtener_usuario_por_id_pg(id_usuario)

    if usuario is None:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado."
        )

    return usuario


# Crear un usuario.
@app.post("/api/pg/usuarios")
def registrar_usuario(
    datos: UsuarioCreateRequest,
    usuario_actual: dict = Depends(verificar_administrador)
):
    try:
        usuario = crear_usuario_pg(
            datos.nombre,
            datos.usuario,
            datos.password,
            datos.id_rol
        )

        return {
            "mensaje": "Usuario registrado correctamente.",
            "usuario": usuario
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# Actualizar un usuario.
@app.put("/api/pg/usuarios/{id_usuario}")
def modificar_usuario(
    id_usuario: int,
    datos: UsuarioUpdateRequest,
    usuario_actual: dict = Depends(verificar_administrador)
):
    usuario_existente = obtener_usuario_por_id_pg(id_usuario)

    if usuario_existente is None:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado."
        )

    rol_nuevo = obtener_rol_por_id_pg(datos.id_rol)

    if rol_nuevo is None:
        raise HTTPException(
            status_code=400,
            detail="El rol seleccionado no existe."
        )

    # Evitar dejar el sistema sin administrador activo.
    es_admin_actual = (
        usuario_existente["rol"] == "Administrador"
        and usuario_existente["activo"]
        and usuario_existente["rol_activo"]
    )

    pierde_rol_admin = (
        rol_nuevo["nombre"] != "Administrador"
        or not rol_nuevo["activo"]
    )

    if (
        es_admin_actual
        and pierde_rol_admin
        and contar_administradores_activos() <= 1
    ):
        raise HTTPException(
            status_code=400,
            detail="No puedes quitar el rol al último administrador activo."
        )

    try:
        usuario = actualizar_usuario_pg(
            id_usuario,
            datos.nombre,
            datos.usuario,
            datos.id_rol
        )

        if usuario is None:
            raise HTTPException(
                status_code=404,
                detail="No fue posible actualizar el usuario."
            )

        return {
            "mensaje": "Usuario actualizado correctamente.",
            "usuario": usuario
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# Activar o desactivar un usuario.
@app.patch("/api/pg/usuarios/{id_usuario}/estado")
def modificar_estado_usuario(
    id_usuario: int,
    datos: UsuarioEstadoRequest,
    usuario_actual: dict = Depends(verificar_administrador)
):
    usuario_existente = obtener_usuario_por_id_pg(id_usuario)

    if usuario_existente is None:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado."
        )

    # No permitir que el administrador se desactive a sí mismo.
    if (
        id_usuario == usuario_actual["id_usuario"]
        and not datos.activo
    ):
        raise HTTPException(
            status_code=400,
            detail="No puedes desactivar tu propia cuenta."
        )

    es_admin_activo = (
        usuario_existente["rol"] == "Administrador"
        and usuario_existente["activo"]
        and usuario_existente["rol_activo"]
    )

    if (
        es_admin_activo
        and not datos.activo
        and contar_administradores_activos() <= 1
    ):
        raise HTTPException(
            status_code=400,
            detail="No puedes desactivar al último administrador activo."
        )

    actualizado = cambiar_estado_usuario_pg(
        id_usuario,
        datos.activo
    )

    if not actualizado:
        raise HTTPException(
            status_code=404,
            detail="No fue posible cambiar el estado del usuario."
        )

    estado = "activado" if datos.activo else "desactivado"

    return {
        "mensaje": f"Usuario {estado} correctamente."
    }


# Cambiar la contraseña de un usuario.
@app.patch("/api/pg/usuarios/{id_usuario}/password")
def modificar_password_usuario(
    id_usuario: int,
    datos: UsuarioPasswordRequest,
    usuario_actual: dict = Depends(verificar_administrador)
):
    usuario_existente = obtener_usuario_por_id_pg(id_usuario)

    if usuario_existente is None:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado."
        )

    try:
        actualizado = cambiar_password_usuario_pg(
            id_usuario,
            datos.nueva_password
        )

        if not actualizado:
            raise HTTPException(
                status_code=404,
                detail="No fue posible cambiar la contraseña."
            )

        return {
            "mensaje": "Contraseña actualizada correctamente."
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.get("/api/pg/dashboard/resumen")
def consultar_resumen_dashboard():
    return obtener_resumen_dashboard_pg()