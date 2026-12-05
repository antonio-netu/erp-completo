def _create_entry(client, headers, **payload):
    body = {"kind": "despesa", "description": "Conta de teste", "amount": 50.0}
    body.update(payload)
    return client.post("/api/finance", json=body, headers=headers)


def test_create_manual_entries_and_filter_by_kind(client, admin_headers):
    revenue = _create_entry(client, admin_headers, kind="receita", amount=100.0)
    expense = _create_entry(client, admin_headers, kind="despesa", amount=40.0)

    assert revenue.status_code == 201, revenue.text
    assert expense.status_code == 201, expense.text

    only_revenue = client.get("/api/finance?kind=receita", headers=admin_headers).json()
    assert [entry["kind"] for entry in only_revenue] == ["receita"]

    invalid_filter = client.get("/api/finance?kind=outro", headers=admin_headers).json()
    assert len(invalid_filter) == 2


def test_finance_rejects_invalid_kind_and_amount(client, admin_headers):
    assert _create_entry(client, admin_headers, kind="transferencia").status_code == 400
    assert _create_entry(client, admin_headers, amount=-10).status_code == 422
    assert _create_entry(client, admin_headers, amount=0).status_code == 422


def test_pay_entry(client, admin_headers):
    entry = _create_entry(client, admin_headers, paid=False).json()
    assert entry["paid"] is False

    response = client.patch(f"/api/finance/{entry['id']}/pay", headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["paid"] is True
    assert client.patch("/api/finance/9999/pay", headers=admin_headers).status_code == 404


def test_delete_manual_entry(client, admin_headers):
    entry = _create_entry(client, admin_headers).json()

    response = client.delete(f"/api/finance/{entry['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert client.get("/api/finance", headers=admin_headers).json() == []
    assert client.delete("/api/finance/9999", headers=admin_headers).status_code == 404


def test_cannot_delete_entry_generated_by_sale(client, admin_headers, make_product):
    product = make_product(stock_quantity=1)
    sale = client.post(
        "/api/sales",
        json={"items": [{"product_id": product["id"], "quantity": 1}]},
        headers=admin_headers,
    )
    assert sale.status_code == 201

    entries = client.get("/api/finance", headers=admin_headers).json()
    sale_entry = next(entry for entry in entries if entry["source_type"] == "sale")

    response = client.delete(f"/api/finance/{sale_entry['id']}", headers=admin_headers)

    assert response.status_code == 400


def test_finance_requires_auth(client):
    assert client.get("/api/finance").status_code == 401
    assert client.post("/api/finance", json={"kind": "receita", "description": "x", "amount": 1}).status_code == 401
