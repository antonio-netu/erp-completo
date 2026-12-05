from datetime import date

import pytest


def _month(offset: int = 0) -> str:
    year, month = date.today().year, date.today().month - offset
    while month <= 0:
        month += 12
        year -= 1
    return f"{year:04d}-{month:02d}"


def test_create_goal_with_zero_achieved(client, admin_headers):
    response = client.post(
        "/api/goals",
        json={"month": _month(), "target_amount": 5000},
        headers=admin_headers,
    )

    assert response.status_code == 201, response.text
    goal = response.json()
    assert goal["month"] == _month()
    assert goal["target_amount"] == 5000
    assert goal["achieved"] == 0
    assert isinstance(goal["id"], int)

    listed = client.get("/api/goals", headers=admin_headers).json()
    assert [g["month"] for g in listed] == [_month()]


def test_goal_achieved_counts_sales_of_the_month(client, admin_headers, make_product):
    product = make_product(sale_price=100.0, stock_quantity=20)
    client.post(
        "/api/sales",
        json={"items": [{"product_id": product["id"], "quantity": 2}]},
        headers=admin_headers,
    )
    client.post(
        "/api/goals",
        json={"month": _month(), "target_amount": 500},
        headers=admin_headers,
    )
    client.post(
        "/api/goals",
        json={"month": _month(1), "target_amount": 500},
        headers=admin_headers,
    )

    listed = {g["month"]: g for g in client.get("/api/goals", headers=admin_headers).json()}

    assert listed[_month()]["achieved"] == 200.0
    assert listed[_month(1)]["achieved"] == 0


def test_duplicate_month_returns_409(client, admin_headers):
    payload = {"month": _month(), "target_amount": 1000}
    assert client.post("/api/goals", json=payload, headers=admin_headers).status_code == 201

    response = client.post("/api/goals", json=payload, headers=admin_headers)

    assert response.status_code == 409
    assert "meta" in response.json()["detail"].lower()


@pytest.mark.parametrize("month", ["2026-13", "2026-1", "dezembro", ""])
def test_invalid_month_returns_422(client, admin_headers, month):
    response = client.post(
        "/api/goals",
        json={"month": month, "target_amount": 1000},
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_non_positive_target_returns_422(client, admin_headers):
    response = client.post(
        "/api/goals",
        json={"month": _month(), "target_amount": 0},
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_update_goal_target_and_month(client, admin_headers):
    goal = client.post(
        "/api/goals",
        json={"month": _month(), "target_amount": 1000},
        headers=admin_headers,
    ).json()

    response = client.put(
        f"/api/goals/{goal['id']}",
        json={"month": _month(1), "target_amount": 2500},
        headers=admin_headers,
    )

    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["month"] == _month(1)
    assert updated["target_amount"] == 2500
    assert updated["achieved"] == 0


def test_update_to_existing_month_returns_409(client, admin_headers):
    first = client.post(
        "/api/goals", json={"month": _month(), "target_amount": 1000}, headers=admin_headers
    ).json()
    client.post(
        "/api/goals", json={"month": _month(1), "target_amount": 1000}, headers=admin_headers
    )

    response = client.put(
        f"/api/goals/{first['id']}",
        json={"month": _month(1), "target_amount": 1500},
        headers=admin_headers,
    )

    assert response.status_code == 409


def test_update_unknown_goal_returns_404(client, admin_headers):
    response = client.put(
        "/api/goals/9999",
        json={"month": _month(), "target_amount": 1000},
        headers=admin_headers,
    )

    assert response.status_code == 404


def test_delete_goal(client, admin_headers):
    goal = client.post(
        "/api/goals", json={"month": _month(), "target_amount": 1000}, headers=admin_headers
    ).json()

    response = client.delete(f"/api/goals/{goal['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert client.get("/api/goals", headers=admin_headers).json() == []
    assert client.delete(f"/api/goals/{goal['id']}", headers=admin_headers).status_code == 404


def test_goals_require_authentication(client):
    assert client.get("/api/goals").status_code == 401
    assert client.post("/api/goals", json={"month": _month(), "target_amount": 1}).status_code == 401
    assert client.put("/api/goals/1", json={"month": _month(), "target_amount": 1}).status_code == 401
    assert client.delete("/api/goals/1").status_code == 401
