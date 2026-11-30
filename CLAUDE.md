# Terminal Portfolio

A personal portfolio website that looks and behaves like a terminal window. Visitors type commands (or click them) to browse the owner's work: `whoami`, `ls`, `ls <category>`, `open <project>`, `contact`, and so on. Each project has a short card and an optional long-form write-up with images, code and embeds. It is one static page: no framework, no backend, no tracking, and the build needs only Python 3. It can be hosted anywhere that serves files.

This repo is a template. It ships with a working engine and **sample content** for a made-up person ("Sam Sample"). This file tells Claude how to turn it into someone's real site, and how to maintain it afterwards.

---

## How Claude should use this file

Look at `content/site.json`:

- **It has `"sample": true` (or doesn't exist) → Setup mode.** Greet the owner, briefly explain what the site is and that you'll ask a few rounds of questions, then run the interview below. Start by running the build and the local preview (see "Commands") so they can see the sample site while you talk.
- **No `"sample"` flag → Maintenance mode.** Skip the interview. Help with whatever they ask (add a project, change settings, fix links, deploy). Re-run only the interview rounds their request touches.

### Rules for the interview

- Ask in short rounds of related questions, not one long questionnaire. Use the `AskUserQuestion` tool when it's available, offering sensible defaults as options. Otherwise ask in chat.
- Always offer a default or "skip for now". Only the owner's name and handle are required to get a working build.
- Write each answer into `content/site.json` as soon as you have it, so setup can be paused and resumed. Never keep answers only in the conversation.
- Rebuild after each round and tell them to refresh the preview. Seeing the terminal change makes the next questions easier to answer. Run the preview server in the background so it doesn't block you.
- Keep `site.json` formatted with 2-space indentation and non-ASCII characters as-is (`json.dump(..., indent=2, ensure_ascii=False)`), so diffs stay readable.
- Don't invent facts about the owner. When you draft copy (taglines, project summaries) from material they gave you, show it to them and let them edit it before it goes in.
- Personal details (email, phone, address) go on the site only if the owner explicitly provides them for that purpose.

---

## Setup mode: the interview

### Round 1: Identity → `owner`

1. **Name**: how they want to appear (for example "Ada Lovelace").
2. **Handle**: a short lowercase word. It's the big heading, part of the prompt (`<user>@<handle>:~$`), the browser-tab title, and the key for saved color preferences. Suggest one from their name or domain.
3. **Domain**: if they have one (used for the canonical URL and link-preview URLs). "Not yet" is fine.
4. **Tagline**: one line about them. It's the second line of `whoami`, the page description, and part of the link-preview image (which fits about 100 characters on two lines). Offer to draft three options from their background.
5. **Prompt user** (`promptUser`): the name before the `@` (default: lowercase first name).
6. **Shell** shown in the title bar and in "command not found" messages (default `zsh`).

### Round 2: Categories → `categories`

Projects are grouped into categories that visitors list with `ls <category>`.

- Ask what kinds of work they want to show, and propose a starting set based on their field:
  - Software: `code`, `infra`, `data`, `research`, `talks`
  - Design: `brand`, `product`, `illustration`, `motion`, `print`
  - Music: `releases`, `remixes`, `live`, `production`, `sound-design`
  - Mixed: `code`, `visual`, `audio`, `research`, `engineering`, `live`
- Category ids are lowercase, with words joined by hyphens. Recommend 3 to 8. Their order in `categories` is the order shown in `help` and `ls categories`.
- Optionally, a short `blurb` per category, shown in `ls categories` (such as "2 projects · software").
- **Then move every sample project into one of the new categories** (any will do), or the build fails. They're replaced or deleted in Round 3.

### Round 3: Projects → `projects`, `content/writeups/`

Ask where the project information should come from. Offer these options, and allow more than one:

- **An existing website or portfolio URL.** Read the public pages, draft entries, and show them for approval. If the old site will be replaced, note its URLs for redirects (Round 7).
- **A resume or CV** (a PDF or text in the repo, or pasted in).
- **A GitHub profile.** Suggest pinned and most-starred repos; ask before including any of them.
- **Typed in one at a time.**
- **Keep placeholders for now.** Leave some sample projects in, each titled "(sample)", and list them as unfinished at the end.

Delete the sample projects they don't keep as soon as their own are in. Before deleting one, check whether anything links to it with a command (the sample write-up's `[…](cmd:open thesis)`, `about` rows, quick buttons). The build fails on command links that no longer open exactly one project.

