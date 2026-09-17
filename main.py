from fastapi import FastAPI, HTTPException, Response

from database import (
    crear_tabla,
    cargar_datos_iniciales,
    actualizar_tabla,
    obtener_productos,
    obtener_producto_por_id,
    insertar_producto,
    actualizar_producto,
    desactivar_producto
)

from models import ProductoCreate


app = FastAPI()

crear_tabla()
cargar_datos_iniciales()
actualizar_tabla()


# GET - Consultar todos los productos
@app.get("/api/productos")
def listar_productos():
    return obtener_productos()


# GET - Consultar un producto por ID
@app.get("/api/productos/{id}")
def obtener_producto(id: int):

    producto = obtener_producto_por_id(id)

    if producto is None:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado"
        )

    return producto


# POST - Crear producto
@app.post("/api/productos", status_code=201)
def crear_producto(producto: ProductoCreate):

    insertar_producto(
        producto.id,
        producto.nombre,
        producto.descripcion,
        producto.precio,
        producto.stock,
    )

    return {
        "mensaje": "Producto creado",
        "producto": producto
    }


# PUT - Actualizar producto
@app.put("/api/productos/{id}")
def actualizar_producto_api(
    id: int,
    producto_actualizado: ProductoCreate
):

    actualizado = actualizar_producto(
        id,
        producto_actualizado.nombre,
        producto_actualizado.descripcion,
        producto_actualizado.precio,
        producto_actualizado.stock,
    )

    if not actualizado:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado"
        )

    return {
        "mensaje": "Producto actualizado",
        "producto": obtener_producto_por_id(id)
    }


# DELETE - Desactivar producto
@app.delete("/api/productos/{id}", status_code=204)
def eliminar_producto(id: int):

    desactivado = desactivar_producto(id)

    if not desactivado:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado"
        )

    return Response(status_code=204)