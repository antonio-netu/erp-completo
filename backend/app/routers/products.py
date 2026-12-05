from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.product import Product
from app.models.operations import PurchaseItem, SaleItem, StockMovement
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

@router.put("/{product_id}", response_model=ProductOut)
def update_product(product_id: int, data: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    allowed = {"sku", "name", "category", "cost_price", "sale_price", "minimum_stock", "is_active"}
    values = {key: value for key, value in data.items() if key in allowed}
    if "sku" in values:
        sku = str(values["sku"]).strip()
        if not sku:
            raise HTTPException(status_code=400, detail="SKU é obrigatório.")
        duplicate = db.query(Product).filter(Product.sku == sku, Product.id != product_id).first()
        if duplicate:
            raise HTTPException(status_code=409, detail="Já existe um produto com este SKU.")
        values["sku"] = sku
    for key, value in values.items():
        setattr(product, key, value)
    db.commit()
    db.refresh(product)
    return product

@router.delete("/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    linked = db.query(SaleItem.id).filter(SaleItem.product_id == product_id).first() or db.query(PurchaseItem.id).filter(PurchaseItem.product_id == product_id).first()
    if linked:
        raise HTTPException(status_code=409, detail="Produto vinculado a vendas/compras. Desative-o para ocultar sem perder o histórico.")
    db.query(StockMovement).filter(StockMovement.product_id == product_id).delete()
    db.delete(product)
    db.commit()
    return {"ok": True}
