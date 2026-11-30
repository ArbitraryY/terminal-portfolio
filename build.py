#!/usr/bin/env python3
"""Build site/index.html from content/ and src/template.html.

content/site.json        every setting and all project metadata
content/writeups/*.md    optional long-form write-up per project (file name = project slug)
src/template.html        page shell: markup, CSS, renderer and terminal logic

Python 3 standard library only. The build checks the content and fails with a list of
every problem (unknown category, missing image, bad write-up syntax, ...) so a broken
page can't be deployed.

  python3 build.py            build site/index.html
  python3 build.py --minify   also minify it (needs Node: runs html-minifier-terser via npx)
"""
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")
SITE = os.path.join(ROOT, "site")
TEMPLATE = os.path.join(ROOT, "src", "template.html")
OUT = os.path.join(SITE, "index.html")
MINIFIER = "html-minifier-terser@7.2.0"
MINIFY_ARGS = ["--collapse-whitespace", "--remove-comments", "--minify-css", "true", "--minify-js", "true"]

BUILTIN_SCHEMES = {"green": "terminal green", "amber": "amber phosphor", "classic": "red on black"}
THEME_VARS = ["bg", "panel", "border", "dot", "accent", "text", "muted", "bright", "link", "link-hover", "q-hover", "rule"]
FONTS = {  # name -> (Google Fonts family query or None, CSS font stack)
    "JetBrains Mono": ("JetBrains+Mono:wght@400;700;800", "'JetBrains Mono', monospace"),
    "IBM Plex Mono": ("IBM+Plex+Mono:wght@400;700", "'IBM Plex Mono', monospace"),
    "Fira Code": ("Fira+Code:wght@400;700", "'Fira Code', monospace"),
    "Space Mono": ("Space+Mono:wght@400;700", "'Space Mono', monospace"),
    "system": (None, "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"),
}
SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
CATEGORY = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

errors = []


def err(msg):
    errors.append(msg)


# ---------------------------------------------------------------- write-ups (Markdown subset)

INLINE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def segs(text, where):
    """Inline text -> segments. [t](url) is a link, [t](cmd:open x) runs a terminal command."""
    out, pos = [], 0

    def plain(t):  # `inline code` gets code styling; everything else is literal text
        for j, part in enumerate(re.split(r"`([^`]+)`", t)):
            if part:
                out.append({"t": part, "code": True} if j % 2 else {"t": part})

    for m in INLINE.finditer(text):
        if m.start() > pos:
            plain(text[pos:m.start()])
        label, target = m.group(1), m.group(2)
        if target.startswith("cmd:"):
            out.append({"t": label, "run": target[4:].replace("+", " ").strip()})
        else:
            check_url(target, where)
            out.append({"t": label, "href": target})
        pos = m.end()
    if pos < len(text):
        plain(text[pos:])
    return out or [{"t": text}]


def check_url(url, where):
    if url.startswith(("http://", "https://", "mailto:", "#")):
        return
    path = url.lstrip("/").split("#")[0].split("?")[0]
    full = os.path.join(SITE, path)
    if path.endswith("/") or os.path.isdir(full):
        full = os.path.join(full, "index.html")
    if not os.path.isfile(full):
        err(f"{where}: links to /{path}, but site/{os.path.relpath(full, SITE)} doesn't exist")


def parse_writeup(path, slug):
    where = os.path.relpath(path, ROOT)
    lines = open(path, encoding="utf-8").read().splitlines()
    blocks, para, i = [], [], 0

    def flush():
        if para:
            blocks.append({"k": "p", "segs": segs(" ".join(s.strip() for s in para), where)})
            para.clear()

    while i < len(lines):
        line, n = lines[i], i + 1
        s = line.strip()
        loc = f"{where}:{n}"
        if not s:
            flush()
        elif s.startswith("```"):
            flush()
            lang, body, i = s[3:].strip(), [], i + 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i].rstrip("\n"))
                i += 1
            if i >= len(lines):
                err(f"{loc}: code block is never closed with ```")
            blocks.append({"k": "code", "lang": lang or "code", "lines": body})
        elif re.match(r"^#{1,6} ", s):
            flush()
            blocks.append({"k": "h", "segs": segs(s.lstrip("#").strip(), loc)})
        elif re.match(r"^[-*] ", s):
            flush()
            blocks.append({"k": "li", "segs": segs(s[2:].strip(), loc)})
        elif m := re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)$", s):
            flush()
            src = m.group(2).lstrip("/")
            if not src.startswith(("http://", "https://")):
                check_url(src, loc)
                src = "/" + src
            blocks.append({"k": "img", "src": src, "cap": m.group(1), "alt": m.group(1)})
        elif m := re.match(r"^@embed\[([^\]]+)\]\(([^)\s]+)\)$", s):
            flush()
            check_url(m.group(2), loc)
            blocks.append({"k": "embed", "label": m.group(1), "url": m.group(2)})
        elif m := re.match(r"^@frame\[([^\]]+)\]\(([^)\s]+)\)(\{height=(\d+)\})?$", s):
            flush()
            check_url(m.group(2), loc)
            blocks.append({"k": "frame", "title": m.group(1), "url": m.group(2), "h": int(m.group(4) or 420)})
        elif re.match(r"^(\d+[.)] |> |\||<|@)", s):
            err(f"{loc}: unsupported syntax “{s[:40]}”. Use paragraphs, ## headings, - lists, ![caption](media/file), "
                "```code```, @embed[label](url) or @frame[title](/embeds/name/){height=420}")
        else:
            para.append(s)
        i += 1
    flush()
    if not blocks:
        err(f"{where}: write-up is empty")
    return blocks


