# Terminal Portfolio

A portfolio website that works like a terminal. Visitors type commands, or click them, to browse your work:

```
$ whoami          who you are
$ ls              every project, numbered
$ ls code         one category
$ open 3          a project card, with an optional full write-up (photos, code, live demos)
$ contact         how to reach you
$ color amber     switch the color scheme
```

![A terminal-style portfolio page](docs/preview.png)

It's a single static page: no framework, no backend, no tracking. It works on phones, respects reduced-motion settings, supports deep links (`/#project-slug`), and has easter eggs for visitors who poke around. The build needs only Python 3, and you can host it anywhere: GitHub Pages, Netlify, Cloudflare Pages, or your own server.

## Make it yours with an AI coding assistant

1. Click **Use this template** (top right) to create your own copy, then clone it.
2. Open the folder in an AI coding assistant and say hi. With [Claude Code](https://claude.com/claude-code):
   ```
   cd your-portfolio
   claude
   ```
3. The assistant sees the sample content and walks you through setup in a few short rounds: your name and handle, your categories, your projects (it can pull them from an existing site, a resume or your GitHub), contact links, colors and fonts, easter eggs, and where to host it. You'll see the site update in a local preview as you go.

Everything it does is driven by [`CLAUDE.md`](CLAUDE.md). Afterwards, the same file helps you add projects, check for broken links and deploy.

It was written for and tested with Claude Code, which reads `CLAUDE.md` automatically. Other assistants should work too: [`AGENTS.md`](AGENTS.md) (read by Codex, Cursor and others) and [`GEMINI.md`](GEMINI.md) (Gemini CLI) point them to the same instructions. If yours reads neither, tell it to "follow CLAUDE.md".

## Or set it up by hand

All content lives in [`content/site.json`](content/site.json) and optional Markdown write-ups in `content/writeups/<project-slug>.md`. Replace the sample "Sam Sample" content, delete `"sample": true`, then:

```
python3 build.py                          # writes site/index.html, or lists every content error
cd site && python3 -m http.server 8000    # preview at http://127.0.0.1:8000/
python3 render_images.py                  # optional: link-preview image and favicon (needs Chrome)
```

Publish the `site/` folder. The `site.json` fields and the write-up syntax are documented in [`CLAUDE.md`](CLAUDE.md).

## Layout

```
content/       your content: site.json and write-ups
site/          the website you deploy (index.html is generated)
src/           the engine: one HTML file with the CSS and terminal logic
build.py       validates content and builds the page
design/        sources for the link-preview image and icon
```

## License

Public domain ([Unlicense](LICENSE)). Use it however you like; no credit needed.
