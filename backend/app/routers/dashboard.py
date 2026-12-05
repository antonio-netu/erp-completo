from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.product import Product
from app.models.user import User
from app.models.operations import Sale, FinancialEntry
from app.dependencies import get_current_user

router = APIRouter(prefix='/api/dashboard', tags=['Dashboard'])

@router.get('/summary')
def summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    products = db.query(func.count(Product.id)).filter(Product.is_active.is_(True)).scalar() or 0
    units = db.query(func.coalesce(func.sum(Product.stock_quantity), 0)).filter(Product.is_active.is_(True)).scalar() or 0
    low_stock = db.query(func.count(Product.id)).filter(Product.is_active.is_(True), Product.stock_quantity <= Product.minimum_stock).scalar() or 0
    sales_today = db.query(func.coalesce(func.sum(Sale.total), 0)).filter(func.date(Sale.created_at, 'localtime') == date.today().isoformat()).scalar() or 0
    revenue = db.query(func.coalesce(func.sum(FinancialEntry.amount), 0)).filter(FinancialEntry.kind == 'receita', FinancialEntry.paid.is_(True)).scalar() or 0
    expenses = db.query(func.coalesce(func.sum(FinancialEntry.amount), 0)).filter(FinancialEntry.kind == 'despesa', FinancialEntry.paid.is_(True)).scalar() or 0
    profit = db.query(func.coalesce(func.sum(Sale.profit), 0)).scalar() or 0
    return {'products_count': products, 'stock_units': units, 'low_stock_count': low_stock,
            'sales_today': round(float(sales_today), 2), 'revenue': round(float(revenue), 2),
            'expenses': round(float(expenses), 2), 'cash_balance': round(float(revenue-expenses), 2),
            'estimated_profit': round(float(profit), 2)}
