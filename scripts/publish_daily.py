#!/usr/bin/env python3
"""每日一记：向 data/daily.json 追加一条手动指定内容的当天记录。

需要 DAILY_TEXT 环境变量，未提供则报错退出（日常内容由 generate_story.py 生成）。
同一天已有记录则直接跳过，避免重复提交。
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

FILE = "data/daily.json"
TZ = timezone(timedelta(hours=8))  # Asia/Shanghai
today = datetime.now(TZ).strftime("%Y-%m-%d")

try:
    with open(FILE, encoding="utf-8") as f:
        raw = json.load(f)
    entries = raw if isinstance(raw, list) else raw.get("entries", [])
except (FileNotFoundError, json.JSONDecodeError):
    entries = []

if any(e.get("date") == today for e in entries):
    print(f"今天（{today}）已有记录，跳过。")
    sys.exit(0)

custom = (os.environ.get("DAILY_TEXT") or "").strip()

if not custom:
    print("未提供 DAILY_TEXT，日常内容请由 generate_story.py 生成。", file=sys.stderr)
    sys.exit(1)

entry = {"date": today, "text": custom, "source": "手记"}

entries.append(entry)
entries.sort(key=lambda e: str(e.get("date", "")), reverse=True)
entries = entries[:400]  # 最多保留 400 条

with open(FILE, "w", encoding="utf-8") as f:
    json.dump(entries, f, ensure_ascii=False, indent=2)
    f.write("\n")

print(f"已写入 {today}：{entry['text'][:40]}")
