from datetime import date


def test_reports_summary_after_sale_and_purchase(
    client, admin_headers, make_product, make_supplier
):
    main = make_product(cost_price=10.0, sale_price=50.0, stock_quantity=10, minimum_stock=3)
    low = make_product(cost_price=5.0, sale_price=9.0, stock_quantity=1, minimum_stock=2)
    supplier = make_supplier()

    sale = client.post(
        "/api/sales",
        json={
            "fee_amount": 5,
            "items": [{"product_id": main["id"], "quantity": 2}],
        },
        headers=admin_headers,
    )
    assert sale.status_code == 201, sale.text

    purchase = client.post(
        "/api/purchases",
        json={
            "supplier_id": supplier["id"],
            "items": [{"product_id": main["id"], "quantity": 5, "unit_cost": 12.0}],
        },
        headers=admin_headers,
    )
    assert purchase.status_code == 201, purchase.text

    summary = client.get("/api/reports/summary", headers=admin_headers).json()

    assert summary["products"] == 2
    assert summary["low_stock"] == 1
    assert summary["sales_today"] == 100.0
    assert summary["revenue_paid"] == 100.0
    assert summary["expenses_paid"] == 5.0
    assert summary["cash_balance"] == 95.0
    assert summary["receivable"] == 0.0
    assert summary["payable"] == 60.0
    assert summary["estimated_profit"] == 75.0


def test_dashboard_summary_matches_reports(client, admin_headers, make_product):
    product = make_product(cost_price=10.0, sale_price=50.0, stock_quantity=10, minimum_stock=3)
    make_product(cost_price=5.0, sale_price=9.0, stock_quantity=1, minimum_stock=2)

    client.post(
        "/api/sales",
        json={"items": [{"product_id": product["id"], "quantity": 2}]},
        headers=admin_headers,
    )

    dashboard = client.get("/api/dashboard/summary", headers=admin_headers).json()

    assert dashboard["products_count"] == 2
    assert dashboard["stock_units"] == 9
    assert dashboard["low_stock_count"] == 1
    assert dashboard["sales_today"] == 100.0
    assert dashboard["revenue"] == 100.0
    assert dashboard["expenses"] == 0.0
    assert dashboard["cash_balance"] == 100.0
    assert dashboard["estimated_profit"] == 80.0


def test_low_stock_report_lists_only_products_at_or_below_minimum(
    client, admin_headers, make_product
):
    make_product(sku="OK-1", stock_quantity=10, minimum_stock=3)
    make_product(sku="BAIXO-1", stock_quantity=2, minimum_stock=2)
    make_product(sku="BAIXO-2", stock_quantity=0, minimum_stock=5)

    report = client.get("/api/reports/low-stock", headers=admin_headers).json()

    assert [product["sku"] for product in report] == ["BAIXO-2", "BAIXO-1"]


def test_reports_require_authentication(client):
    assert client.get("/api/reports/summary").status_code == 401
    assert client.get("/api/reports/low-stock").status_code == 401
    assert client.get("/api/reports/sales-series").status_code == 401
    assert client.get("/api/dashboard/summary").status_code == 401


def test_sales_series_rejects_invalid_period(client, admin_headers):
    response = client.get("/api/reports/sales-series?period=semana", headers=admin_headers)

    assert response.status_code == 400


def test_daily_series_is_zero_filled_and_includes_today(client, admin_headers, make_product):
    product = make_product(sale_price=20.0, stock_quantity=10)
    client.post(
        "/api/sales",
        json={"items": [{"product_id": product["id"], "quantity": 2}]},
        headers=admin_headers,
    )

    data = client.get("/api/reports/sales-series?period=day", headers=admin_headers).json()

    assert data["period"] == "day"
    assert len(data["buckets"]) == 30
    assert data["buckets"][-1] == {
        "label": date.today().isoformat(),
        "count": 1,
        "total": 40.0,
    }
    assert all(bucket["count"] == 0 and bucket["total"] == 0 for bucket in data["buckets"][:-1])
    assert data["sales_count"] == 1
    assert data["total"] == 40.0


def test_monthly_and_yearly_series_include_current_bucket(client, admin_headers, make_product):
    product = make_product(sale_price=15.0, stock_quantity=10)
    client.post(
        "/api/sales",
        json={"items": [{"product_id": product["id"], "quantity": 2}]},
        headers=admin_headers,
    )

    monthly = client.get("/api/reports/sales-series?period=month", headers=admin_headers).json()
    yearly = client.get("/api/reports/sales-series?period=year", headers=admin_headers).json()

    assert len(monthly["buckets"]) == 12
    assert monthly["buckets"][-1] == {
        "label": date.today().strftime("%Y-%m"),
        "count": 1,
        "total": 30.0,
    }
    assert len(yearly["buckets"]) == 5
    assert yearly["buckets"][-1] == {"label": str(date.today().year), "count": 1, "total": 30.0}


def test_sales_series_without_sales_returns_zeros(client, admin_headers):
    for period, size in (("day", 30), ("month", 12), ("year", 5)):
        data = client.get(
            f"/api/reports/sales-series?period={period}", headers=admin_headers
        ).json()
        assert len(data["buckets"]) == size
        assert data["sales_count"] == 0
        assert data["total"] == 0
        assert all(bucket["count"] == 0 and bucket["total"] == 0 for bucket in data["buckets"])