# ---------------------------------------------------------------- content

def date_key(d):
    m = re.search(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", str(d))
    return tuple(int(x or 0) for x in m.groups()) if m else (0, 0, 0)


def load():
    path = os.path.join(CONTENT, "site.json")
    if not os.path.isfile(path):
        sys.exit("content/site.json not found. Open this folder in Claude Code and ask it to set up the site.")
    try:
        c = json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"content/site.json is not valid JSON: {e}")

    o = c.get("owner", {})
    for k in ("name", "handle"):
        if not o.get(k):
            err(f"site.json: owner.{k} is required")
    o.setdefault("promptUser", (o.get("name") or "guest").split()[0].lower())
    o.setdefault("shell", "zsh")
    o.setdefault("tagline", "")
    o.setdefault("domain", "")

    cats = c.get("categories", [])
    ids = [x.get("id", "") for x in cats]
    for cid in ids:
        if not CATEGORY.match(cid):
            err(f"site.json: category “{cid}” must be lowercase letters/numbers, words joined with hyphens")
    if len(set(ids)) != len(ids):
        err("site.json: duplicate category ids")

    projects = c.get("projects", [])
    seen = set()
    for p in projects:
        where = f"site.json: project “{p.get('slug') or p.get('title') or '?'}”"
        for k in ("slug", "title", "category", "date", "summary"):
            if not p.get(k):
                err(f"{where}: {k} is required")
        if p.get("slug"):
            if not SLUG.match(p["slug"]):
                err(f"{where}: slug must be lowercase, URL-safe (a-z 0-9 . _ -)")
            if p["slug"] in seen:
                err(f"{where}: duplicate slug")
            seen.add(p["slug"])
        if p.get("category") and p["category"] not in ids:
            err(f"{where}: category “{p['category']}” isn't in categories ({', '.join(ids)})")
        for lk in p.get("links", []):
            if not (isinstance(lk, list) and len(lk) == 2):
                err(f"{where}: each link must be [label, url]")
            else:
                check_url(lk[1], where)
    order = c.get("projectOrder", "newest")
    if order in ("newest", "oldest"):
        projects = sorted(projects, key=lambda p: date_key(p.get("date")), reverse=(order == "newest"))
    elif order != "manual":
        err("site.json: projectOrder must be newest, oldest or manual")

    writeups = {}
    wdir = os.path.join(CONTENT, "writeups")
    if os.path.isdir(wdir):
        for f in sorted(os.listdir(wdir)):
            if not f.endswith(".md"):
                continue
            slug = f[:-3]
            if slug not in seen:
                err(f"content/writeups/{f}: no project has the slug “{slug}”")
                continue
            writeups[slug] = parse_writeup(os.path.join(wdir, f), slug)

    resume = (c.get("resume") or "").lstrip("/")
    if resume:
        check_url(resume, "site.json: resume")

    contact = c.get("contact", [])
    for x in contact:
        if not (x.get("label") and x.get("href")):
            err("site.json: each contact entry needs label and href")
        x.setdefault("text", x.get("href", "").replace("mailto:", ""))
    footer = c.get("footer", "contact")
    footer = [{"label": x["label"], "href": x["href"]} for x in contact] if footer == "contact" else (footer or [])

    theme = c.get("theme", {})
    custom = theme.get("custom", {})
    schemes = []
    for sid in theme.get("schemes", ["green", "amber", "classic"]):
        if sid in BUILTIN_SCHEMES:
            schemes.append({"id": sid, "label": BUILTIN_SCHEMES[sid]})
        elif sid in custom:
            missing = [v for v in THEME_VARS if v not in custom[sid].get("vars", {})]
            if missing:
                err(f"site.json: theme.custom.{sid}.vars is missing {', '.join(missing)}")
            schemes.append({"id": sid, "label": custom[sid].get("label", sid)})
        else:
            err(f"site.json: color scheme “{sid}” is neither built in ({', '.join(BUILTIN_SCHEMES)}) nor in theme.custom")
    default = theme.get("default", schemes[0]["id"] if schemes else "green")
    if schemes and default not in [s["id"] for s in schemes]:
        err(f"site.json: theme.default “{default}” isn't one of theme.schemes")
    font = theme.get("font", "JetBrains Mono")
    if font not in FONTS:
        err(f"site.json: theme.font must be one of {', '.join(FONTS)}")
        font = "JetBrains Mono"

    data = {
        "owner": o,
        "whoami": {"lines": c.get("whoami", {}).get("lines", []), "industries": c.get("whoami", {}).get("industries", "")},
        "about": c.get("about", []),
        "resume": resume,
        "contact": contact,
        "footer": footer,
        "categories": cats,
        "projects": [{k: p.get(k) for k in ("slug", "title", "category", "date", "summary", "tools", "links") if p.get(k)} for p in projects],
        "writeups": writeups,
        "theme": {"schemes": schemes, "default": default, "window": theme.get("window", "traffic-lights")},
        "intro": c.get("intro", ["whoami", "help"]),
        "quick": [q for q in c.get("quick", ["help", "ls", "ls categories", "contact", "about", "resume", "clear"])
                  if not (q == "resume" and not resume) and not (q == "about" and not c.get("about"))
                  and not (q == "contact" and not contact)],
        "eggs": {k.lower(): v for k, v in c.get("eggs", {}).items()},
    }
    return data, custom, font


