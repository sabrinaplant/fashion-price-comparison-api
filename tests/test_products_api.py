def test_list_products_returns_list(client):
    res = client.get("/products/")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)


def test_get_product_returns_404_when_missing(client):
    res = client.get("/products/999999")
    assert res.status_code == 404
    assert res.json()["detail"] == "Product not found"


def test_products_response_structure(client):
    res = client.get("/products/")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)

    # Only check keys if at least one product exists
    if len(data) > 0:
        p = data[0]
        assert "id" in p
        assert "retailer" in p
        assert "name" in p
        assert "category" in p
        assert "material" in p
        assert "product_url" in p
        assert "brand" in p


def test_create_product_returns_id(client):
    payload = {
        "retailer": "Test Retailer",
        "name": "Test Product",
        "category": "Tops",
        "material": "100% Cotton",
        "product_url": "https://example.com/test-product",
        "brand": "Test Brand",
    }
    res = client.post("/products/", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert "id" in body
    assert isinstance(body["id"], int)


def test_update_product_changes_fields(client):
    # 1) Create
    payload = {
        "retailer": "Test Retailer",
        "name": "Original Name",
        "category": "Tops",
        "material": "100% Cotton",
        "product_url": "https://example.com/test-product-update",
        "brand": "Test Brand",
    }
    create_res = client.post("/products/", json=payload)
    product_id = create_res.json()["id"]

    # 2) Update (my PUT uses query params)
    update_res = client.put(
        f"/products/{product_id}",
        params={"name": "Updated Name", "material": "80% Cotton 20% Polyester"},
    )
    assert update_res.status_code == 200

    # 3) Get and verify
    get_res = client.get(f"/products/{product_id}")
    assert get_res.status_code == 200
    product = get_res.json()
    assert product["name"] == "Updated Name"
    assert product["material"] == "80% Cotton 20% Polyester"


def test_delete_product_removes_record(client):
    # 1) Create
    payload = {
        "retailer": "Test Retailer",
        "name": "To Be Deleted",
        "category": "Other",
        "material": None,
        "product_url": "https://example.com/test-product-delete",
        "brand": "Test Brand",
    }
    create_res = client.post("/products/", json=payload)
    product_id = create_res.json()["id"]

    # 2) Delete
    delete_res = client.delete(f"/products/{product_id}")
    assert delete_res.status_code == 200

    # 3) Confirm gone
    get_res = client.get(f"/products/{product_id}")
    assert get_res.status_code == 404
