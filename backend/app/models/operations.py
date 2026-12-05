from sqlalchemy import Integer, String, Float, DateTime, Boolean, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Customer(Base):
    __tablename__='customers'
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    name: Mapped[str]=mapped_column(String(180), nullable=False, index=True)
    document: Mapped[str|None]=mapped_column(String(30), unique=True, nullable=True)
    email: Mapped[str|None]=mapped_column(String(180), nullable=True)
    phone: Mapped[str|None]=mapped_column(String(40), nullable=True)
    address: Mapped[str|None]=mapped_column(Text, nullable=True)
    created_at: Mapped[DateTime]=mapped_column(DateTime, server_default=func.now())

class Supplier(Base):
    __tablename__='suppliers'
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    name: Mapped[str]=mapped_column(String(180), nullable=False, index=True)
    document: Mapped[str|None]=mapped_column(String(30), unique=True, nullable=True)
    email: Mapped[str|None]=mapped_column(String(180), nullable=True)
    phone: Mapped[str|None]=mapped_column(String(40), nullable=True)
    address: Mapped[str|None]=mapped_column(Text, nullable=True)

class Sale(Base):
    __tablename__='sales'
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    customer_id: Mapped[int|None]=mapped_column(ForeignKey('customers.id'), nullable=True)
    total: Mapped[float]=mapped_column(Float, nullable=False)
    discount: Mapped[float]=mapped_column(Float, default=0)
    fee_amount: Mapped[float]=mapped_column(Float, default=0)
    total_cost: Mapped[float]=mapped_column(Float, default=0)
    profit: Mapped[float]=mapped_column(Float, default=0)
    payment_method: Mapped[str]=mapped_column(String(40), default='Pix')
    status: Mapped[str]=mapped_column(String(30), default='concluida')
    notes: Mapped[str|None]=mapped_column(Text, nullable=True)
    created_at: Mapped[DateTime]=mapped_column(DateTime, server_default=func.now())

class SaleItem(Base):
    __tablename__='sale_items'
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    sale_id: Mapped[int]=mapped_column(ForeignKey('sales.id'), nullable=False)
    product_id: Mapped[int]=mapped_column(ForeignKey('products.id'), nullable=False)
    quantity: Mapped[int]=mapped_column(Integer, nullable=False)
    unit_price: Mapped[float]=mapped_column(Float, nullable=False)
    unit_cost: Mapped[float]=mapped_column(Float, default=0)
    subtotal: Mapped[float]=mapped_column(Float, nullable=False)

class Purchase(Base):
    __tablename__='purchases'
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    supplier_id: Mapped[int|None]=mapped_column(ForeignKey('suppliers.id'), nullable=True)
    total: Mapped[float]=mapped_column(Float, nullable=False)
    status: Mapped[str]=mapped_column(String(30), default='recebida')
    notes: Mapped[str|None]=mapped_column(Text, nullable=True)
    created_at: Mapped[DateTime]=mapped_column(DateTime, server_default=func.now())

class PurchaseItem(Base):
    __tablename__='purchase_items'
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    purchase_id: Mapped[int]=mapped_column(ForeignKey('purchases.id'), nullable=False)
    product_id: Mapped[int]=mapped_column(ForeignKey('products.id'), nullable=False)
    quantity: Mapped[int]=mapped_column(Integer, nullable=False)
    unit_cost: Mapped[float]=mapped_column(Float, nullable=False)
    subtotal: Mapped[float]=mapped_column(Float, nullable=False)

class FinancialEntry(Base):
    __tablename__='financial_entries'
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    kind: Mapped[str]=mapped_column(String(20), nullable=False) # receita/despesa
    description: Mapped[str]=mapped_column(String(240), nullable=False)
    category: Mapped[str]=mapped_column(String(100), default='Geral')
    amount: Mapped[float]=mapped_column(Float, nullable=False)
    due_date: Mapped[str|None]=mapped_column(String(10), nullable=True)
    paid: Mapped[bool]=mapped_column(Boolean, default=False)
    payment_method: Mapped[str|None]=mapped_column(String(40), nullable=True)
    source_type: Mapped[str|None]=mapped_column(String(30), nullable=True)
    source_id: Mapped[int|None]=mapped_column(Integer, nullable=True)
    created_at: Mapped[DateTime]=mapped_column(DateTime, server_default=func.now())

class StockMovement(Base):
    __tablename__='stock_movements'
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    product_id: Mapped[int]=mapped_column(ForeignKey('products.id'), nullable=False)
    movement_type: Mapped[str]=mapped_column(String(20), nullable=False)
    quantity: Mapped[int]=mapped_column(Integer, nullable=False)
    reason: Mapped[str]=mapped_column(String(240), nullable=False)
    created_at: Mapped[DateTime]=mapped_column(DateTime, server_default=func.now())