# ---------------------------------------------------------------- page

def head(o, font):
    e = lambda s: html.escape(s or "", quote=True)
    title, desc = o["handle"], o["tagline"] or o["name"]
    url = f"https://{o['domain'].strip('/')}/" if o.get("domain") else ""
    tags = [f"<title>{e(title)}</title>", f'<meta name="description" content="{e(desc)}">',
            f'<meta name="author" content="{e(o["name"])}">', '<meta name="theme-color" content="#07090a">',
            f'<meta property="og:title" content="{e(title)}">', f'<meta property="og:description" content="{e(desc)}">',
            '<meta property="og:type" content="website">', f'<meta property="og:site_name" content="{e(title)}">']
    if url:
        tags += [f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">']
    if os.path.isfile(os.path.join(SITE, "media", "og-image.png")):
        img = (url or "/") + "media/og-image.png"
        tags += [f'<meta property="og:image" content="{img}">', '<meta property="og:image:width" content="1200">',
                 '<meta property="og:image:height" content="630">', '<meta name="twitter:card" content="summary_large_image">']
    for f, rel in (("favicon.png", "icon"), ("apple-touch-icon.png", "apple-touch-icon")):
        if os.path.isfile(os.path.join(SITE, "media", f)):
            tags.append(f'<link rel="{rel}" href="/media/{f}">')
    fam = FONTS[font][0]
    if fam:
        tags += ['<link rel="preconnect" href="https://fonts.googleapis.com">',
                 '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
                 f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={fam}&display=swap">']
    return "\n".join(tags)


def main():
    data, custom, font = load()
    if errors:
        sys.exit("Build failed:\n  " + "\n  ".join(errors))
    o = data["owner"]
    theme_css = "\n".join(
        f':root[data-theme="{sid}"]{{' + ";".join(f"--{k}:{v}" for k, v in spec["vars"].items()) + "}"
        for sid, spec in custom.items() if sid in [s["id"] for s in data["theme"]["schemes"]])
    boot = {"key": (o["handle"] or "site") + "-color", "def": data["theme"]["default"],
            "schemes": [s["id"] for s in data["theme"]["schemes"]]}
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = (open(TEMPLATE, encoding="utf-8").read()
            .replace("{{HEAD}}", head(o, font))
            .replace("{{THEME_BOOT}}", json.dumps(boot))
            .replace("{{THEME_CSS}}", theme_css)
            .replace("{{FONT_STACK}}", FONTS[font][1])
            .replace("{{DATA}}", payload))
    if "--minify" in sys.argv:
        try:
            page = subprocess.run(["npx", "--yes", MINIFIER, *MINIFY_ARGS], input=page, capture_output=True,
                                  text=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError) as e:
            print(f"warning: minify skipped ({MINIFIER} needs Node/npx): {getattr(e, 'stderr', '') or e}", file=sys.stderr)
    os.makedirs(SITE, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote site/index.html ({len(page):,} bytes, {len(data['projects'])} projects, "
          f"{len(data['writeups'])} write-ups)")


if __name__ == "__main__":
    main()
