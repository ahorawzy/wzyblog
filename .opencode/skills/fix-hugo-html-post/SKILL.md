---
name: fix-hugo-html-post
description: Use when a Hugo/blogdown post under content/post is missing or broken. 触发词：博文找不到/不显示/没发布出来、front matter 头/文章头部 YAML、目录栏和正文重叠/正文不居中、分类加到 R语言/R语言 分类、serve site 后没有这篇文章、URL 变成 post/1/01/01、文件以 <!DOCTYPE html> 开头（Pandoc/rmarkdown 完整渲染页）而没有 --- 头。Fix it by adding a YAML front matter header (title/date/slug/categories=R语言), stripping the full <html>/<body> shells but keeping head style/script deps, and appending overrides.css to make the left TOC sticky and the body centered. Use ONLY on this hugo-xmin/blogdown site's content/post HTML files.
---

# Fix a missing Hugo blog post (front matter + centering)

## When to use
- A new HTML post was dropped into `content/post/<date>-<slug>/index.html` but `hugo serve` / build shows no such post, the archives/search can't find it.
- The file starts with `<!DOCTYPE html>` (a standalone Pandoc/rmarkdown page) instead of a `---` YAML front matter header.
- Hugo debug shows the permalink expanded to `/post/1/01/01` (date/slug empty).
- Requested post styling: category = R语言, reading body centered with the left TOC column fixed.

Compare with a working post: every healthy `index.html` starts with:

```
---
title: ...
author: ...
date: '2026-09-06'
slug: ...
categories: [...]
tags: []
---
```

## Root cause
Hugo needs the front matter to derive `date`/`slug` used by the permalink
`post = "/post/:year/:month/:day/:slug/"`. A full HTML document has none, so
the page is silently emitted at a nonsense URL and never listed. Additionally,
such files carry their own rmarkdown/bootstrapped fixed-TOC layout that
overlaps inside the hugo-xmin theme (body max-width 800px) — fix with an
override stylesheet appended last.

## Workflow

1. **Backup first** (file can be tens of MB):
   copy the original to the temp dir `C:\Users\lzyz0\AppData\Local\Temp\opencode\index.orig.html`.

2. **Confirm it has no front matter**: read the first ~10 lines. Expected first char is `<` (DOCTYPE), not `---`.

3. **Extract metadata from the HTML** (title/author may also appear in `<body>` as `<div id="header">`):
   - title: `<title>` or `<h1 class="title">`
   - author: `<meta name="author">` / `<h4 class="author">`
   - date: use the folder name date prefix `YYYY-MM-DD` (the one that sorts correctly), not the HTML `<meta name="date">` if they disagree.
   - slug: folder name minus the date prefix, or a manual ascii slug (site also uses Chinese slugs, e.g. `slug: 写代码的开始`).
   - categories: R语言 (unless told otherwise)

4. **Write a UTF-8 front matter file** (write tool, not inline in any .ps1 — see encoding notes) containing the front matter block, e.g. `C:\Users\lzyz0\AppData\Local\Temp\opencode\fm.txt`.

5. **Run the helper script** (pure ASCII body; needs no editing):
   `scripts/extract-and-fix.ps1 -Source <dir>\index.html -FrontMatter <path to fm.txt>`
   It reads the whole file once, keeps the `<head>` `<style>`/`<script>`/`<link>` dependency blocks, keeps the `<body>` content, strips `<!DOCTYPE>/<html>/<head>/<body>` shells and the duplicated `<div id="header">` title block, prepends the front matter, then appends `assets/overrides.css` (left sticky TOC + centered column). Pass `-ExtraCss` if a different stylesheet should be used.

6. **Build to verify** (real hugo path on this machine):
   `& "C:\Users\lzyz0\AppData\Roaming\Hugo\0.164.0\hugo.exe" --source <repo root> -d <temp out dir>`
   Confirm an output exists at `post/2026/09/06/<slug>/index.html` and the category page `categories/r语言/index.html` links it.

## Helper script usage
```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\extract-and-fix.ps1 `
  -Source "content\post\2026-09-06-xxx\index.html" `
  -FrontMatter "C:\...\fm.txt" `
  [-ExtraCss "C:\...\overrides.css"] `
  [-Out "C:\...\candidate.html"]
```
- `-Out` defaults to overwriting `-Source`; when prototyping use `-Out`.
- Use the call operator + `-File`; never `-EncodedCommand`.

## Encoding pitfalls (Windows PowerShell 5.1)
- PowerShell reads a `.ps1` as ANSI unless the file has a BOM. Any non-ASCII literal inside a `.ps1` (a Chinese path, a Chinese front-matter string) is corrupted — do NOT inline Chinese text in scripts.
- Put Chinese/UTF-8 data in separate files and load them via
  `[System.IO.File]::ReadAllText(path, (New-Object System.Text.UTF8Encoding($false)))`.
- Write output with `[System.IO.File]::WriteAllText(..., (New-Object System.Text.UTF8Encoding($false)))` (UTF-8 no BOM) or the YAML/front matter parse will fail with "mapping value is not allowed".
- The site's category for this kind of post is `R语言` (check with the term page / `cats` count before inventing categories).
- Files may be ~75 MB: do not read them with the Read tool or `Get-Content` fully; use a single `.ReadToEnd()` inside the script.
- Never edit the content file with Edit/Write tools when it is huge — regenerate it with the script instead.

## Verification checklist
- [ ] First lines of the post file now start with `---` front matter.
- [ ] `hugo build` emits `post/YYYY/MM/DD/<slug>/index.html` (no `/post/1/01/01`).
- [ ] Post is listed under category `R语言`.
- [ ] Browser check: left TOC column is fixed/sticky, reading text is centered, nothing overlaps (viewport and <900px single column).
- [ ] Backup of original preserved before overwrite.
