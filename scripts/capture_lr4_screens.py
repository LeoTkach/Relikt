#!/usr/bin/env python3
"""Capture LR4 report screenshots: viewport only, no full-page stitches."""

from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "screenshots"
VIEWPORT = {"width": 1440, "height": 900}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    shots: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="chrome")
        context = browser.new_context(
            viewport=VIEWPORT,
            device_scale_factor=2,
            locale="uk-UA",
        )
        page = context.new_page()

        def go(url: str) -> None:
            page.goto(url, wait_until="networkidle", timeout=25000)
            page.wait_for_timeout(700)

        def snap(name: str) -> None:
            path = OUT / name
            page.screenshot(path=str(path), full_page=False)
            shots.append(path.name)
            y = page.evaluate("() => Math.round(window.scrollY)")
            h = page.evaluate("() => document.documentElement.scrollHeight")
            print(f"saved {path.name}  scrollY={y}  docH={h}  -> {page.url}")

        def scroll_y(y: int) -> None:
            page.evaluate("(top) => window.scrollTo(0, top)", y)
            page.wait_for_timeout(450)

        def doc_height() -> int:
            return int(page.evaluate("() => document.documentElement.scrollHeight"))

        def max_scroll() -> int:
            return max(0, doc_height() - VIEWPORT["height"])

        def snap_at_selector(name: str, selector: str, *, nudge: int = 0) -> None:
            page.evaluate(
                """([sel, dy]) => {
                  const el = document.querySelector(sel);
                  if (!el) return;
                  const y = el.getBoundingClientRect().top + window.scrollY + dy;
                  window.scrollTo(0, Math.max(0, y));
                }""",
                [selector, nudge],
            )
            page.wait_for_timeout(450)
            snap(name)

        def snap_sequence(names: list[str]) -> None:
            """Viewport shots from top toward the bottom (evenly spaced, max len(names))."""
            scroll_y(0)
            total = doc_height()
            vh = VIEWPORT["height"]
            overflow = max(0, total - vh)
            # Skip a second frame if it would overlap the first almost entirely.
            if overflow < 280:
                snap(names[0])
                return
            needed = min(len(names), 3 if overflow > vh else 2)
            last = max_scroll()
            positions = (
                [0, last] if needed == 2 else [0, round(last / 2), last]
            )
            for name, y in zip(names[:needed], positions, strict=True):
                scroll_y(y)
                snap(name)

        def login(username: str, password: str) -> None:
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

        go(f"{BASE}/accounts/login/")
        snap("ris1_login.png")

        go(f"{BASE}/accounts/register/")
        snap("ris2_register.png")

        go(f"{BASE}/")
        scroll_y(0)
        snap("ris3_landing.png")
        snap_at_selector("ris3b_landing_mid.png", ".metric-grid-home")
        scroll_y(max_scroll())
        snap("ris3c_landing_lower.png")

        go(
            f"{BASE}/catalog/?q=omega&category=mehanika&sort=price_asc"
            "&price_min=1000&price_max=50000"
        )
        snap("ris4_catalog_filters.png")
        go(f"{BASE}/catalog/")
        snap_sequence(
            [
                "ris4b_catalog_grid.png",
                "ris4c_catalog_pager.png",
            ]
        )

        login("buyer", "relikt123")
        go(f"{BASE}/catalog/poljot-sturmanskie/")
        snap_sequence(
            [
                "ris5_product_reviews.png",
                "ris5b_product_mid.png",
                "ris5c_product_lower.png",
            ]
        )

        go(f"{BASE}/account/overview/")
        snap_sequence(
            [
                "ris6_dashboard_overview.png",
                "ris6b_dashboard_charts.png",
                "ris6c_dashboard_activity.png",
            ]
        )

        go(f"{BASE}/account/orders/")
        snap("ris7_dashboard_orders.png")

        logout()
        login("staff", "relikt123")
        go(f"{BASE}/account/logs/")
        snap_sequence(
            [
                "ris8_staff_logs.png",
                "ris8b_staff_logs_mid.png",
                "ris8c_staff_logs_lower.png",
            ]
        )

        browser.close()

    print("DONE", len(shots), "files")


if __name__ == "__main__":
    main()
