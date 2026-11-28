#!/usr/bin/env python3
"""每日一记：向 data/daily.json 追加一条当天记录。

有 DAILY_TEXT 环境变量时发布自定义内容，否则自动抓取一条一言。
同一天已有记录则直接跳过，避免重复提交。
"""
import json
import os
import sys
import urllib.request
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

if custom:
    entry = {"date": today, "text": custom, "source": "手记"}
else:
    req = urllib.request.Request(
        "https://v1.hitokoto.cn/?encode=json&charset=utf-8",
        headers={"User-Agent": "monsterduang.github.io daily bot"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = (data.get("hitokoto") or "").strip()
        if not text:
            raise ValueError("接口返回内容为空")
    except Exception as err:
        print(f"一言获取失败：{err}", file=sys.stderr)
        sys.exit(1)

    entry = {"date": today, "text": text, "source": "一言"}
    if data.get("from"):
        entry["from"] = data["from"]
    if data.get("from_who"):
        entry["from_who"] = data["from_who"]

entries.append(entry)
entries.sort(key=lambda e: str(e.get("date", "")), reverse=True)
entries = entries[:400]  # 最多保留 400 条

with open(FILE, "w", encoding="utf-8") as f:
    json.dump(entries, f, ensure_ascii=False, indent=2)
    f.write("\n")

print(f"已写入 {today}：{entry['text'][:40]}")
