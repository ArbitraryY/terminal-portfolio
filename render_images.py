#!/usr/bin/env python3
"""Render the link-preview image and icons with headless Chrome.

design/og-card.html -> site/media/og-image.png         (1200x630, shown when the link is shared)
design/icon.html    -> site/media/apple-touch-icon.png (180x180, iOS / Messages icon)
                    -> site/media/favicon.png          (same image, browser tab icon)

The {{...}} values in those files come from content/site.json. Needs Google Chrome or Chromium.
Run python3 build.py afterwards so the page links the new images.
"""
import html
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
JOBS = [
    ("design/og-card.html", 1200, 630, ["site/media/og-image.png"]),
    ("design/icon.html", 180, 180, ["site/media/apple-touch-icon.png", "site/media/favicon.png"]),
]
CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
]


def find_chrome():
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    for c in CANDIDATES:
        path = c if os.path.isabs(c) else shutil.which(c)
        if path and os.path.exists(path):
            return path
    sys.exit("Chrome/Chromium not found. Install it or set CHROME=/path/to/chrome.")


def values():
    """Text, colors (the default scheme) and font for the {{...}} placeholders, from content/site.json."""
    sys.path.insert(0, ROOT)
    import build  # reuse its scheme and font tables so the images match the site
    c = build.load_json()
    o = c.get("owner", {})
    schemes, default = build.schemes_of(c)
    colors = dict((s[0], s[2]) for s in schemes)[default]
    fam, stack = build.FONTS[build.font_of(c)]
    if build.errors:
        sys.exit("Fix content/site.json first:\n  " + "\n  ".join(build.errors))
    user = o.get("promptUser") or (o.get("name") or "guest").split()[0].lower()
    v = {"HANDLE": o.get("handle", ""), "NAME": o.get("name", ""), "TAGLINE": o.get("tagline", ""),
         "SHELL": o.get("shell", "zsh"), "PS1": f"{user}@{o.get('handle', '')}", "ICON": c.get("icon", ">_")}
    v = {k: html.escape(str(x)) for k, x in v.items()}
    v.update({k.upper().replace("-", "_"): colors[k] for k in ("bg", "panel", "border", "dot", "accent", "text", "muted", "bright")})
    v["FONT_STACK"] = stack
    v["FONT_LINK"] = (f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={fam}&display=swap">'
                      if fam else "")
    return v


def render(chrome, src, w, h, out, vals):
    page = open(os.path.join(ROOT, src), encoding="utf-8").read()
    for k, x in vals.items():
        page = page.replace("{{" + k + "}}", x)
    with tempfile.TemporaryDirectory() as tmp:
        filled = os.path.join(tmp, "page.html")
        open(filled, "w", encoding="utf-8").write(page)
        subprocess.run([
            chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            f"--user-data-dir={os.path.join(tmp, 'profile')}", f"--window-size={w},{h}",
            "--virtual-time-budget=5000",  # let the web font load
            "--force-device-scale-factor=1", f"--screenshot={os.path.join(ROOT, out)}",
            "file://" + filled,
        ], check=True, capture_output=True)


def main():
    chrome, vals = find_chrome(), values()
    os.makedirs(os.path.join(ROOT, "site", "media"), exist_ok=True)
    for src, w, h, outs in JOBS:
        render(chrome, src, w, h, outs[0], vals)
        for extra in outs[1:]:
            shutil.copyfile(os.path.join(ROOT, outs[0]), os.path.join(ROOT, extra))
        print(f"{src} -> {', '.join(outs)}")


if __name__ == "__main__":
    main()
