import time
import requests

API_BASE = "https://automationexercise.com/api"
TIMEOUT = 15
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/140.0.0.0 Safari/537.36"
}


def _request_json(path, params=None, data=None, method="GET"):
    start = time.perf_counter()
    if method == "GET":
        resp = requests.get(f"{API_BASE}{path}", params=params, headers=HEADERS, timeout=TIMEOUT)
    else:
        resp = requests.post(f"{API_BASE}{path}", data=data, headers=HEADERS, timeout=TIMEOUT)
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert resp.status_code == 200
    assert elapsed_ms < 8000, f"Response too slow: {elapsed_ms:.0f} ms"
    return resp.json(), elapsed_ms


def test_api_01_products_list_schema_and_fields():
    data, _ = _request_json("/productsList")
    assert data.get("responseCode") == 200
    assert isinstance(data.get("products"), list) and len(data["products"]) > 0
    first = data["products"][0]
    for key in ("id", "name", "price", "brand", "category"):
        assert key in first


def test_api_02_products_list_contains_blue_top_matching_ui():
    data, _ = _request_json("/productsList")
    matches = [p for p in data["products"] if p.get("id") == 1]
    assert len(matches) == 1
    assert matches[0]["name"] == "Blue Top"
    assert matches[0]["price"] == "Rs. 500"


def test_api_03_brands_list_schema():
    data, _ = _request_json("/brandsList")
    assert data.get("responseCode") == 200
    assert isinstance(data.get("brands"), list) and len(data["brands"]) > 0
    assert "brand" in data["brands"][0]


def test_api_04_search_product_top():
    data, _ = _request_json("/searchProduct", data={"search_product": "top"}, method="POST")
    assert data.get("responseCode") == 200
    assert any("Top" in p.get("name", "") for p in data.get("products", []))


def test_api_05_search_product_missing_param_negative():
    data, _ = _request_json("/searchProduct", data={}, method="POST")
    assert data.get("responseCode") in (400, 200)
    assert "message" in data


def test_api_06_verify_login_invalid_credentials():
    data, _ = _request_json(
        "/verifyLogin",
        data={"email": "sqa.oel.user01@example.com", "password": "WrongPass999"},
        method="POST",
    )
    assert data.get("responseCode") == 404
    assert "not found" in data.get("message", "").lower()


def test_api_07_verify_login_missing_email_negative():
    data, _ = _request_json("/verifyLogin", data={"password": "AnyPassword123"}, method="POST")
    assert data.get("responseCode") == 400
    assert "message" in data


def test_api_08_get_user_detail_by_nonexistent_email():
    data, _ = _request_json("/getUserDetailByEmail", params={"email": "doesnotexist_oel@example.com"})
    assert data.get("responseCode") in (404, 200)
    assert "message" in data or "user" in data
