def test_create_product_roundtrip(client, admin_headers):
    response = client.post(
        "/api/products",
        json={
            "sku": "CAM-001",
            "name": "Camiseta Preta",
            "category": "Vestuário",
            "cost_price": 25.9,
            "sale_price": 59.9,
            "stock_quantity": 10,
            "minimum_stock": 3,
        },
        headers=admin_headers,
    )

    assert response.status_code == 201, response.text
    product = response.json()
    assert product["sku"] == "CAM-001"
    assert product["name"] == "Camiseta Preta"
    assert product["cost_price"] == 25.9
    assert product["sale_price"] == 59.9
    assert product["stock_quantity"] == 10
    assert product["minimum_stock"] == 3
    assert product["is_active"] is True
    assert isinstance(product["id"], int)

    listed = client.get("/api/products", headers=admin_headers).json()
    assert [item["sku"] for item in listed] == ["CAM-001"]


def test_duplicate_sku_is_rejected(client, admin_headers, make_product):
    make_product(sku="DUP-1")

    exact = client.post(
        "/api/products", json={"sku": "DUP-1", "name": "Outro"}, headers=admin_headers
    )
    padded = client.post(
        "/api/products", json={"sku": "  DUP-1  ", "name": "Outro"}, headers=admin_headers
    )

    assert exact.status_code == 409
    assert padded.status_code == 409


def test_product_with_initial_stock_creates_movement(client, admin_headers, make_product):
    make_product(sku="MOV-1", stock_quantity=7)

    movements = client.get("/api/stock/movements", headers=admin_headers).json()

    assert len(movements) == 1
    assert movements[0]["product_id"] == 1
    assert movements[0]["movement_type"] == "entrada"
    assert movements[0]["quantity"] == 7


def test_product_without_initial_stock_creates_no_movement(client, admin_headers, make_product):
    make_product(sku="ZERO-1", stock_quantity=0)

    assert client.get("/api/stock/movements", headers=admin_headers).json() == []


def test_product_endpoints_require_authentication(client):
    assert client.get("/api/products").status_code == 401
    assert client.post("/api/products", json={"sku": "X", "name": "X"}).status_code == 401


def test_negative_prices_are_rejected(client, admin_headers):
    response = client.post(
        "/api/products",
        json={"sku": "NEG-1", "name": "Inválido", "cost_price": -1},
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_product(client, admin_headers, make_product):
    product = make_product(sku="UPD-1")

    response = client.put(
        f"/api/products/{product['id']}",
        json={
            "name": "Nome Novo",
            "sale_price": 99.5,
            "minimum_stock": 5,
            "is_active": False,
            "campo_invalido": "ignorado",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["name"] == "Nome Novo"
    assert updated["sale_price"] == 99.5
    assert updated["minimum_stock"] == 5
    assert updated["is_active"] is False
    assert "campo_invalido" not in updated


def test_update_unknown_product_returns_404(client, admin_headers):
    response = client.put("/api/products/9999", json={"name": "Nada"}, headers=admin_headers)

    assert response.status_code == 404


def test_update_product_duplicate_sku_is_rejected(client, admin_headers, make_product):
    make_product(sku="DUP-A")
    second = make_product(sku="DUP-B")

    response = client.put(
        f"/api/products/{second['id']}", json={"sku": "DUP-A"}, headers=admin_headers
    )

    assert response.status_code == 409


def test_delete_product_without_history(client, admin_headers, make_product):
    product = make_product(sku="DEL-1", stock_quantity=3)

    response = client.delete(f"/api/products/{product['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert client.get("/api/products", headers=admin_headers).json() == []
    assert client.get("/api/stock/movements", headers=admin_headers).json() == []
    assert client.delete(f"/api/products/{product['id']}", headers=admin_headers).status_code == 404


def test_delete_product_with_sales_is_blocked(client, admin_headers, make_product):
    product = make_product(sku="VEN-1", stock_quantity=5)
    client.post(
        "/api/sales",
        json={"items": [{"product_id": product["id"], "quantity": 1}]},
        headers=admin_headers,
    )

    response = client.delete(f"/api/products/{product['id']}", headers=admin_headers)

    assert response.status_code == 409
    assert "desative" in response.json()["detail"].lower()
