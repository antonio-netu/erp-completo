import itertools
import os
import sys
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Precisa ser definido antes de importar app.database, que lê a URL no import.
_TEMP_DIR = Path(tempfile.mkdtemp(prefix="erp-loja-tests-"))
os.environ["ERP_DATABASE_URL"] = f"sqlite:///{(_TEMP_DIR / 'erp-test.db').as_posix()}"
# O agendador de backups não deve rodar durante os testes.
os.environ.setdefault("ERP_BACKUP_DISABLED", "1")

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

ADMIN = {"name": "Admin Teste", "email": "admin@teste.com", "password": "senha12345"}


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client


def _token_headers(response):
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture()
def admin_headers(client):
    response = client.post("/api/auth/register", json=ADMIN)
    assert response.status_code == 200, response.text
    return _token_headers(response)


@pytest.fixture()
def make_operator(client, admin_headers):
    def _make(name="Operador Teste", email="operador@teste.com", password="senha12345"):
        response = client.post(
            "/api/auth/users",
            json={"name": name, "email": email, "password": password},
            headers=admin_headers,
        )
        assert response.status_code == 200, response.text
        login = client.post("/api/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200, login.text
        return _token_headers(login)

    return _make


@pytest.fixture()
def operator_headers(make_operator):
    return make_operator()


_product_sku = itertools.count(1)


@pytest.fixture()
def make_product(client, admin_headers):
    def _make(**overrides):
        payload = {
            "sku": f"SKU-{next(_product_sku):04d}",
            "name": "Produto Teste",
            "category": "Geral",
            "cost_price": 10.0,
            "sale_price": 20.0,
            "stock_quantity": 10,
            "minimum_stock": 2,
        }
        payload.update(overrides)
        response = client.post("/api/products", json=payload, headers=admin_headers)
        assert response.status_code == 201, response.text
        return response.json()

    return _make


def _person_factory(client, admin_headers, path, default_name):
    def _make(**overrides):
        payload = {
            "name": default_name,
            "document": None,
            "email": None,
            "phone": None,
            "address": None,
        }
        payload.update(overrides)
        response = client.post(path, json=payload, headers=admin_headers)
        assert response.status_code == 201, response.text
        return response.json()

    return _make


@pytest.fixture()
def make_customer(client, admin_headers):
    return _person_factory(client, admin_headers, "/api/customers", "Cliente Teste")


@pytest.fixture()
def make_supplier(client, admin_headers):
    return _person_factory(client, admin_headers, "/api/suppliers", "Fornecedor Teste")
