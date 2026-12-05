from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine
from app import models
from app.backup import start_backup_scheduler
from app.routers import auth, products, dashboard, operations, settings, goals

Base.metadata.create_all(bind=engine)
# Migração leve para bancos criados pela versão inicial do ERP.
from sqlalchemy import inspect, text
with engine.begin() as conn:
    inspector = inspect(conn)
    if 'sales' in inspector.get_table_names():
        cols = {c['name'] for c in inspector.get_columns('sales')}
        for name in ('fee_amount', 'total_cost', 'profit'):
            if name not in cols:
                conn.execute(text(f'ALTER TABLE sales ADD COLUMN {name} FLOAT NOT NULL DEFAULT 0'))
    if 'sale_items' in inspector.get_table_names():
        cols = {c['name'] for c in inspector.get_columns('sale_items')}
        if 'unit_cost' not in cols:
            conn.execute(text('ALTER TABLE sale_items ADD COLUMN unit_cost FLOAT NOT NULL DEFAULT 0'))
@asynccontextmanager
async def lifespan(application: FastAPI):
    start_backup_scheduler()
    yield

app = FastAPI(title='ERP Loja API', version='1.0.0', description='ERP local para gestão de loja online.', lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
app.include_router(auth.router); app.include_router(products.router); app.include_router(dashboard.router); app.include_router(operations.router); app.include_router(settings.router); app.include_router(goals.router)
@app.get('/api/health')
def health(): return {'status':'ok','application':'ERP Loja','version':'1.0.0'}
