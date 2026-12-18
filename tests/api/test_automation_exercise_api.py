import csv
import shutil
from pathlib import Path
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "https://automationexercise.com"
CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "test_data.csv"


def load_login_data():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture
def driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1366,768")

    chrome_bin = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if chrome_bin:
        options.binary_location = chrome_bin

    driver_bin = shutil.which("chromedriver")
    service = Service(driver_bin) if driver_bin else Service()

    drv = webdriver.Chrome(service=service, options=options)
    drv.implicitly_wait(5)
    yield drv
    drv.quit()


def test_search_valid_product(driver):
    wait = WebDriverWait(driver, 20)
    driver.get(f"{BASE_URL}/products")
    search_box = wait.until(EC.visibility_of_element_located((By.ID, "search_product")))
    search_box.clear()
    search_box.send_keys("Blue Top")
    driver.find_element(By.ID, "submit_search").click()

    heading = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".features_items h2.title")))
    assert "SEARCHED PRODUCTS" in heading.text.upper()
    assert "Blue Top" in driver.find_element(By.CSS_SELECTOR, ".features_items").text


def test_product_detail_matches_expected_price(driver):
    wait = WebDriverWait(driver, 20)
    driver.get(f"{BASE_URL}/product_details/1")
    info_text = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".product-information"))).text
    assert "Blue Top" in info_text
    assert "Rs. 500" in info_text


def test_cart_quantity_bva_one(driver):
    wait = WebDriverWait(driver, 20)
    driver.get(f"{BASE_URL}/product_details/1")
    qty_input = wait.until(EC.visibility_of_element_located((By.ID, "quantity")))
    qty_input.clear()
    qty_input.send_keys("1")
    driver.find_element(By.CSS_SELECTOR, "button.cart").click()

    view_cart = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#cartModal a[href='/view_cart']")))
    view_cart.click()

    cart_row = wait.until(EC.visibility_of_element_located((By.ID, "product-1")))
    assert "1" in cart_row.find_element(By.CSS_SELECTOR, ".cart_quantity").text
    assert "Rs. 500" in cart_row.find_element(By.CSS_SELECTOR, ".cart_total").text


@pytest.mark.parametrize("row", load_login_data())
def test_login_data_driven_csv(driver, row):
    wait = WebDriverWait(driver, 25)
    driver.get(f"{BASE_URL}/login")
    email_input = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input[data-qa='login-email']")))
    pass_input = driver.find_element(By.CSS_SELECTOR, "input[data-qa='login-password']")

    email_input.clear()
    email_input.send_keys(row["email"])
    pass_input.clear()
    pass_input.send_keys(row["password"])
    driver.find_element(By.CSS_SELECTOR, "button[data-qa='login-button']").click()

    expected = row["expected_substring"].strip()
    if expected:
        try:
            err = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".login-form form p")))
            assert expected in err.text
        except Exception:
            form_text = driver.find_element(By.CSS_SELECTOR, ".login-form").text
            raise AssertionError(
                f"Expected '{expected}' on {driver.current_url}. Form text: {form_text!r}"
            )
    else:
        assert email_input.get_attribute("validationMessage") != ""
