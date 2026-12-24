#!/usr/bin/env python3
"""新建博客文章（纯 Markdown，不需要 RStudio / R）。

每篇文章一个文件夹：content/post/日期-slug/index.md，图片放在该文件夹内。

用法：双击项目根目录的「新建文章.bat」，或：
    python scripts/new_post.py "文章标题"
slug 由标题经本地离线翻译成英文生成（pip install argostranslate，首次会下载模型），
失败时退回拼音（pypinyin），可手动修改。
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


STOP_WORDS = {"a", "an", "the", "of", "to", "is", "are", "and", "in", "on", "for"}


def translate_local(title):
    """本地离线翻译中文 -> 英文（argostranslate）。首次使用会下载一次语言包。"""
    # 新版 torch 默认 weights_only=True，会导致 argos 自带的 stanza 分词模型加载失败
    import torch
    _load = torch.load
    torch.load = lambda *a, **k: _load(*a, **{**k, "weights_only": False})
    import argostranslate.package as pkg
    import argostranslate.translate as tr

    def has_model():
        langs = {l.code: l for l in tr.get_installed_languages()}
        z, e = langs.get("zh"), langs.get("en")
        return bool(z and e and z.get_translation(e))

    if not has_model():
        print("首次使用：正在下载 zh→en 翻译模型（约 100MB，仅一次）...")
        pkg.update_package_index()
        p = next(p for p in pkg.get_available_packages()
                 if p.from_code == "zh" and p.to_code == "en")
        pkg.install_from_path(p.download())
    return tr.translate(title, "zh", "en")


def make_slug(title):
    text = title
    if re.search(r"[\u4e00-\u9fff]", title):
        try:
            text = translate_local(title)
            words = [w for w in re.split(r"[^a-zA-Z0-9]+", text.lower()) if w]
            text = "-".join(w for w in words if w not in STOP_WORDS) or "-".join(words)
        except Exception as e:  # 未安装 / 下载失败时退回拼音
            print(f"（本地翻译不可用：{e.__class__.__name__}，退回拼音；可 pip install argostranslate）")
            try:
                from pypinyin import lazy_pinyin
                text = "-".join(lazy_pinyin(title))
            except ImportError:
                pass
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    if len(text) > MAX_SLUG:
        text = text[:MAX_SLUG].rsplit("-", 1)[0] or text[:MAX_SLUG]
    return text or "post"


def existing_categories():
    cats = set()
    for name in os.listdir(POST_DIR):
        full = os.path.join(POST_DIR, name)
        if os.path.isdir(full):
            candidates = [os.path.join(full, "index.md"), os.path.join(full, "index.Rmd")]
        else:
            candidates = [full] if name.endswith((".md", ".Rmd")) else []
        for c in candidates:
            if not os.path.isfile(c):
                continue
            try:
                with open(c, encoding="utf-8") as f:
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
    post_folder = os.path.join(POST_DIR, f"{today}-{slug}")
    path = os.path.join(post_folder, "index.md")
    if os.path.exists(post_folder):
        print("文章文件夹已存在：", post_folder)
        return 1
    os.makedirs(post_folder)

    lines = ["---", f"title: {title}", f"author: {AUTHOR}", f"date: '{today}'",
             f"slug: {slug}"]
    if category:
        lines += ["categories:", f"  - {category}"]
    lines += ["---", "", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))

    print("已创建：", path)
    print("提示：文章引用的图片请放在同一文件夹下，用相对路径引用，如 ![说明](pic.png)")
    try:
        subprocess.Popen(f'code "{ROOT}" "{path}"', shell=True)
    except OSError:
        os.startfile(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
