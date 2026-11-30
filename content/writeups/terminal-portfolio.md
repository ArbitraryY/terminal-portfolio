## What this is

A sample write-up. Write-ups are plain Markdown files in `content/writeups/`, named after the project's slug. Everything in this one is placeholder text, here to show what each kind of block looks like.

Links work like [this one](https://example.com/), and a link can also run a terminal command: try [open the thesis project](cmd:open thesis).

## Lists

- Bullet items sit together
- without blank rows between them
- and can contain [links](https://example.com/) too

## Images

![A sample image with a caption](media/sample-diagram.svg)

## Code

```python
def greet(name):
    return f"hello, {name}"

print(greet("world"))
```

## External links

@embed[Watch a video (example)](https://example.com/)

## Embedded mini-site

A self-contained page from `site/embeds/` can run inside a write-up, which is handy for live demos or rebuilt old projects.

@frame[Sample embedded demo](/embeds/sample-demo/){height=320}
