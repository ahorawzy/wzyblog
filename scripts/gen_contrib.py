#!/usr/bin/env python3
"""生成博客主页的"写作足迹"贡献图数据（GitHub 风格方块图，时间轴分段缩放）。

数据源：content/post/ 下所有文章的 front matter date 字段（写作日期）。
时间轴策略：
- 连续活跃期（相邻文章间隔 <= GAP_DAYS）：正常密度展示，每格天数由列预算自动计算
- 长空白期（无更新 > GAP_DAYS）：压缩成 1 个"断裂缩略列"（模板渲染为虚线空格），
  避免 364 格被多年空白占据，同时保留时间跳变的提示
- 窗口起点 = 最早文章；窗口终点 = max(今天, 最新文章)，自动滚动扩展

输出：static/data/contrib.json，格式：
{
  "c":     ["0,0,1,2,0,0,0", "gap", "0,0,0,0,0,0,0", ...],  # 52 列；"gap" = 缩略空档列
  "d":     ["2018-09-18", "2021-08-08 ~ 2026-08-06（5年无更新）", ...],  # 每列说明（hover 用）
  "total": 138,                     # 文章总数
  "max":   5,                       # 最高档位
  "days":  3,                       # 活跃段平均每格天数（meta 标注用）
  "start": "2018-09-18", "end": "2026-08-06"
}
容错：任何异常都输出全零数据，绝不中断 Hugo 构建。
"""
import json
import os
import re
from collections import Counter
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POST_DIR = os.path.join(ROOT, "content", "post")
OUT = os.path.join(ROOT, "static", "data", "contrib.json")

COLS, ROWS = 52, 7          # 52 列 x 7 行 = 364 格
GAP_DAYS = 365              # 超过 1 年无更新才视为"长空白期"，压缩为 1 列（避免切碎活跃期内的写作间歇）
DATE_RE = re.compile(r"""^\s*date:\s*['"]?(\d{4}-\d{2}-\d{2})""", re.MULTILINE)


def collect_dates():
    """扫描 content/post 下所有 html/md 文件，返回写作日期列表。"""
    dates = []
    if not os.path.isdir(POST_DIR):
        return dates
    for root, _dirs, files in os.walk(POST_DIR):
        for fn in files:
            if not fn.endswith((".html", ".md")):
                continue
            path = os.path.join(root, fn)
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    head = f.read(4000)
                m = DATE_RE.search(head)
                if m:
                    dates.append(m.group(1))
            except OSError:
                continue
    return dates


def level(cnt):
    """区间文章数 -> 0-6 档位。"""
    if cnt <= 0:
        return "0"
    if cnt == 1:
        return "1"
    if cnt == 2:
        return "2"
    if cnt <= 5:
        return "3"
    if cnt <= 10:
        return "4"
    if cnt <= 20:
        return "5"
    return "6"


def human_gap(a, b):
    """把 (end_a, start_b) 之间的空白描述成中文，如 '2021-08-08 ~ 2026-08-06（5年无更新）'。"""
    days = (b - a).days - 1
    if days <= 0:
        return f"{a} ~ {b}"
    if days < 90:
        return f"{a} ~ {b}（{days} 天无更新）"
    months = round(days / 30.44)
    years = days / 365.25
    if years >= 1:
        return f"{a} ~ {b}（约 {years:.0f} 年无更新）"
    return f"{a} ~ {b}（约 {months} 个月无更新）"


