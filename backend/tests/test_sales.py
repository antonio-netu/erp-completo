def _sell(client, headers, **payload):
    return client.post("/api/sales", json=payload, headers=headers)


def _finance(client, headers, source_type=None):
    entries = client.get("/api/finance", headers=headers).json()
    if source_type is None:
        return entries
    return [entry for entry in entries if entry["source_type"] == source_type]


def test_sale_deducts_stock_and_records_finance(client, admin_headers, make_product):
    product = make_product(cost_price=25.9, sale_price=59.9, stock_quantity=10)

    response = _sell(
        client,
        admin_headers,
        payment_method="Pix",
        discount=5,
        fee_amount=2.5,
        items=[{"product_id": product["id"], "quantity": 2}],
    )

    assert response.status_code == 201, response.text
    sale = response.json()
    assert sale["total"] == 114.8
    assert sale["total_cost"] == 51.8
    assert sale["fee_amount"] == 2.5
    assert sale["profit"] == 60.5
    assert sale["status"] == "concluida"

    items = client.get(f"/api/sales/{sale['id']}/items", headers=admin_headers).json()
    assert len(items) == 1
    assert items[0]["quantity"] == 2
    assert items[0]["unit_price"] == 59.9
    assert items[0]["unit_cost"] == 25.9
    assert items[0]["subtotal"] == 119.8

    products = client.get("/api/products", headers=admin_headers).json()
    assert products[0]["stock_quantity"] == 8

    movements = client.get("/api/stock/movements", headers=admin_headers).json()
    sale_movements = [m for m in movements if m["movement_type"] == "saida"]
    assert len(sale_movements) == 1
    assert sale_movements[0]["quantity"] == 2

    revenue = _finance(client, admin_headers, "sale")
    assert len(revenue) == 1
    assert revenue[0]["kind"] == "receita"
    assert revenue[0]["amount"] == 114.8
    assert revenue[0]["paid"] is True

    fee = _finance(client, admin_headers, "sale_fee")
    assert len(fee) == 1
    assert fee[0]["kind"] == "despesa"
    assert fee[0]["amount"] == 2.5
    assert fee[0]["paid"] is True


def test_sale_without_fee_creates_only_revenue(client, admin_headers, make_product):
    product = make_product(sale_price=10.0, stock_quantity=3)

    response = _sell(client, admin_headers, items=[{"product_id": product["id"], "quantity": 1}])

    assert response.status_code == 201
    assert response.json()["profit"] == 0.0
    assert _finance(client, admin_headers, "sale_fee") == []


def test_sale_rejects_insufficient_stock_without_partial_writes(
    client, admin_headers, make_product
):
    product = make_product(stock_quantity=1, sale_price=10.0)

    response = _sell(client, admin_headers, items=[{"product_id": product["id"], "quantity": 2}])

    assert response.status_code == 400
    assert client.get("/api/sales", headers=admin_headers).json() == []
    products = client.get("/api/products", headers=admin_headers).json()
    assert products[0]["stock_quantity"] == 1


def test_sale_reserves_stock_across_duplicate_lines(client, admin_headers, make_product):
    product = make_product(stock_quantity=10, sale_price=20.0)

    too_much = _sell(
        client,
        admin_headers,
        items=[
            {"product_id": product["id"], "quantity": 6},
            {"product_id": product["id"], "quantity": 6},
        ],
    )
    assert too_much.status_code == 400

    exact = _sell(
        client,
        admin_headers,
        items=[
            {"product_id": product["id"], "quantity": 6},
            {"product_id": product["id"], "quantity": 4},
        ],
    )
    assert exact.status_code == 201, exact.text
    assert exact.json()["total"] == 200.0

    products = client.get("/api/products", headers=admin_headers).json()
    assert products[0]["stock_quantity"] == 0


def test_sale_accepts_custom_unit_price(client, admin_headers, make_product):
    product = make_product(sale_price=20.0, cost_price=8.0)

    response = _sell(
        client,
        admin_headers,
        items=[{"product_id": product["id"], "quantity": 2, "unit_price": 15.0}],
    )

    assert response.status_code == 201
    assert response.json()["total"] == 30.0
    assert response.json()["total_cost"] == 16.0


def test_sale_discount_cannot_exceed_total(client, admin_headers, make_product):
    product = make_product(sale_price=20.0)

    response = _sell(
        client,
        admin_headers,
        discount=25,
        items=[{"product_id": product["id"], "quantity": 1}],
    )

    assert response.status_code == 400


def test_sale_fee_cannot_exceed_total(client, admin_headers, make_product):
    product = make_product(sale_price=20.0)

    response = _sell(
        client,
        admin_headers,
        fee_amount=25,
        items=[{"product_id": product["id"], "quantity": 1}],
    )

    assert response.status_code == 400


def test_sale_rejects_unknown_customer_and_product(client, admin_headers, make_product):
    product = make_product()

    unknown_customer = _sell(
        client,
        admin_headers,
        customer_id=9999,
        items=[{"product_id": product["id"], "quantity": 1}],
    )
    unknown_product = _sell(
        client, admin_headers, items=[{"product_id": 9999, "quantity": 1}]
    )

    assert unknown_customer.status_code == 404
    assert unknown_product.status_code == 404


def test_sale_rejects_inactive_product(client, admin_headers, make_product):
    product = make_product()

    client.put(
        f"/api/products/{product['id']}", json={"is_active": False}, headers=admin_headers
    )
    response = _sell(client, admin_headers, items=[{"product_id": product["id"], "quantity": 1}])

    assert response.status_code == 404


def test_sale_requires_at_least_one_item(client, admin_headers):
    assert _sell(client, admin_headers, items=[]).status_code == 422


def test_sale_endpoints_require_authentication(client):
    assert client.get("/api/sales").status_code == 401
    assert client.post("/api/sales", json={"items": []}).status_code == 401


def test_sale_items_unknown_sale_returns_404(client, admin_headers):
    assert client.get("/api/sales/9999/items", headers=admin_headers).status_code == 404
