from typing import Optional
from pydantic import BaseModel, Field


class ProductoCreate(BaseModel):
    id: int = Field(gt=0)
    nombre: str = Field(min_length=2)
    descripcion: str = Field(min_length=3)
    precio: int = Field(gt=0)
    stock: int = Field(ge=0)


class ProductoPostgresCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=150)
    descripcion: Optional[str] = None
    precio: float = Field(gt=0)
    stock: int = Field(ge=0)
    id_categoria: int = Field(gt=0)

    # Código de barras del producto
    codigo_barras: Optional[str] = Field(
        default=None,
        max_length=50
    )


class LoginRequest(BaseModel):
    usuario: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)