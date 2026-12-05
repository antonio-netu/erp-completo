from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.product import Product
from app.models.operations import StockMovement
from app.models.user import User
from app.schemas.product import ProductCreate, ProductOut
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/products", tags=["Produtos"])

@router.get("", response_model=list[ProductOut])
def list_products(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Product).order_by(Product.name).all()

@router.post("", response_model=ProductOut, status_code=201)
def create_product(data: ProductCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if db.query(Product).filter(Product.sku == data.sku.strip()).first():
        raise HTTPException(status_code=409, detail="Já existe um produto com este SKU.")
    product = Product(**data.model_dump(exclude={"sku"}), sku=data.sku.strip())
    db.add(product)
    db.flush()
    if product.stock_quantity > 0:
        db.add(StockMovement(product_id=product.id, movement_type='entrada', quantity=product.stock_quantity, reason='Estoque inicial do cadastro'))
    db.commit()
    db.refresh(product)
    return product
