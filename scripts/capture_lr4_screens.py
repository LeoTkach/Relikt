#!/usr/bin/env python3
"""Capture LR4 report screenshots from the running Relikt site."""

from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "screenshots"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    shots: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1440, "height": 1100},
            device_scale_factor=2,
            locale="uk-UA",
        )
        page = context.new_page()

        def go(url: str) -> None:
            page.goto(url, wait_until="domcontentloaded", timeout=20000)
            page.wait_for_timeout(800)

        def snap(name: str, *, full: bool = True) -> None:
            path = OUT / name
            page.screenshot(path=str(path), full_page=full)
            shots.append(path.name)
            print("saved", path.name, "->", page.url)

        def login(username: str, password: str) -> None:
            # Establish CSRF cookie, then POST through request context so the
            # browser context receives the sessionid regardless of form JS.
            go(f"{BASE}/accounts/login/")
            token = page.locator('input[name="csrfmiddlewaretoken"]').first.input_value()
            resp = context.request.post(
                f"{BASE}/accounts/login/",
                form={
                    "username": username,
                    "password": password,
                    "csrfmiddlewaretoken": token,
                },
                headers={
                    "Referer": f"{BASE}/accounts/login/",
                    "Origin": BASE,
                },
                max_redirects=0,
            )
            print("login", username, "status", resp.status)
            go(f"{BASE}/account/overview/")
            if "/accounts/login" in page.url:
                raise RuntimeError(f"login failed for {username}: landed on {page.url}")
            print("session ok", username, page.url)

        def logout() -> None:
            go(f"{BASE}/")
            form = page.locator("form.nav-logout")
            if not form.count():
                return
            token = form.locator('input[name="csrfmiddlewaretoken"]').input_value()
            context.request.post(
                f"{BASE}/accounts/logout/",
                form={"csrfmiddlewaretoken": token},
                headers={"Referer": f"{BASE}/", "Origin": BASE},
                max_redirects=5,
            )
            go(f"{BASE}/")

        go(f"{BASE}/")
        snap("ris1_landing.png")

        go(
            f"{BASE}/catalog/?q=omega&category=mehanika&sort=price_asc"
            "&price_min=1000&price_max=50000"
        )
        snap("ris2_catalog_filters.png")

        go(f"{BASE}/catalog/poljot-sturmanskie/")
        snap("ris3_product_reviews.png")

        go(f"{BASE}/accounts/login/")
        snap("ris4_login.png", full=False)

        go(f"{BASE}/accounts/register/")
        snap("ris5_register.png", full=False)

        login("buyer", "relikt123")
        go(f"{BASE}/account/overview/")
        snap("ris6_dashboard_overview.png")

        go(f"{BASE}/account/orders/")
        snap("ris7_dashboard_orders.png")

        logout()
        login("staff", "relikt123")
        go(f"{BASE}/account/logs/")
        snap("ris8_staff_logs.png")

        browser.close()

    print("DONE", len(shots), "files")


if __name__ == "__main__":
    main()