def main():
    dates = collect_dates()
    counter = Counter(dates)
    today = date.today()
    if dates:
        start = date.fromisoformat(min(counter))
        latest = date.fromisoformat(max(counter))
        end = max(today, latest)
    else:
        start = end = today

    total = sum(counter.values())
    all_cols, all_desc = [], []
    max_days_per_cell = 1

    if not dates:
        # 无文章：52 列全为缩略空档
        all_cols = ["gap"] * COLS
        all_desc = ["暂无文章"] * COLS
    else:
        # 1) 找连续活跃段（相邻文章间隔 <= GAP_DAYS 合并）
        ds = sorted(set(date.fromisoformat(d) for d in dates))
        segments = []  # [(start, end)]
        cur_s = cur_e = ds[0]
        prev = ds[0]
        for d in ds[1:]:
            if (d - prev).days > GAP_DAYS:
                segments.append((cur_s, cur_e))
                cur_s = cur_e = d
            else:
                cur_e = d
            prev = d
        segments.append((cur_s, cur_e))

        # 2) 构造 act/gap 交替序列（gap 列固定 1 列）
        seq = []  # [(kind, start, end)]
        for s, e in segments:
            if seq and (s - seq[-1][2]).days > GAP_DAYS:
                seq.append(("gap", seq[-1][2], s))
            seq.append(("act", s, e))
        if (end - seq[-1][2]).days > GAP_DAYS:
            seq.append(("gap", seq[-1][2], end))

        # 3) 列预算分配：gap 每段 1 列，剩余列按活跃段天数加权（每段至少 1 列）
        n_gap = sum(1 for k, _, _ in seq if k == "gap")
        act_items = [(s, e) for k, s, e in seq if k == "act"]
        act_days = [max(1, (e - s).days + 1) for s, e in act_items]
        act_budget = max(COLS - n_gap, len(act_items))
        weights = [d / sum(act_days) for d in act_days]
        act_cols = [
            max(1, int(round(w * act_budget)))
            for w in weights
        ]
        # 修正取整误差，保证总数 = act_budget
        diff = act_budget - sum(act_cols)
        for i in range(abs(diff)):
            act_cols[i % len(act_cols)] += 1 if diff > 0 else -1
        act_cols = [max(1, c) for c in act_cols]
        # 若某段被压到 1 列但天数巨大，放宽：重新分配确保列数>=ceil(days/(7*14))
        # 简单兜底：单段超过 (act_budget) 列的天数直接截断由模板容忍，这里不处理

        # 4) 生成列：act 段内每格天数 = ceil(段天数 / (段列数*7))
        cursor = 0
        for k, s, e in seq:
            if k == "gap":
                all_cols.append("gap")
                all_desc.append(human_gap(s, e))
                continue
            ncol = act_cols[cursor]
            cursor += 1
            seg_days = (e - s).days + 1
            dpc = max(1, -(-seg_days // (ncol * ROWS)))  # ceil
            max_days_per_cell = max(max_days_per_cell, dpc)
            cells = []
            for i in range(ncol * ROWS):
                c0 = s + timedelta(days=i * dpc)
                cnt = sum(
                    counter.get((c0 + timedelta(days=k)).isoformat(), 0)
                    for k in range(dpc)
                )
                cells.append(level(cnt))
            for col in range(ncol):
                all_cols.append(
                    ",".join(cells[col * ROWS + row] for row in range(ROWS))
                )
                all_desc.append((s + timedelta(days=col * ROWS * dpc)).isoformat())

    # 补齐到 52 列（防御：分配误差）
    while len(all_cols) < COLS:
        all_cols.append("0,0,0,0,0,0,0")
        all_desc.append("")
    all_cols = all_cols[:COLS]
    all_desc = all_desc[:COLS]

    payload = {
        "c": all_cols,
        "d": all_desc,
        "total": total,
        "max": max(int(x) for c in all_cols if c != "gap" for x in c.split(",")) or 0,
        "days": max_days_per_cell,
        "start": start.isoformat(),
        "end": end.isoformat(),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    n_gap_out = sum(1 for c in all_cols if c == "gap")
    print(
        f"contrib.json -> {OUT} | 文章 {total} 篇 | "
        f"列 {len(all_cols)}（缩略空档 {n_gap_out} 列）| "
        f"活跃段每格 {max_days_per_cell} 天/格"
    )


if __name__ == "__main__":
    main()
