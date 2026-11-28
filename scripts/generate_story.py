#!/usr/bin/env python3
"""调用 OpenAI 兼容接口生成今天的「每日一记」，并写入 data/daily.json。

需要环境变量：
  LLM_API_KEY   必填，模型服务商的 Key
  LLM_BASE_URL  可选，默认 https://api.deepseek.com/v1
  LLM_MODEL     可选，默认 deepseek-chat

未配置 Key 或调用失败时返回非 0，由工作流回退为一言兜底。
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

FILE = "data/daily.json"
CATEGORIES = ["科技", "AI", "育娃", "时事", "随笔"]
TZ = timezone(timedelta(hours=8))


def read_entries():
    try:
        with open(FILE, encoding="utf-8") as f:
            raw = json.load(f)
        return raw if isinstance(raw, list) else raw.get("entries", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def build_prompt(recent):
    recent_text = "\n".join(recent) if recent else "（暂无历史记录）"
    return f"""请写一篇中文短篇小说，作为个人博客「每日一记」今天的更新。

硬性要求：
1. 只输出一个 JSON 对象，不要 Markdown 代码块，不要任何解释。格式：
{{"title": "标题", "category": "分类", "text": "第一段\\n\\n第二段\\n\\n第三段"}}
2. category 只能从这四个里选一个：科技、AI、育娃、时事。
3. 正文 400-700 个汉字，6-8 个自然段，段落之间用两个换行符分隔。
4. 虚构故事，可以有近未来设定，但不得编造真实公司、真实人物、真实事件或数据，不要假装引用新闻。
5. 要有具体场景、细节和情绪落点，结尾不要鸡汤化、不要说教。
6. 避免与这些最近的篇目在题材上重复：
{recent_text}

今天请重点围绕「{CATEGORIES[datetime.now(TZ).timetuple().tm_yday % 4]}」这个方向构思，但分类仍按故事实际内容选择。"""


def main():
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    entries = read_entries()
    if any(e.get("date") == today for e in entries):
        print(f"今天（{today}）已有记录，跳过。")
        return 0

    api_key = (os.environ.get("LLM_API_KEY") or "").strip()
    if not api_key:
        print("未配置 LLM_API_KEY，跳过 AI 生成。", file=sys.stderr)
        return 2

    base = (os.environ.get("LLM_BASE_URL") or "https://api.deepseek.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL") or "deepseek-chat"

    recent = [f"{e.get('category', '')}｜{e.get('title', '')}" for e in entries[:5]]
    payload = {
        "model": model,
        "temperature": 1.1,
        "max_tokens": 2000,
        "messages": [
            {
                "role": "system",
                "content": "你是一位擅长写中文短篇小说的作者，文字克制、具体，善于用细节收尾。",
            },
            {"role": "user", "content": build_prompt(recent)},
        ],
    }

    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        content = result["choices"][0]["message"]["content"]
        match = re.search(r"\{[\s\S]*\}", content)
        story = json.loads(match.group(0) if match else content)
    except Exception as err:
        print(f"AI 生成失败：{err}", file=sys.stderr)
        return 1

    title = str(story.get("title", "")).strip()
    category = str(story.get("category", "")).strip()
    text = str(story.get("text", "")).strip()

    if not title or not text:
        print("模型返回缺少标题或正文。", file=sys.stderr)
        return 1
    if category not in CATEGORIES:
        category = "随笔"

    entry = {
        "date": today,
        "title": title,
        "category": category,
        "text": text,
        "source": "AI 创作",
    }

    entries.append(entry)
    entries.sort(key=lambda e: str(e.get("date", "")), reverse=True)
    entries = entries[:400]

    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"已生成并写入｜{today}｜{category}｜{title}｜{len(text)} 字")
    return 0


if __name__ == "__main__":
    sys.exit(main())
