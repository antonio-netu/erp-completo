def _buy(client, headers, **payload):
    return client.post("/api/purchases", json=payload, headers=headers)


def test_purchase_increases_stock_and_creates_pending_expense(
    client, admin_headers, make_product, make_supplier
):
    supplier = make_supplier()
    product = make_product(cost_price=10.0, stock_quantity=5)

    response = _buy(
        client,
        admin_headers,
        supplier_id=supplier["id"],
        items=[{"product_id": product["id"], "quantity": 2, "unit_cost": 30.0}],
    )

    assert response.status_code == 201, response.text
    purchase = response.json()
    assert purchase["total"] == 60.0
    assert purchase["status"] == "recebida"

    products = client.get("/api/products", headers=admin_headers).json()
    assert products[0]["stock_quantity"] == 7
    assert products[0]["cost_price"] == 30.0

    movements = client.get("/api/stock/movements", headers=admin_headers).json()
    entries = [m for m in movements if m["movement_type"] == "entrada"]
    assert len(entries) == 2  # estoque inicial do cadastro + compra
    assert entries[-1]["quantity"] == 2

    expenses = [
        entry
        for entry in client.get("/api/finance", headers=admin_headers).json()
        if entry["source_type"] == "purchase"
    ]
    assert len(expenses) == 1
    assert expenses[0]["kind"] == "despesa"
    assert expenses[0]["amount"] == 60.0
    assert expenses[0]["paid"] is False


def test_purchase_uses_current_cost_when_not_informed(client, admin_headers, make_product):
    product = make_product(cost_price=12.5, stock_quantity=0)

    response = _buy(
        client, admin_headers, items=[{"product_id": product["id"], "quantity": 4}]
    )

    assert response.status_code == 201, response.text
    assert response.json()["total"] == 50.0


def test_purchase_rejects_unknown_supplier_and_product(client, admin_headers, make_product):
    product = make_product()

    unknown_supplier = _buy(
        client,
        admin_headers,
        supplier_id=9999,
        items=[{"product_id": product["id"], "quantity": 1}],
    )
    unknown_product = _buy(
        client, admin_headers, items=[{"product_id": 9999, "quantity": 1}]
    )

    assert unknown_supplier.status_code == 404
    assert unknown_product.status_code == 404


def test_purchase_requires_items_and_auth(client, admin_headers):
    assert _buy(client, admin_headers, items=[]).status_code == 422
    assert client.post("/api/purchases", json={"items": []}).status_code == 401


def test_purchase_list(client, admin_headers, make_product):
    product = make_product(stock_quantity=0)

    _buy(client, admin_headers, items=[{"product_id": product["id"], "quantity": 1}])

    purchases = client.get("/api/purchases", headers=admin_headers).json()
    assert len(purchases) == 1
    assert purchases[0]["total"] == 10.0
