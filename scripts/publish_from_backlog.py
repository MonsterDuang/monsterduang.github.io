#!/usr/bin/env python3
"""从 data/backlog.json 取一篇故事，发布为今天的「每日一记」。

库存为空时以退出码 2 结束，由工作流回退到「一言」兜底。
同一天已有记录则直接跳过（退出码 0）。
"""
import json
import sys
from datetime import datetime, timedelta, timezone

BACKLOG = "data/backlog.json"
OUTPUT = "data/daily.json"
TZ = timezone(timedelta(hours=8))


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    entries = read_json(OUTPUT, [])
    if not isinstance(entries, list):
        entries = entries.get("entries", [])

    if any(e.get("date") == today for e in entries):
        print(f"今天（{today}）已有记录，跳过。")
        return 0

    backlog = read_json(BACKLOG, [])
    if not isinstance(backlog, list):
        backlog = []

    while backlog and not (str(backlog[0].get("title", "")).strip() and str(backlog[0].get("text", "")).strip()):
        backlog.pop(0)  # 跳过残缺条目

    if not backlog:
        print("故事库存为空。", file=sys.stderr)
        return 2

    story = backlog.pop(0)
    entry = {
        "date": today,
        "title": str(story["title"]).strip(),
        "category": str(story.get("category", "随笔")).strip(),
        "text": str(story["text"]).strip(),
        "source": str(story.get("source", "AI 创作")).strip(),
    }

    entries.append(entry)
    entries.sort(key=lambda e: str(e.get("date", "")), reverse=True)
    entries = entries[:400]

    write_json(OUTPUT, entries)
    write_json(BACKLOG, backlog)
    print(f"已发布库存故事｜{today}｜{entry['category']}｜{entry['title']}｜剩余 {len(backlog)} 篇")
    return 0


if __name__ == "__main__":
    sys.exit(main())
