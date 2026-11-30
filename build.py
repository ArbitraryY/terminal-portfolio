#!/usr/bin/env python3
"""Build site/index.html from content/ and src/template.html.

content/site.json        every setting and all project metadata
content/writeups/*.md    optional long-form write-up per project (file name = project slug)
src/template.html        page shell: markup, CSS, renderer and terminal logic

Python 3 standard library only. The build checks the content and fails with a list of
every problem (unknown category, missing image, a command link that opens nothing,
bad write-up syntax, ...) so a broken page can't be deployed.

All links to files in site/ are written as relative paths, so the site works at a domain
root (example.com/) and in a subfolder (user.github.io/repo/) alike.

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

THEME_VARS = ["bg", "panel", "border", "dot", "accent", "text", "muted", "bright", "link", "link-hover", "q-hover", "rule"]
BUILTIN_SCHEMES = {  # id -> (label, vars). render_images.py uses these too.
    "green": ("terminal green", dict(zip(THEME_VARS, ["#07090a", "#0b0f0c", "#1f3a2b", "#2a4a38", "#39ff88", "#b8f5cf",
                                                      "#7aa98c", "#effff5", "#7dffb0", "#d2ffe6", "#12301f", "#16261d"]))),
    "amber": ("amber phosphor", dict(zip(THEME_VARS, ["#0c0800", "#110b02", "#3d2a0a", "#4a330d", "#ffb000", "#ffd27a",
                                                      "#b8862e", "#fff1d6", "#ffc24d", "#ffe0a3", "#2a1c05", "#2a1c05"]))),
    "classic": ("red on black", dict(zip(THEME_VARS, ["#000000", "#0a0a0a", "#3a1010", "#4d1414", "#ee1111", "#e6e6e6",
                                                      "#828282", "#ffffff", "#ff4d4d", "#ff8080", "#2a0808", "#2a0808"]))),
}
FONTS = {  # name -> (Google Fonts family query or None, CSS font stack)
    "JetBrains Mono": ("JetBrains+Mono:wght@400;700;800", "'JetBrains Mono', monospace"),
    "IBM Plex Mono": ("IBM+Plex+Mono:wght@400;700", "'IBM Plex Mono', monospace"),
    "Fira Code": ("Fira+Code:wght@400;700", "'Fira Code', monospace"),
    "Space Mono": ("Space+Mono:wght@400;700", "'Space Mono', monospace"),
    "system": (None, "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"),
}
# Commands the terminal understands without configuration (see src/template.html).
BUILTIN_COMMANDS = {"help", "whoami", "about", "cat about", "resume", "cat resume", "open resume", "contact", "ls", "fork",
                    "ls categories", "ls category", "ls tags", "clear", "color", "colors", "colorscheme"}
SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
CATEGORY = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

errors = []
commands_to_check = []  # (command, where): validated once all projects are loaded


def err(msg):
    errors.append(msg)


def is_external(url):
    return url.startswith(("http://", "https://", "mailto:", "tel:", "#"))


def site_link(url, where):
    """Check a link; site paths must exist and are returned relative (no leading slash)."""
    if is_external(url):
        return url
    rel = url.lstrip("/")
    path = rel.split("#")[0].split("?")[0]
    full = os.path.join(SITE, path)
    if not path or path.endswith("/") or os.path.isdir(full):
        full = os.path.join(full, "index.html")
    if not os.path.isfile(full):
        err(f"{where}: links to {path or '/'}, but site/{os.path.relpath(full, SITE)} doesn't exist")
    return rel or "./"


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
            cmd = target[4:].replace("+", " ").strip()
            commands_to_check.append((cmd, where))
            out.append({"t": label, "run": cmd})
        else:
            out.append({"t": label, "href": site_link(target, where)})
        pos = m.end()
    if pos < len(text):
        plain(text[pos:])
    return out or [{"t": text}]


def parse_writeup(path):
    where = os.path.relpath(path, ROOT)
    lines = open(path, encoding="utf-8").read().splitlines()
    blocks, para, i = [], [], 0

    def flush():
        if para:
            blocks.append({"k": "p", "segs": segs(" ".join(s.strip() for s in para), where)})
            para.clear()

    while i < len(lines):
        s = lines[i].strip()
        loc = f"{where}:{i + 1}"
        if not s:
            flush()
        elif s.startswith("```"):
            flush()
            lang, body, i = s[3:].strip(), [], i + 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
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
            blocks.append({"k": "img", "src": site_link(m.group(2), loc), "cap": m.group(1), "alt": m.group(1)})
        elif m := re.match(r"^@embed\[([^\]]+)\]\(([^)\s]+)\)$", s):
            flush()
            blocks.append({"k": "embed", "label": m.group(1), "url": site_link(m.group(2), loc)})
        elif m := re.match(r"^@frame\[([^\]]+)\]\(([^)\s]+)\)(\{height=(\d+)\})?$", s):
            flush()
            blocks.append({"k": "frame", "title": m.group(1), "url": site_link(m.group(2), loc), "h": int(m.group(4) or 420)})
        elif re.match(r"^(\d+[.)] |> |\||<|@)", s):
            err(f"{loc}: unsupported syntax “{s[:40]}”. Use paragraphs, ## headings, - lists, ![caption](media/file), "
                "```code```, @embed[label](url) or @frame[title](embeds/name/){height=420}")
        else:
            para.append(s)
        i += 1
    flush()
    if not blocks:
        err(f"{where}: write-up is empty")
    return blocks


# ---------------------------------------------------------------- command links

def check_commands(projects, cat_ids, eggs):
    """Every clickable command (write-up cmd: links, about links, quick buttons, intro) must do something."""
    slugs = [p["slug"] for p in projects]
    titles = [p["title"].lower() for p in projects]

    def opens(q):  # mirrors T.find() in src/template.html
        q = q.lower().strip()
        if q.isdigit():
            return 1 if 1 <= int(q) <= len(projects) else 0
        if q in slugs:
            return 1
        return sum(1 for s, t in zip(slugs, titles) if q in s or q in t)

    for cmd, where in commands_to_check:
        c = " ".join(cmd.lower().split())
        word, _, arg = c.partition(" ")
        if word in ("open", "cat") and arg and arg not in ("about", "resume"):
            n = opens(arg)
            if n != 1:
                err(f"{where}: command “{cmd}” matches {n} projects; it must match exactly one (use the slug)")
        elif word == "ls" and arg and arg not in ("categories", "category", "tags") and not arg.startswith("-"):
            if arg not in cat_ids:
                err(f"{where}: command “{cmd}”: no category “{arg}”")
        elif word in ("color", "colors", "colorscheme") or c in BUILTIN_COMMANDS or c in eggs:
            pass
        elif any(k.endswith(" *") and (c == k[:-2] or c.startswith(k[:-1])) for k in eggs):
            pass
        else:
            err(f"{where}: command “{cmd}” isn't a terminal command or easter egg")


# ---------------------------------------------------------------- content

def date_key(d):
    m = re.search(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", str(d))
    return tuple(int(x or 0) for x in m.groups()) if m else (0, 0, 0)


def load_json():
    path = os.path.join(CONTENT, "site.json")
    if not os.path.isfile(path):
        sys.exit("content/site.json not found. Open this folder in Claude Code and ask it to set up the site.")
    try:
        return json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"content/site.json is not valid JSON: {e}")


def schemes_of(c):
    """[(id, label, vars)] for the configured color schemes, and the default id."""
    theme = c.get("theme", {})
    custom = theme.get("custom", {})
    out = []
    for sid in theme.get("schemes", ["green", "amber", "classic"]):
        if sid in BUILTIN_SCHEMES:
            out.append((sid, *BUILTIN_SCHEMES[sid]))
        elif sid in custom:
            v = custom[sid].get("vars", {})
            missing = [k for k in THEME_VARS if k not in v]
            if missing:
                err(f"site.json: theme.custom.{sid}.vars is missing {', '.join(missing)}")
            out.append((sid, custom[sid].get("label", sid), v))
        else:
            err(f"site.json: color scheme “{sid}” is neither built in ({', '.join(BUILTIN_SCHEMES)}) nor in theme.custom")
    if not out:
        out = [("green", *BUILTIN_SCHEMES["green"])]
    default = theme.get("default", out[0][0])
    if default not in [s[0] for s in out]:
        err(f"site.json: theme.default “{default}” isn't one of theme.schemes")
        default = out[0][0]
    return out, default


def font_of(c):
    font = c.get("theme", {}).get("font", "JetBrains Mono")
    if font not in FONTS:
        err(f"site.json: theme.font must be one of {', '.join(FONTS)}")
        font = "JetBrains Mono"
    return font


def load():
    c = load_json()
    o = dict(c.get("owner", {}))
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

    projects, seen = [], set()
    for p in c.get("projects", []):
        p = dict(p)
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
        links = []
        for lk in p.get("links", []):
            if not (isinstance(lk, list) and len(lk) == 2):
                err(f"{where}: each link must be [label, url]")
            else:
                links.append([lk[0], site_link(lk[1], where)])
        p["links"] = links
        projects.append(p)
    order = c.get("projectOrder", "newest")
    if order in ("newest", "oldest"):
        projects.sort(key=lambda p: date_key(p.get("date")), reverse=(order == "newest"))
    elif order != "manual":
        err("site.json: projectOrder must be newest, oldest or manual")

    writeups = {}
    wdir = os.path.join(CONTENT, "writeups")
    if os.path.isdir(wdir):
        for f in sorted(os.listdir(wdir)):
            if f.endswith(".md"):
                if f[:-3] not in seen:
                    err(f"content/writeups/{f}: no project has the slug “{f[:-3]}”")
                else:
                    writeups[f[:-3]] = parse_writeup(os.path.join(wdir, f))

    about = []
    for row in c.get("about", []):
        out = []
        for g in row.get("segs", []):
            g = dict(g)
            if g.get("href"):
                g["href"] = site_link(g["href"], f"site.json: about “{row.get('label')}”")
            if g.get("run"):
                commands_to_check.append((g["run"], f"site.json: about “{row.get('label')}”"))
            out.append(g)
        about.append({"label": row.get("label", ""), "segs": out})

    resume = c.get("resume") or ""
    if resume:
        resume = site_link(resume, "site.json: resume")

    contact = []
    for x in c.get("contact", []):
        if not (x.get("label") and x.get("href")):
            err("site.json: each contact entry needs label and href")
            continue
        contact.append({"label": x["label"], "text": x.get("text") or x["href"].replace("mailto:", ""),
                        "href": site_link(x["href"], "site.json: contact")})
    footer = c.get("footer", [])
    footer = [{"label": x["label"], "href": x["href"]} for x in contact] if footer == "contact" else \
        [{"label": x["label"], "href": site_link(x["href"], "site.json: footer")} for x in (footer or [])]

    schemes, default = schemes_of(c)
    eggs = {" ".join(k.lower().split()): v for k, v in c.get("eggs", {}).items()}
    fork = c.get("fork") or None
    if fork:
        if not str(fork.get("url", "")).startswith("https://"):
            err("site.json: fork.url must be an https:// link (or remove fork to drop the command)")
        fork = {"url": fork.get("url", ""), "text": fork.get("text") or "Build your own terminal portfolio from this site."}
    quick = [q for q in c.get("quick", ["help", "ls", "ls categories", "contact", "about", "resume", "fork", "clear"])
             if not (q == "resume" and not resume) and not (q == "about" and not about) and not (q == "contact" and not contact)
             and not (q == "fork" and not fork)]
    intro = c.get("intro", ["whoami", "help"])
    commands_to_check.extend((q, "site.json: quick") for q in quick)
    commands_to_check.extend((q, "site.json: intro") for q in intro)
    check_commands(projects, ids, eggs)

    theme = c.get("theme", {})
    data = {
        "owner": o,
        "whoami": {"lines": c.get("whoami", {}).get("lines", []), "industries": c.get("whoami", {}).get("industries", "")},
        "about": about,
        "resume": resume,
        "contact": contact,
        "footer": footer,
        "categories": cats,
        "projects": [{k: p[k] for k in ("slug", "title", "category", "date", "summary", "tools", "links") if p.get(k)}
                     for p in projects],
        "writeups": writeups,
        "theme": {"schemes": [{"id": s[0], "label": s[1]} for s in schemes], "default": default,
                  "window": theme.get("window", "traffic-lights"), "headingCursor": bool(theme.get("headingCursor", False))},
        "intro": intro,
        "quick": quick,
        "eggs": eggs,
        "fork": fork,
    }
    return data, schemes, font_of(c)


# ---------------------------------------------------------------- page

def head(o, font, bg):
    e = lambda s: html.escape(s or "", quote=True)
    title, desc = o["handle"], o["tagline"] or o["name"]
    url = "https://" + o["domain"].strip("/").removeprefix("https://").removeprefix("http://") + "/" if o["domain"] else ""
    tags = [f"<title>{e(title)}</title>", f'<meta name="description" content="{e(desc)}">',
            f'<meta name="author" content="{e(o["name"])}">', f'<meta name="theme-color" content="{bg}">',
            f'<meta property="og:title" content="{e(title)}">', f'<meta property="og:description" content="{e(desc)}">',
            '<meta property="og:type" content="website">', f'<meta property="og:site_name" content="{e(title)}">']
    if url:
        tags += [f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">']
    if os.path.isfile(os.path.join(SITE, "media", "og-image.png")):
        if url:  # link previews need an absolute image URL
            tags += [f'<meta property="og:image" content="{url}media/og-image.png">', '<meta property="og:image:width" content="1200">',
                     '<meta property="og:image:height" content="630">', '<meta name="twitter:card" content="summary_large_image">']
        else:
            print("note: no owner.domain, so link previews won't show og-image.png (they need a full URL)", file=sys.stderr)
    for f, rel in (("favicon.png", "icon"), ("apple-touch-icon.png", "apple-touch-icon")):
        if os.path.isfile(os.path.join(SITE, "media", f)):
            tags.append(f'<link rel="{rel}" href="media/{f}">')
    fam = FONTS[font][0]
    if fam:
        tags += ['<link rel="preconnect" href="https://fonts.googleapis.com">',
                 '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
                 f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={fam}&display=swap">']
    return "\n".join(tags)


def theme_css(schemes):
    """:root gets green (the fallback); every other configured scheme gets a [data-theme] block."""
    rule = lambda sel, v: sel + "{" + ";".join(f"--{k}:{v[k]}" for k in THEME_VARS if k in v) + "}"
    css = [rule(":root", BUILTIN_SCHEMES["green"][1])]
    css += [rule(f':root[data-theme="{sid}"]', v) for sid, _, v in schemes if sid != "green"]
    return "\n".join(css)


def main():
    data, schemes, font = load()
    if errors:
        sys.exit("Build failed:\n  " + "\n  ".join(errors))
    o = data["owner"]
    bg = dict((s[0], s[2]) for s in schemes)[data["theme"]["default"]].get("bg", "#07090a")
    boot = {"key": o["handle"] + "-color", "def": data["theme"]["default"], "schemes": [s[0] for s in schemes]}
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = (open(TEMPLATE, encoding="utf-8").read()
            .replace("{{HEAD}}", head(o, font, bg))
            .replace("{{THEME_BOOT}}", json.dumps(boot))
            .replace("{{THEME_CSS}}", theme_css(schemes))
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