For each project, collect the fields in the `site.json` reference below. Ask whether any of them deserve a **write-up**: a longer story with photos, code or demos (see "Write-ups"). Ask how to **order** the list (`projectOrder`: `newest`, `oldest`, or `manual` to keep their order). The list numbers (`01`, `02`, …) follow that order.

Photos: ask them to drop files into `site/media/` (or give you paths). Offer to shrink anything wider than 2000px and convert HEIC to JPEG.

### Round 4: whoami, about, resume, contact

- **`whoami`**: the first output on the page. Collect 1 to 3 short lines (such as "15 years building …") and an optional **`industries`** line, a comma-separated list of fields they've worked in (such as "ai, climate, music, education").
- **`about`** (optional): a few labeled lines such as `educator`, `founder`, `artist`. Each line is a list of segments: plain text, links, or command links (for example "exhibited" runs `open some-project`).
- **`resume`** (optional): a PDF in `site/media/docs/`. This adds a `resume` command and quick button.
- **`contact`**: labeled links. Offer common ones: email, GitHub, LinkedIn, Bluesky/Mastodon/X, Instagram, SoundCloud/Bandcamp, Dribbble/Behance, YouTube/Vimeo, a blog. Warn that a plain email address on a public page attracts some spam.
- **Footer** (optional): a row of links under the quick buttons. Default is none. It can repeat the contact links (`"footer": "contact"`) or be its own list.

### Round 5: Look and feel → `theme`, `intro`, `icon`

- **Color schemes.** Visitors switch with `color <scheme>`, and their choice is remembered. Built-in schemes are `green` (default), `amber` and `classic` (red on black). Ask which should be the default, and whether to drop any or add a custom one. For a custom scheme, ask for an accent color and derive the other roles from it (see "Theming"). Check that body text has at least 4.5:1 contrast against the background.
- **Font**: `JetBrains Mono` (default), `IBM Plex Mono`, `Fira Code`, `Space Mono`, or `system` (no request to Google Fonts).
- **Window buttons**: `traffic-lights` (macOS colors, default) or `minimal` (they match the theme).
- **Heading cursor**: a blinking `_` after the big heading (`headingCursor`, default off).
- **Intro**: the commands the page types on load (default `whoami` then `help`). An empty list turns the animation off. Visitors with reduced motion never see it.
- **Icon**: the text on the favicon and home-screen icon (default `>_`; an initial works well).

Then run `python3 render_images.py` to generate the link-preview image and icons in their default color scheme and font, and show them the result (`site/media/og-image.png`). It needs Chrome or Chromium; skip it if neither is installed. Re-run it whenever the name, handle, tagline, default scheme, font or icon changes.

### Round 6: Commands and fun → `quick`, `eggs`

- **Quick buttons**: the row of clickable commands under the terminal. Default: `help`, `ls`, `ls categories`, `contact`, `about`, `resume`, `fork`, `clear`. Buttons for commands that aren't set up are hidden automatically. Ask whether to add one, such as `open <their best project>` or `ls <category>`.
- **Easter eggs**: hidden commands that reward curious visitors. The sample has a starter set (sudo, rm, vim, coffee, exit, echo, pwd, a hidden `.secrets` file). Ask whether to keep them, drop them, or add their own: jokes about their field, nods to their projects, a real secret in `.secrets`. Keep each to one or two lines. Eggs never appear in `help`. Some come in pairs, so remove or keep them together: `vim` and `:q`, `coffee` and `make coffee`, `ls -a` and `cat .secrets`.
- **`fork` command**: tells visitors they can build their own site like this one, linking to the terminal-portfolio template, with a quick button. It's on by default. Ask whether to keep it, point it at their own repo instead (if theirs is public), or remove it (delete `fork` from `site.json` and from `quick`).

### Round 7: Hosting → deploy setup, `README.md`

Ask where the site will live, then set it up and document it in `README.md`:

