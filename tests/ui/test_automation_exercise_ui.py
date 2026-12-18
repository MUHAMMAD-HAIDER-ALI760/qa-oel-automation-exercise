import csv
import os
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
    options.page_load_strategy = "eager"

    # In GitHub Actions these come from the setup-chrome step; locally we fall back to PATH
    chrome_bin = (
        os.getenv("CHROME_BIN")
        or shutil.which("google-chrome")
        or shutil.which("chromium")
        or shutil.which("chromium-browser")
    )
    if chrome_bin:
        options.binary_location = chrome_bin

    driver_bin = os.getenv("CHROMEDRIVER_BIN")
    service = Service(driver_bin) if driver_bin else Service()

    drv = webdriver.Chrome(service=service, options=options)
    drv.set_page_load_timeout(60)
    drv.implicitly_wait(5)
    yield drv
    drv.quit()


def js_click(driver, element):
    """Click via JavaScript so ad overlays on the site can't intercept the click."""
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    driver.execute_script("arguments[0].click();", element)


def test_search_valid_product(driver):
    wait = WebDriverWait(driver, 20)
    driver.get(f"{BASE_URL}/products")
    search_box = wait.until(EC.visibility_of_element_located((By.ID, "search_product")))
    search_box.clear()
    search_box.send_keys("Blue Top")
    js_click(driver, driver.find_element(By.ID, "submit_search"))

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
    js_click(driver, driver.find_element(By.CSS_SELECTOR, "button.cart"))

    view_cart = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "#cartModal a[href='/view_cart']")))
    js_click(driver, view_cart)

    cart_row = wait.until(EC.visibility_of_element_located((By.ID, "product-1")))
    assert "1" in cart_row.find_element(By.CSS_SELECTOR, ".cart_quantity").text
    assert "Rs. 500" in cart_row.find_element(By.CSS_SELECTOR, ".cart_total").text


@pytest.mark.parametrize("row", load_login_data())
def test_login_data_driven_csv(driver, row):
    wait = WebDriverWait(driver, 20)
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
        err = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".login-form form p")))
        assert expected in err.text
    else:
        # Invalid email format -> browser's HTML5 validation blocks submit
        assert email_input.get_attribute("validationMessage") != ""
