#!/usr/bin/env python3
"""发布一篇「每日一记」到 data/daily.json。

支持两种写法：
  1. JSON 文件/标准输入（推荐，正文较长时好排版）
     python scripts/publish_story.py --file story.json
  2. 命令行参数
     python scripts/publish_story.py --title "标题" --category AI --text "第一段..."

story.json 结构：
  {"title": "...", "category": "AI", "text": "第一段\n\n第二段", "source": "AI 创作"}

同一天已有记录时覆盖（方便重新生成）；日期默认北京时间今天，可用 --date 指定。
"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone

FILE = "data/daily.json"
CATEGORIES = ["科技", "AI", "育娃", "时事", "随笔"]
TZ = timezone(timedelta(hours=8))


def load_entries():
    try:
        with open(FILE, encoding="utf-8") as f:
            raw = json.load(f)
        return raw if isinstance(raw, list) else raw.get("entries", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def main():
    parser = argparse.ArgumentParser(description="发布一篇每日一记")
    parser.add_argument("--file", help="包含 title/category/text 的 JSON 文件，- 表示标准输入")
    parser.add_argument("--stdin", action="store_true", help="从标准输入读取 JSON")
    parser.add_argument("--title", help="标题")
    parser.add_argument("--category", choices=CATEGORIES, help="分类")
    parser.add_argument("--text", help="正文，段落之间空一行")
    parser.add_argument("--source", default="AI 创作", help="来源标签，默认「AI 创作」")
    parser.add_argument("--date", help="发布日期 YYYY-MM-DD，默认北京时间今天")
    args = parser.parse_args()

    data = {}
    if args.stdin or args.file:
        if args.stdin or args.file == "-":
            data = json.load(sys.stdin)
        else:
            with open(args.file, encoding="utf-8") as f:
                data = json.load(f)

    title = (args.title or data.get("title") or "").strip()
    category = (args.category or data.get("category") or "").strip()
    text = (args.text or data.get("text") or "").strip()
    source = (args.source or data.get("source") or "AI 创作").strip()

    if not title:
        sys.exit("缺少标题：--title 或 JSON 中的 title")
    if category not in CATEGORIES:
        sys.exit(f"分类必须是 {'/'.join(CATEGORIES)} 之一，当前为：{category or '空'}")
    if not text:
        sys.exit("缺少正文：--text 或 JSON 中的 text")

    date = args.date or datetime.now(TZ).strftime("%Y-%m-%d")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        sys.exit(f"日期格式应为 YYYY-MM-DD，当前为：{date}")

    entries = load_entries()
    entry = {"date": date, "title": title, "category": category, "text": text, "source": source}

    index = next((i for i, e in enumerate(entries) if e.get("date") == date), None)
    action = "覆盖" if index is not None else "新增"
    if index is None:
        entries.append(entry)
    else:
        entries[index] = entry

    entries.sort(key=lambda e: str(e.get("date", "")), reverse=True)
    entries = entries[:400]

    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"{action}成功｜{date}｜{category}｜{title}｜{len(text)} 字")


if __name__ == "__main__":
    main()