- **GitHub Pages**: add this workflow as `.github/workflows/pages.yml`, then tell them to set **Settings → Pages → Source** to "GitHub Actions".

  ```yaml
  name: Deploy to GitHub Pages
  on:
    push:
      branches: [main]
    workflow_dispatch:
  permissions:
    contents: read
    pages: write
    id-token: write
  concurrency:
    group: pages
    cancel-in-progress: false
  jobs:
    deploy:
      runs-on: ubuntu-latest
      environment:
        name: github-pages
        url: ${{ steps.deployment.outputs.page_url }}
      steps:
        - uses: actions/checkout@v4
        - uses: actions/setup-python@v5
          with:
            python-version: "3.12"
        - run: python3 build.py
        - uses: actions/configure-pages@v5
        - uses: actions/upload-pages-artifact@v3
          with:
            path: site
        - id: deployment
          uses: actions/deploy-pages@v4
  ```

  Without a custom domain the site is served at `https://<user>.github.io/<repo>/` (or at `https://<user>.github.io/` if the repo is named `<user>.github.io`). Links are relative, so both work. Set `owner.domain` to that host and path (such as `ada.github.io/portfolio`) so link previews get a full image URL. For a custom domain, set `owner.domain` to it, add `site/CNAME` containing the domain, and point DNS at GitHub as their docs describe.
- **Netlify / Cloudflare Pages / Vercel**: build command `python3 build.py`, publish directory `site`.
- **Their own server or shared host (SSH)**: add a `deploy.sh` that runs `rsync` with `--dry-run` first, prints the changes, and asks `y/N` before uploading. Ask which remote paths must never be touched and exclude them. Don't use `--delete` without telling them what it removes.
- **Not yet**: skip; local preview only.

Also ask:

- **Redirects from an old site**: map old URLs to `/#<slug>` deep links (`site/.htaccess` on Apache hosts, `site/_redirects` on Netlify/Cloudflare). Read the old sitemap if it's public.
- **Analytics**: default is none. If they want it, suggest privacy-friendly options (Plausible, GoatCounter, Cloudflare Web Analytics). Never add cookies or trackers without asking.

### Finish setup

1. Delete every remaining sample item they didn't keep: sample projects, `content/writeups/terminal-portfolio.md`, `site/media/sample-diagram.svg`, `site/embeds/sample-demo/` and `docs/preview.png` (the template's screenshot). Remove `"sample": true` from `site.json`.
2. Rebuild, re-render images, and walk them through the preview: the intro, `ls`, a project, a write-up, `color`, and a phone-width window.
3. **License.** The template is released under the Unlicense (public domain), and that file is still in their repo. Ask how they want *their* site licensed. A common choice: keep the Unlicense for the code, and add a note that the content (text, photos, music) is theirs, either all rights reserved or under a license such as CC BY 4.0. Update `LICENSE` and the README to match.
4. Rewrite `README.md` for *their* site (what it is, how to preview, add a project and deploy), replacing the template's text. If they want a screenshot in it, copy `site/media/og-image.png` to `docs/preview.png`.
5. Replace the opening paragraph of this file ("This repo is a template…") with one line saying this is the owner's site, built from the terminal-portfolio template.
6. List anything skipped or still placeholder.
7. Offer to commit. Never push or deploy without asking.

---

## Commands

```
python3 build.py                          # content/ + src/template.html -> site/index.html (fails on any content error)
python3 build.py --minify                 # same, then minifies (needs Node; skipped with a warning if missing)
cd site && python3 -m http.server 8000    # preview at http://127.0.0.1:8000/
python3 render_images.py                  # og-image.png, favicon.png, apple-touch-icon.png (needs Chrome/Chromium)
```

Never edit `site/index.html` by hand. Change `content/`, `src/template.html` or `build.py`, then rebuild.

## Files

```
content/site.json        every setting and all project metadata (the interview writes here)
content/writeups/*.md    optional long-form write-ups, one per project, named <slug>.md
site/                    the deployable website
  index.html             GENERATED by build.py
  media/                 images and icons, linked as /media/<file>
  media/docs/            PDFs and downloads (resume etc.)
  embeds/<name>/         optional self-contained mini-sites shown inside write-ups
src/template.html        the engine: markup, CSS, renderer and terminal logic
build.py                 validates content, converts write-ups, writes site/index.html (stdlib only)
design/og-card.html      source of the link-preview image ({{...}} filled from site.json)
design/icon.html         source of the favicon / home-screen icon
render_images.py         renders the two design files with headless Chrome
```

