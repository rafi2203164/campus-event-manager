"""Selenium UI test: a real browser registers a user and logs in."""
import threading

import pytest
from werkzeug.serving import make_server

from app import create_app

selenium = pytest.importorskip("selenium")
from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402


@pytest.fixture
def live_server(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "ui.db")})
    server = make_server("127.0.0.1", 5055, app)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    yield "http://127.0.0.1:5055"
    server.shutdown()
    thread.join()


@pytest.fixture
def browser():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    try:
        driver = webdriver.Chrome(options=options)
    except Exception:
        pytest.skip("Chrome is not available on this machine")
    yield driver
    driver.quit()


def submit(browser):
    browser.find_element(By.CSS_SELECTOR, "button[type=submit]").click()


def test_user_can_register_and_log_in(live_server, browser):
    browser.get(live_server + "/register")
    browser.find_element(By.NAME, "name").send_keys("Rafi")
    browser.find_element(By.NAME, "email").send_keys("rafi@example.com")
    browser.find_element(By.NAME, "password").send_keys("secret123")
    submit(browser)
    assert "Registration successful" in browser.page_source

    browser.find_element(By.NAME, "email").send_keys("rafi@example.com")
    browser.find_element(By.NAME, "password").send_keys("secret123")
    submit(browser)

    assert "Dashboard" in browser.page_source
    assert "Rafi" in browser.page_source
