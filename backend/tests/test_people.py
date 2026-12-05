import pytest

VALID_CPF = "529.982.247-25"
VALID_CNPJ = "11.222.333/0001-81"


@pytest.mark.parametrize(
    "path,default_name",
    [("/api/customers", "Cliente Teste"), ("/api/suppliers", "Fornecedor Teste")],
)
def test_create_and_list_people(client, admin_headers, path, default_name):
    response = client.post(
        path,
        json={
            "name": default_name,
            "document": VALID_CPF,
            "email": "pessoa@teste.com",
            "phone": "11 99999-0000",
            "address": "Rua A, 1",
        },
        headers=admin_headers,
    )

    assert response.status_code == 201, response.text
    person = response.json()
    assert person["name"] == default_name
    assert person["document"] == VALID_CPF

    listed = client.get(path, headers=admin_headers).json()
    assert [item["name"] for item in listed] == [default_name]


@pytest.mark.parametrize("path", ["/api/customers", "/api/suppliers"])
def test_accepts_valid_cnpj(client, admin_headers, path):
    response = client.post(
        path, json={"name": "Empresa Teste", "document": VALID_CNPJ}, headers=admin_headers
    )

    assert response.status_code == 201, response.text
    assert response.json()["document"] == VALID_CNPJ


@pytest.mark.parametrize("path", ["/api/customers", "/api/suppliers"])
@pytest.mark.parametrize("document", ["111", "123.456.789-00", "11.222.333/0001-80"])
def test_invalid_document_is_rejected(client, admin_headers, path, document):
    response = client.post(
        path, json={"name": "Documento Inválido", "document": document}, headers=admin_headers
    )

    assert response.status_code == 422


@pytest.mark.parametrize("path", ["/api/customers", "/api/suppliers"])
@pytest.mark.parametrize(
    "field,value",
    [
        ("email", "sem-arroba"),
        ("email", "pessoa@teste"),
        ("phone", "123"),
        ("phone", "00 99999-0000"),
    ],
)
def test_invalid_contact_is_rejected(client, admin_headers, path, field, value):
    response = client.post(
        path, json={"name": "Contato Inválido", field: value}, headers=admin_headers
    )

    assert response.status_code == 422


@pytest.mark.parametrize("path", ["/api/customers", "/api/suppliers"])
def test_duplicate_document_is_rejected(client, admin_headers, path):
    first = client.post(
        path, json={"name": "Primeiro", "document": VALID_CPF}, headers=admin_headers
    )
    duplicate = client.post(
        path, json={"name": "Segundo", "document": VALID_CPF}, headers=admin_headers
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409


@pytest.mark.parametrize("path", ["/api/customers", "/api/suppliers"])
def test_empty_document_does_not_conflict(client, admin_headers, path):
    first = client.post(path, json={"name": "Sem Doc 1", "document": ""}, headers=admin_headers)
    second = client.post(path, json={"name": "Sem Doc 2", "document": ""}, headers=admin_headers)

    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["document"] is None


@pytest.mark.parametrize("path", ["/api/customers", "/api/suppliers"])
def test_people_require_name_and_auth(client, admin_headers, path):
    assert client.get(path).status_code == 401
    missing_name = client.post(path, json={"name": ""}, headers=admin_headers)
    assert missing_name.status_code == 422