## `content/site.json` reference

```jsonc
{
  "sample": true,                         // present only in the template; remove at the end of setup
  "owner": {
    "name": "Ada Lovelace",               // required
    "handle": "ada",                      // required; heading, prompt, tab title
    "domain": "ada.dev",                  // optional; canonical + link-preview URLs
    "tagline": "One line under the heading.",
    "promptUser": "ada",                  // default: lowercase first name
    "shell": "zsh"
  },
  "whoami": { "lines": ["Mathematician and writer."], "industries": "computing, music" },
  "about": [                              // optional; omit or [] to remove the about command
    { "label": "writer", "segs": [ { "t": "Notes on " }, { "t": "the Engine", "href": "https://…" } ] },
    { "label": "see", "segs": [ { "t": "my best work", "run": "open analytical-engine" } ] }
  ],
  "resume": "media/docs/resume.pdf",      // optional; "" removes the resume command
  "contact": [ { "label": "email", "text": "ada@ada.dev", "href": "mailto:ada@ada.dev" } ],
  "footer": [],                            // default none; "contact" repeats the contact links; or a list of {label, href}
  "categories": [ { "id": "code", "blurb": "software" } ],   // blurb is optional, shown in ls categories
  "projectOrder": "newest",               // newest | oldest | manual
  "projects": [
    { "slug": "analytical-engine",        // lowercase a-z 0-9 . _ - ; used by open <slug> and /#<slug>
      "title": "Analytical Engine Notes",
      "category": "code",                 // must be a category id
      "date": "1843-09",                  // YYYY-MM-DD, YYYY-MM, YYYY or free text like "circa 1840"
      "summary": "1–3 sentences shown on the card.",
      "tools": "pen, paper",              // optional
      "links": [ ["Read (PDF)", "media/docs/notes.pdf"], ["Wikipedia", "https://…"] ] }
  ],
  "theme": {
    "default": "green",
    "schemes": ["green", "amber", "classic"],          // built-ins and/or ids from "custom"
    "custom": { "ocean": { "label": "deep sea blue", "vars": { "bg": "#03080c", "panel": "#071017", "border": "#16324a",
      "dot": "#1d3d57", "accent": "#3fb6ff", "text": "#bfe3ff", "muted": "#6f9ab8", "bright": "#eef8ff",
      "link": "#7cccff", "link-hover": "#c9ebff", "q-hover": "#0d2333", "rule": "#0f2231" } } },
    "font": "JetBrains Mono",             // JetBrains Mono | IBM Plex Mono | Fira Code | Space Mono | system
    "window": "traffic-lights",           // traffic-lights | minimal
    "headingCursor": false                // blinking _ after the heading
  },
  "icon": ">_",
  "intro": ["whoami", "help"],
  "quick": ["help", "ls", "ls categories", "contact", "about", "resume", "fork", "clear"],
  "fork": { "url": "https://github.com/ArbitraryY/terminal-portfolio",   // optional; omit to remove the fork command
            "text": "Build your own terminal portfolio from this site." },
  "eggs": {                               // command -> output lines. Keys are lowercase.
    "coffee": ["HTTP 418: I am a teapot."],
    "sudo *": ["{user} is not in the sudoers file."], // "word *" matches any command starting with word
    "echo *": ["{args}"]                  // {args} = rest of the command; also {user}, {handle}, {name}
  },
  "hosting": { "type": "github-pages", "notes": "" }  // github-pages | netlify | cloudflare | vercel | ssh | none; notes for future sessions
}
```

Links in `links`, `about`, `contact` and write-ups can be absolute URLs, `mailto:`, or paths to files in `site/` like `media/docs/x.pdf` or `embeds/demo/`. The build fails if a site path doesn't exist, and writes every site path as a relative link so the site works in a subfolder.

