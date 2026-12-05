from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.backup import create_backup
from app.validators import only_digits, valid_cpf, valid_cnpj, valid_email, valid_phone
from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.user import User
from app.models.product import Product
from app.models.operations import Customer, Supplier, Sale, SaleItem, Purchase, PurchaseItem, FinancialEntry, StockMovement

router=APIRouter(prefix='/api', tags=['Operações'])
class PersonIn(BaseModel):
    name:str=Field(min_length=1,max_length=180); document:str|None=None; email:str|None=None; phone:str|None=None; address:str|None=None
    @field_validator('document')
    @classmethod
    def check_document(cls,value:str|None):
        digits=only_digits(value or '')
        if not digits: return None
        if (len(digits)==11 and valid_cpf(digits)) or (len(digits)==14 and valid_cnpj(digits)): return value.strip()
        raise ValueError('CPF/CNPJ inválido. Informe um CPF (11 dígitos) ou CNPJ (14 dígitos) válido.')
    @field_validator('email')
    @classmethod
    def check_email(cls,value:str|None):
        email=(value or '').strip()
        if not email: return None
        if not valid_email(email): raise ValueError('E-mail inválido.')
        return email
    @field_validator('phone')
    @classmethod
    def check_phone(cls,value:str|None):
        digits=only_digits(value or '')
        if not digits: return None
        if not valid_phone(digits): raise ValueError('Telefone inválido. Informe DDD + número (10 ou 11 dígitos).')
        return value.strip()
class ItemIn(BaseModel):
    product_id:int; quantity:int=Field(gt=0); unit_price:float|None=Field(default=None,ge=0); unit_cost:float|None=Field(default=None,ge=0)
class SaleIn(BaseModel):
    customer_id:int|None=None; discount:float=Field(default=0,ge=0); fee_amount:float=Field(default=0,ge=0); payment_method:str='Pix'; notes:str|None=None; items:list[ItemIn]=Field(min_length=1)
class PurchaseIn(BaseModel):
    supplier_id:int|None=None; notes:str|None=None; items:list[ItemIn]=Field(min_length=1)
class FinanceIn(BaseModel):
    kind:str; description:str; category:str='Geral'; amount:float=Field(gt=0); due_date:str|None=None; paid:bool=False; payment_method:str|None=None
class StockIn(BaseModel):
    product_id:int; movement_type:str; quantity:int=Field(gt=0); reason:str=Field(min_length=2)

def person_routes(path, model, linked):
    def values_of(data:PersonIn):
        values=data.model_dump()
        document=(values.get('document') or '').strip()
        values['document']=document or None
        return values
    @router.get(path)
    def listing(db:Session=Depends(get_db), user:User=Depends(get_current_user)):
        return db.query(model).order_by(model.name).all()
    @router.post(path, status_code=201)
    def create(data:PersonIn, db:Session=Depends(get_db), user:User=Depends(get_current_user)):
        obj=model(**values_of(data)); db.add(obj)
        try: db.commit()
        except Exception: db.rollback(); raise HTTPException(409,'Documento já cadastrado ou dados inválidos.')
        db.refresh(obj); return obj
    @router.put(f'{path}/{{record_id}}')
    def update(record_id:int, data:PersonIn, db:Session=Depends(get_db), user:User=Depends(get_current_user)):
        obj=db.get(model,record_id)
        if not obj: raise HTTPException(404,'Registro não encontrado.')
        for key,value in values_of(data).items(): setattr(obj,key,value)
        try: db.commit()
        except Exception: db.rollback(); raise HTTPException(409,'Documento já cadastrado ou dados inválidos.')
        db.refresh(obj); return obj
    @router.delete(f'{path}/{{record_id}}')
    def destroy(record_id:int, db:Session=Depends(get_db), user:User=Depends(get_current_user)):
        obj=db.get(model,record_id)
        if not obj: raise HTTPException(404,'Registro não encontrado.')
        ref_model, ref_column, message = linked
        if db.query(ref_model.id).filter(ref_column==record_id).first(): raise HTTPException(409,message)
        db.delete(obj); db.commit(); return {'ok':True}
    return listing
person_routes('/customers',Customer,(Sale,Sale.customer_id,'Não é possível excluir: há vendas vinculadas a este cliente.'))
person_routes('/suppliers',Supplier,(Purchase,Purchase.supplier_id,'Não é possível excluir: há compras vinculadas a este fornecedor.'))

