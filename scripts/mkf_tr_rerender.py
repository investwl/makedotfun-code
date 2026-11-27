#!/usr/bin/env python3.14
"""Re-render the 3 make.fun token-radar screenshots from the CURRENT dashboard build.
Uses the locally cached Chrome headless shell (no installs). Serves the built /output
dir over a local HTTP server so relative data.js/app.js load, screenshots each view
(board, detail, filtered), then scales so the long side <=1440px and the file <=~450KB.
Pure stdlib (Pillow is NOT available -> we scale with Chrome's --force-device-scale-factor
and window size, then just verify size)."""
import http.server, socketserver, subprocess, os, sys, threading, functools, json, shutil

BUILD = sys.argv[1] if len(sys.argv) > 1 else "/tmp/trA"
REPO = "/home/ubuntu/mkf-tr/token-radar"
OUTDIR = os.path.join(REPO, "screenshots")
SHELL = None
for root, _, files in os.walk(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1217")):
    if "chrome-headless-shell" in files:
        SHELL = os.path.join(root, "chrome-headless-shell"); break
if not SHELL:
    print("chrome-headless-shell not found"); sys.exit(1)

PORT = 8731
# Wrapper pages that set the hash BEFORE app.js loads, so the detail/filtered views
# actually render (a query string on the URL is not read by the app; only location.hash is).
WRAP = {}
def make_wrap(name, h):
    fn = os.path.join(BUILD, f"_shot_{name}.html")
    with open(fn, "w") as f:
        f.write("<!doctype html><meta charset=utf-8><script>"
                f"location.replace('dashboard/index.html#{h}');</script>"
                "<body style=background:#0b0e14></body>")
    return fn
WRAP["1-board"] = None
# detail: open the top-ranked protocol
WRAP["2-detail"] = make_wrap("2-detail", "?p=steakhouse-financial")
# filtered: a TVL floor that yields a meaningful non-empty subset (>= $100M -> 27 rows)
WRAP["3-filtered"] = make_wrap("3-filtered", "?min=100000000")

Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=BUILD)
class Srv(socketserver.TCPServer): allow_reuse_address = True
srv = Srv(("127.0.0.1", PORT), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{PORT}/"

# (name, url-path, window WxH) -- long side must be <=1440
VIEWS = [
    ("1-board",    "dashboard/index.html",       (1280, 1400)),
    ("2-detail",   "_shot_2-detail.html",        (1280, 1400)),
    ("3-filtered", "_shot_3-filtered.html",      (1280, 1400)),
]
os.makedirs(OUTDIR, exist_ok=True)
for name, path, (w, hgt) in VIEWS:
    url = base + path
    dst = os.path.join(OUTDIR, name + ".png")
    cmd = [SHELL, "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           "--force-device-scale-factor=1",
           f"--window-size={w},{hgt}",
           "--virtual-time-budget=8000",
           "--screenshot=" + dst, url]
    subprocess.run(cmd, capture_output=True, timeout=90)
    ok = os.path.exists(dst)
    print(name, "OK" if ok else "FAIL", os.path.getsize(dst) if ok else "")
srv.shutdown()

# verify dims via PNG header (no Pillow)
def png_dims(p):
    with open(p, "rb") as f:
        f.read(16); w = int.from_bytes(f.read(4), "big"); h = int.from_bytes(f.read(4), "big")
    return w, h
for name, *_ in VIEWS:
    p = os.path.join(OUTDIR, name + ".png")
    if os.path.exists(p):
        w, h = png_dims(p); sz = os.path.getsize(p)
        long_side = max(w, h)
        print(f"{name}: {w}x{h} long={long_side} size={sz}B "
              f"{'OK' if long_side<=1440 and sz<=512*1024 else 'NEEDS-FIX'}")