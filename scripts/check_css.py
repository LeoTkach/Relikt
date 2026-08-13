#!/usr/bin/env python3
import re
import urllib.request

html = urllib.request.urlopen("http://localhost:8000/accounts/login/").read().decode()
print("css links:", re.findall(r'href="([^"]+\.css)"', html))
tok = urllib.request.urlopen("http://localhost:8000/static/css/tokens.css").read().decode()
print("eyebrow root:", re.search(r"--color-eyebrow:\s*([^;]+);", tok).group(1))
print("brass-700:", re.search(r"--brass-700:\s*([^;]+);", tok).group(1))
print("login has eyebrow:", 'class="eyebrow"' in html)
rel = urllib.request.urlopen("http://localhost:8000/static/css/relikt.css").read().decode()
m = re.search(r"\.hero-kicker,\s*\.eyebrow\s*\{[\s\S]*?\}", rel)
print("eyebrow rule:\n", m.group(0) if m else "MISSING")