@router.post('/stock/movements',status_code=201)
def stock_move(data:StockIn,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    p=db.get(Product,data.product_id)
    if not p: raise HTTPException(404,'Produto não encontrado.')
    if data.movement_type not in ('entrada','saida'): raise HTTPException(400,'Tipo deve ser entrada ou saida.')
    if data.movement_type=='saida' and p.stock_quantity<data.quantity: raise HTTPException(400,'Estoque insuficiente.')
    p.stock_quantity += data.quantity if data.movement_type=='entrada' else -data.quantity
    m=StockMovement(**data.model_dump()); db.add(m); db.commit(); db.refresh(m); return {'movement':m,'stock_quantity':p.stock_quantity}
@router.get('/stock/movements')
def stock_history(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return db.query(StockMovement).order_by(StockMovement.created_at.desc()).limit(300).all()

@router.post('/sales',status_code=201)
def create_sale(data:SaleIn,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    if data.customer_id and not db.get(Customer,data.customer_id): raise HTTPException(404,'Cliente não encontrado.')
    total=0; total_cost=0; prepared=[]; reserved={}
    for item in data.items:
        p=db.get(Product,item.product_id)
        if not p or not p.is_active: raise HTTPException(404,f'Produto {item.product_id} não encontrado/ativo.')
        available=p.stock_quantity-reserved.get(p.id,0)
        if available<item.quantity: raise HTTPException(400,f'Estoque insuficiente para {p.name}. Disponível para esta venda: {available}.')
        reserved[p.id]=reserved.get(p.id,0)+item.quantity
        price=p.sale_price if item.unit_price is None else item.unit_price
        subtotal=round(price*item.quantity,2); total+=subtotal; total_cost+=p.cost_price*item.quantity; prepared.append((p,item,price,subtotal))
    total=round(total-data.discount,2)
    if total<0: raise HTTPException(400,'Desconto maior que o valor da venda.')
    if data.fee_amount>total: raise HTTPException(400,'A taxa não pode ser maior que o total da venda.')
    profit=round(total-total_cost-data.fee_amount,2)
    sale=Sale(customer_id=data.customer_id,total=total,discount=data.discount,fee_amount=data.fee_amount,total_cost=round(total_cost,2),profit=profit,payment_method=data.payment_method,notes=data.notes)
    db.add(sale); db.flush()
    for p,item,price,subtotal in prepared:
        p.stock_quantity-=item.quantity
        db.add(SaleItem(sale_id=sale.id,product_id=p.id,quantity=item.quantity,unit_price=price,unit_cost=p.cost_price,subtotal=subtotal))
        db.add(StockMovement(product_id=p.id,movement_type='saida',quantity=item.quantity,reason=f'Venda #{sale.id}'))
    db.add(FinancialEntry(kind='receita',description=f'Venda #{sale.id}',category='Vendas',amount=total,due_date=date.today().isoformat(),paid=True,payment_method=data.payment_method,source_type='sale',source_id=sale.id))
    if data.fee_amount>0: db.add(FinancialEntry(kind='despesa',description=f'Taxa da venda #{sale.id}',category='Taxas de pagamento',amount=data.fee_amount,due_date=date.today().isoformat(),paid=True,payment_method=data.payment_method,source_type='sale_fee',source_id=sale.id))
    db.commit(); db.refresh(sale); return {'id':sale.id,'total':sale.total,'total_cost':sale.total_cost,'fee_amount':sale.fee_amount,'profit':sale.profit,'status':sale.status}
@router.get('/sales')
def list_sales(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return db.query(Sale).order_by(Sale.created_at.desc()).limit(500).all()
@router.get('/sales/{sale_id}/items')
def sale_items(sale_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    if not db.get(Sale,sale_id): raise HTTPException(404,'Venda não encontrada.')
    return db.query(SaleItem).filter(SaleItem.sale_id==sale_id).all()

@router.post('/purchases',status_code=201)
def create_purchase(data:PurchaseIn,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    if data.supplier_id and not db.get(Supplier,data.supplier_id): raise HTTPException(404,'Fornecedor não encontrado.')
    prepared=[]; total=0
    for item in data.items:
        p=db.get(Product,item.product_id)
        if not p: raise HTTPException(404,f'Produto {item.product_id} não encontrado.')
        cost=p.cost_price if item.unit_cost is None else item.unit_cost
        sub=round(cost*item.quantity,2); total+=sub; prepared.append((p,item,cost,sub))
    purchase=Purchase(supplier_id=data.supplier_id,total=round(total,2),notes=data.notes); db.add(purchase); db.flush()
    for p,item,cost,sub in prepared:
        p.stock_quantity+=item.quantity; p.cost_price=cost
        db.add(PurchaseItem(purchase_id=purchase.id,product_id=p.id,quantity=item.quantity,unit_cost=cost,subtotal=sub))
        db.add(StockMovement(product_id=p.id,movement_type='entrada',quantity=item.quantity,reason=f'Compra #{purchase.id}'))
    db.add(FinancialEntry(kind='despesa',description=f'Compra #{purchase.id}',category='Compras',amount=round(total,2),due_date=date.today().isoformat(),paid=False,source_type='purchase',source_id=purchase.id))
    db.commit(); db.refresh(purchase); return {'id':purchase.id,'total':purchase.total,'status':purchase.status}
@router.get('/purchases')
def list_purchases(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return db.query(Purchase).order_by(Purchase.created_at.desc()).limit(500).all()

@router.get('/finance')
def list_finance(kind:str|None=None,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    q=db.query(FinancialEntry)
    if kind in ('receita','despesa'): q=q.filter(FinancialEntry.kind==kind)
    return q.order_by(FinancialEntry.created_at.desc()).limit(1000).all()
@router.post('/finance',status_code=201)
def create_finance(data:FinanceIn,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    if data.kind not in ('receita','despesa'): raise HTTPException(400,'Tipo inválido.')
    obj=FinancialEntry(**data.model_dump()); db.add(obj); db.commit(); db.refresh(obj); return obj
@router.patch('/finance/{entry_id}/pay')
def pay_entry(entry_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    obj=db.get(FinancialEntry,entry_id)
    if not obj: raise HTTPException(404,'Lançamento não encontrado.')
    obj.paid=True; db.commit(); db.refresh(obj); return obj
@router.delete('/finance/{entry_id}')
def delete_entry(entry_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    obj=db.get(FinancialEntry,entry_id)
    if not obj: raise HTTPException(404,'Lançamento não encontrado.')
    if obj.source_type: raise HTTPException(400,'Lançamentos originados de vendas/compras não podem ser excluídos por aqui.')
    db.delete(obj); db.commit(); return {'ok':True}

@router.get('/reports/summary')
def summary(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    products=db.query(func.count(Product.id)).filter(Product.is_active==True).scalar() or 0
    low=db.query(func.count(Product.id)).filter(Product.is_active==True,Product.stock_quantity<=Product.minimum_stock).scalar() or 0
    sales=db.query(func.coalesce(func.sum(Sale.total),0)).filter(func.date(Sale.created_at,'localtime')==date.today().isoformat()).scalar() or 0
    revenue=db.query(func.coalesce(func.sum(FinancialEntry.amount),0)).filter(FinancialEntry.kind=='receita',FinancialEntry.paid==True).scalar() or 0
    expenses=db.query(func.coalesce(func.sum(FinancialEntry.amount),0)).filter(FinancialEntry.kind=='despesa',FinancialEntry.paid==True).scalar() or 0
    pending_in=db.query(func.coalesce(func.sum(FinancialEntry.amount),0)).filter(FinancialEntry.kind=='receita',FinancialEntry.paid==False).scalar() or 0
    pending_out=db.query(func.coalesce(func.sum(FinancialEntry.amount),0)).filter(FinancialEntry.kind=='despesa',FinancialEntry.paid==False).scalar() or 0
    profit=db.query(func.coalesce(func.sum(Sale.profit),0)).scalar() or 0
    return {'products':products,'low_stock':low,'sales_today':round(float(sales),2),'revenue_paid':round(float(revenue),2),'expenses_paid':round(float(expenses),2),'cash_balance':round(float(revenue-expenses),2),'receivable':round(float(pending_in),2),'payable':round(float(pending_out),2),'estimated_profit':round(float(profit),2)}
@router.get('/reports/low-stock')
def low_stock(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return db.query(Product).filter(Product.is_active==True,Product.stock_quantity<=Product.minimum_stock).order_by(Product.stock_quantity).all()

@router.get('/reports/sales-series')
def sales_series(period:str='day',db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    if period not in ('day','month','year'): raise HTTPException(400,'Período inválido. Use day, month ou year.')
    today=date.today()
    if period=='day':
        fmt='%Y-%m-%d'
        labels=[(today-timedelta(days=i)).isoformat() for i in range(29,-1,-1)]
    elif period=='month':
        fmt='%Y-%m'
        months=[]; y=today.year; m=today.month
        for _ in range(12):
            months.append(f'{y:04d}-{m:02d}')
            m-=1
            if m==0: m=12; y-=1
        labels=list(reversed(months))
    else:
        fmt='%Y'
        labels=[str(y) for y in range(today.year-4,today.year+1)]
    bucket=func.strftime(fmt,Sale.created_at,'localtime').label('bucket')
    rows=db.query(bucket,func.count(Sale.id),func.coalesce(func.sum(Sale.total),0)).filter(bucket>=labels[0]).group_by('bucket').all()
    grouped={row[0]:(int(row[1]),round(float(row[2]),2)) for row in rows if row[0]}
    buckets=[{'label':label,'count':grouped.get(label,(0,0.0))[0],'total':grouped.get(label,(0,0.0))[1]} for label in labels]
    return {'period':period,'buckets':buckets,'sales_count':sum(b['count'] for b in buckets),'total':round(sum(b['total'] for b in buckets),2)}

@router.post('/backup')
def backup(admin:User=Depends(require_admin)):
    try:
        target=create_backup()
    except FileNotFoundError:
        raise HTTPException(404,'Banco de dados ainda não foi criado.')
    return {'message':'Backup criado com sucesso.','file':target.name,'path':str(target)}
