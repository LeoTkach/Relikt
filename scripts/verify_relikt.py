#!/usr/bin/env python3
import http.cookiejar
import re
import urllib.error
import urllib.parse
import urllib.request

base = "http://localhost:8000"
paths = [
    "/",
    "/catalog/",
    "/catalog/?sort=price_asc&price_min=1000",
    "/catalog/omega-seamaster-60/",
    "/accounts/login/",
    "/static/css/tokens.css",
    "/static/css/relikt.css",
]
for path in paths:
    with urllib.request.urlopen(base + path) as r:
        print(r.status, path)

home = urllib.request.urlopen(base + "/").read().decode()
assert re.findall(r'class="brand"[^>]*>([^<]+)', home) == ["Relikt"]
assert "Relikt" not in re.findall(r"<h1>([^<]+)</h1>", home)[0]
assert "hero-watch" in home and "tokens.css" in home

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
login = op.open(base + "/accounts/login/").read().decode()
csrf = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', login).group(1)
req = urllib.request.Request(
    base + "/accounts/login/",
    data=urllib.parse.urlencode(
        {"username": "buyer", "password": "relikt123", "csrfmiddlewaretoken": csrf}
    ).encode(),
    headers={"Referer": base + "/accounts/login/"},
)
op.open(req)
acc = op.open(base + "/account/").read().decode()
assert 'class="eyebrow"' in acc and "Кабінет" in acc
wish = op.open(base + "/account/wishlist/").read().decode()
assert "Обране" in wish

# order flow
detail = op.open(base + "/catalog/tissot-seastar/").read().decode()
csrf = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', detail).group(1)
req = urllib.request.Request(
    base + "/catalog/tissot-seastar/order/",
    data=urllib.parse.urlencode({"quantity": "1", "csrfmiddlewaretoken": csrf}).encode(),
    headers={"Referer": base + "/catalog/tissot-seastar/"},
)
resp = op.open(req)
print("order ->", resp.geturl())
assert "/account/orders/" in resp.geturl(), resp.geturl()

tok = open("static/css/tokens.css", encoding="utf-8").read()
assert "--color-eyebrow: var(--brass-800)" in tok
css = open("static/css/relikt.css", encoding="utf-8").read()
assert ".lot," in css
assert re.search(r"\.lot\s*\{[^}]*border-left", css) is None
print("ALL CHECKS PASSED")
