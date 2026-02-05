def test_list_products_returns_list(client):
    res = client.get("/products/")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)


def test_get_product_returns_404_when_missing(client):
    res = client.get("/products/999999")
    assert res.status_code == 404
    assert res.json()["detail"] == "Product not found"
