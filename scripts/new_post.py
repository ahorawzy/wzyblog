#!/usr/bin/env python3
"""新建博客文章（纯 Markdown，不需要 RStudio / R）。

用法：双击项目根目录的「新建文章.bat」，或：
    python scripts/new_post.py "文章标题"
slug 由标题自动转拼音生成（需要 pypinyin：pip install pypinyin），可手动修改。
"""
import os
import re
import subprocess
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POST_DIR = os.path.join(ROOT, "content", "post")
AUTHOR = "王致远"
MAX_SLUG = 40


def make_slug(title):
    try:
        from pypinyin import lazy_pinyin
        text = "-".join(lazy_pinyin(title))
    except ImportError:
        print("（未安装 pypinyin，无法转拼音：pip install pypinyin）")
        text = title
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    if len(text) > MAX_SLUG:
        text = text[:MAX_SLUG].rsplit("-", 1)[0] or text[:MAX_SLUG]
    return text or "post"


def existing_categories():
    cats = set()
    for name in os.listdir(POST_DIR):
        if not name.endswith((".md", ".Rmd")):
            continue
        try:
            with open(os.path.join(POST_DIR, name), encoding="utf-8") as f:
                head = f.read(800)
        except OSError:
            continue
        m = re.search(r"^categories:\s*\n((?:\s+-\s+.*\n)+)", head, re.M)
        if m:
            cats.update(x.strip() for x in re.findall(r"-\s+(.*)", m.group(1)))
    return sorted(cats)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    title = " ".join(sys.argv[1:]).strip() or input("请输入文章标题：").strip()
    if not title:
        print("标题不能为空")
        return 1

    slug = make_slug(title)
    s = input(f"slug（回车使用 {slug}）：").strip()
    if s:
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower() or slug

    cats = existing_categories()
    category = ""
    if cats:
        print("已有分类：")
        for i, c in enumerate(cats, 1):
            print(f"  {i}. {c}")
    c = input("分类（输入编号或新名称，回车跳过）：").strip()
    if c.isdigit() and 1 <= int(c) <= len(cats):
        category = cats[int(c) - 1]
    else:
        category = c

    today = date.today().isoformat()
    path = os.path.join(POST_DIR, f"{today}-{slug}.md")
    if os.path.exists(path):
        print("文件已存在：", path)
        return 1

    lines = ["---", f"title: {title}", f"author: {AUTHOR}", f"date: '{today}'",
             f"slug: {slug}"]
    if category:
        lines += ["categories:", f"  - {category}"]
    lines += ["---", "", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))

    print("已创建：", path)
    try:
        subprocess.Popen(f'code "{ROOT}" "{path}"', shell=True)
    except OSError:
        os.startfile(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
