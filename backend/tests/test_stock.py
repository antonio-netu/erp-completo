def _move(client, headers, product_id, movement_type, quantity, reason="Ajuste de teste"):
    return client.post(
        "/api/stock/movements",
        json={
            "product_id": product_id,
            "movement_type": movement_type,
            "quantity": quantity,
            "reason": reason,
        },
        headers=headers,
    )


def test_stock_entry_and_exit(client, admin_headers, make_product):
    product = make_product(stock_quantity=5)

    entry = _move(client, admin_headers, product["id"], "entrada", 3)
    exit_ = _move(client, admin_headers, product["id"], "saida", 4)

    assert entry.status_code == 201, entry.text
    assert entry.json()["stock_quantity"] == 8
    assert exit_.status_code == 201, exit_.text
    assert exit_.json()["stock_quantity"] == 4

    listed = client.get("/api/products", headers=admin_headers).json()
    assert listed[0]["stock_quantity"] == 4


def test_stock_exit_cannot_exceed_balance(client, admin_headers, make_product):
    product = make_product(stock_quantity=2)

    response = _move(client, admin_headers, product["id"], "saida", 3)

    assert response.status_code == 400
    assert "insuficiente" in response.json()["detail"].lower()

    listed = client.get("/api/products", headers=admin_headers).json()
    assert listed[0]["stock_quantity"] == 2


def test_stock_rejects_invalid_type(client, admin_headers, make_product):
    product = make_product()

    response = _move(client, admin_headers, product["id"], "transferencia", 1)

    assert response.status_code == 400


def test_stock_rejects_unknown_product(client, admin_headers):
    response = _move(client, admin_headers, 9999, "entrada", 1)

    assert response.status_code == 404


def test_stock_requires_positive_quantity_and_reason(client, admin_headers, make_product):
    product = make_product()

    zero = _move(client, admin_headers, product["id"], "entrada", 0)
    no_reason = _move(client, admin_headers, product["id"], "entrada", 1, reason="x")

    assert zero.status_code == 422
    assert no_reason.status_code == 422


def test_stock_history_registers_both_movements(client, admin_headers, make_product):
    product = make_product(stock_quantity=0)

    _move(client, admin_headers, product["id"], "entrada", 5, reason="Compra avulsa")
    _move(client, admin_headers, product["id"], "saida", 2, reason="Perda")

    movements = client.get("/api/stock/movements", headers=admin_headers).json()

    assert len(movements) == 2
    assert {movement["reason"] for movement in movements} == {"Compra avulsa", "Perda"}