The build also checks every clickable command (write-up `cmd:` links, `about` `run` links, `quick`, `intro`): `open <x>` must match exactly one project (use the slug), `ls <x>` must be a category, and anything else must be a built-in command or an easter egg.

## Write-ups (`content/writeups/<slug>.md`)

Plain Markdown, limited to this subset. The build fails with a line number on anything else (numbered lists, quotes, tables, raw HTML):

| Write | Shows |
|---|---|
| `## Heading` (any `#` level) | bold accent-colored line |
| Paragraph text, with `[text](url)` links | paragraph; lines next to each other join into one paragraph |
| `[text](cmd:open other-slug)` | a link that runs a terminal command |
| `` `inline code` `` | code-styled text |
| `- item` | bullet list |
| `![caption](media/photo.jpg)` on its own line | image with caption |
| A fenced code block with a language | line-numbered code panel |
| `@embed[Watch the video](https://…)` | a single link line (videos, external pages) |
| `@frame[Title](embeds/name/){height=420}` | full-width iframe of a mini-site in `site/embeds/name/`; the title is its accessible name (not shown) |

A project with a write-up gets "▸ Read the full write-up" on its card. Use `@frame` for live demos, or for rebuilding an old project as a static page. Embeds must be self-contained static files (no server code or database). If an embed holds state, keep it in `sessionStorage`: the terminal re-renders on each command, which reloads iframes.

## Terminal behavior (reference for changes to `src/template.html`)

- **Commands**: `help`, `whoami` (name, tagline, whoami lines, industries), `about`, `resume`, `contact`, `fork`, `ls`, `ls categories`, `ls <category>`, `open <n | slug | words>` (also `cat`), `color [scheme]`, `clear`, plus eggs. Unknown commands get `<shell>: command not found`. Commands that aren't configured disappear from `help` and the quick buttons.
- **Clicks**: clicked commands are typed into the prompt at about 70ms per character, then run; reduced motion runs them instantly. Pressing any key finishes the typing first.
- **History**: Up/Down step through typed commands. Opening a project replaces any card already on screen. Clicking a list that's already showing moves it to the bottom.
- **Deep links**: `/#<slug>` opens a project; `/#about`, `#contact`, `#resume`, `#help`, `#ls`, `#whoami`, `#fork` run that command.
- **Window buttons**: yellow closes the terminal to its title bar, and clicking the bar reopens it. Green fills the window, and green again or Esc restores it.
- **Accessibility**: everything clickable is a real button or link, the input is labeled, output is in an `aria-live` region, reduced motion is respected, it works at 320px wide with no sideways scrolling, and quick buttons are at least 44px tall. Keep it that way.

## Theming

Colors are CSS custom properties: `--bg` (page), `--panel` (terminal), `--border`, `--dot` (inactive window buttons in `minimal`), `--accent` (commands, headings, cursor), `--text`, `--muted` (labels, hints), `--bright` (the typed command), `--link`, `--link-hover`, `--q-hover` (quick-button hover), `--rule` (footer divider). Code panels keep a fixed dark style in every scheme.

To derive a custom scheme from one accent color: `bg` and `panel` are near-black tinted toward the accent; `border`, `dot`, `q-hover` and `rule` are dark mid-tones of the accent; `text` is a pale tint; `muted` is a desaturated mid-tone with at least 4.5:1 contrast on `bg`; `bright` is almost white; `link` is a lighter accent and `link-hover` lighter still.

## Maintenance tasks

- **Add a project**: ask for the fields, add it to `site.json`, optionally write `content/writeups/<slug>.md`, rebuild, preview.
- **Rename a category**: update `categories` and every project that uses it.
- **Check for broken links**: fetch every external URL in `site.json` and the write-ups with a browser user agent, following redirects. For YouTube and Vimeo, use their oEmbed endpoints, because the video pages return 200 even when the video is gone. Report hard failures separately from redirects to parked or unrelated domains. For dead pages, offer a current replacement or a Wayback Machine snapshot from before the page died, and show the original address in the link text with "(archived)".
- **Change the engine**: edit `src/template.html`, rebuild, and test the commands above in a browser at desktop and phone widths.
- **Deploy**: use the setup recorded in `hosting`. Show what will change and get a yes before uploading or deleting anything.
