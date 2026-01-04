import os
import json
from dotenv import load_dotenv

load_dotenv()


DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


def _fallback_parse(text: str) -> dict:
    return {
        "title": text.strip()[:80] if text.strip() else "Untitled",
        "description": None,
        "due_at": None,
        "priority": "medium",
        "tags": [],
        "status": "pending",
    }


def _qwen_client():
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        return None
    from openai import OpenAI
    return OpenAI(api_key=api_key, base_url=DASHSCOPE_BASE_URL)


def parse_task_from_text(text: str) -> dict:
    print("parse_task_from_text called")
    client = _qwen_client()
    print("qwen client is None?", client is None)

    if client is None:
        return _fallback_parse(text)

    prompt = (
        "Extract a task from the user's text and output ONLY valid JSON with keys:\n"
        "title (string), description (string|null), due_at (ISO8601 datetime string|null, MUST be like 2026-01-05T15:00:00),\n"
        "priority (low|medium|high), tags (array of strings), status (pending|in_progress|completed).\n\n"
        f"User text:\n{text}\n"
    )

    try:
        
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {"role": "system", "content": "Return only JSON. No extra text."},
                {"role": "user", "content": prompt},
            ],
        )

        
        content = (resp.choices[0].message.content or "").strip()
        print("LLM raw output >>>", content)
        print("LLM raw output <<<")

        
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1 and end > start:
            content_json = content[start : end + 1]
        else:
            content_json = content

        data = json.loads(content_json)
        if not isinstance(data, dict):
            return _fallback_parse(text)

        
        data.setdefault("title", text.strip()[:80])
        data.setdefault("description", None)
        data.setdefault("priority", "medium")
        data.setdefault("tags", [])
        data.setdefault("status", "pending")
        data.setdefault("due_at", None)
        return data

    except Exception as e:
        print("LLM call failed:", repr(e))
        return _fallback_parse(text)


def breakdown_task(title: str, description: str | None) -> list[dict]:
    client = _qwen_client()
    if client is None:
        base = title.strip()[:60] if title else "Task"
        return [{"title": f"{base} - step {i+1}", "description": None} for i in range(3)]

    prompt = (
        "Split the following task into 3-7 actionable subtasks.\n"
        'Return ONLY JSON array, each item: { "title": "...", "description": null }.\n\n'
        f"Task title: {title}\n"
        f"Task description: {description}\n"
    )

    try:
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {"role": "system", "content": "Return only JSON array. No extra text."},
                {"role": "user", "content": prompt},
            ],
        )
        content = resp.choices[0].message.content.strip()
        data = json.loads(content)
        if isinstance(data, list):
            
            out = []
            for item in data:
                if isinstance(item, dict) and item.get("title"):
                    out.append({"title": item["title"], "description": item.get("description")})
                elif isinstance(item, str):
                    out.append({"title": item, "description": None})
            return out if out else [{"title": f"{title} - step 1", "description": None}]
        return [{"title": str(data), "description": None}]
    except Exception:
        base = title.strip()[:60] if title else "Task"
        return [{"title": f"{base} - step {i+1}", "description": None} for i in range(3)]


def summarize_tasks(tasks: list[dict]) -> str:
    total = len(tasks)
    by_status = {"pending": 0, "in_progress": 0, "completed": 0}
    by_priority = {"low": 0, "medium": 0, "high": 0}

    for t in tasks:
        s = t.get("status", "pending")
        p = t.get("priority", "medium")
        if s in by_status:
            by_status[s] += 1
        if p in by_priority:
            by_priority[p] += 1

    lines = []
    lines.append(f"Total tasks: {total}")
    lines.append(f"Status: pending={by_status['pending']}, in_progress={by_status['in_progress']}, completed={by_status['completed']}")
    lines.append(f"Priority: low={by_priority['low']}, medium={by_priority['medium']}, high={by_priority['high']}")
    return "\n".join(lines)

def smart_search_tasks(query: str, tasks: list[dict], k: int = 5) -> list[int]:
    """
    用千问做语义检索：返回最相关的 task_id 列表
    tasks: [{"id":1,"title":"...","description":"...","tags":[...], ...}, ...]
    """
    client = _qwen_client()
    if client is None:
        
        q = query.lower()
        scored = []
        for t in tasks:
            text = f"{t.get('title','')} {t.get('description','')} {t.get('tags',[])}".lower()
            score = text.count(q) if q else 0
            scored.append((score, t["id"]))
        scored.sort(reverse=True)
        return [tid for _, tid in scored[:k]]

    compact = []
    for t in tasks[:200]:
        compact.append({
            "id": t["id"],
            "title": (t.get("title") or "")[:80],
            "description": (t.get("description") or "")[:120],
            "tags": t.get("tags") or [],
            "status": t.get("status"),
            "priority": t.get("priority"),
        })

    prompt = (
        "You are a semantic search engine for a task manager.\n"
        "Given a user query and a list of tasks, return ONLY JSON:\n"
        '{"task_ids":[1,2,3]}\n'
        f"Return at most {k} ids, ordered by relevance (best first).\n\n"
        f"Query: {query}\n"
        f"Tasks: {json.dumps(compact, ensure_ascii=False)}\n"
    )

    try:
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {"role": "system", "content": "Return only JSON. No extra text."},
                {"role": "user", "content": prompt},
            ],
        )
        content = (resp.choices[0].message.content or "").strip()

        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1 and end > start:
            content = content[start:end+1]

        data = json.loads(content)
        ids = data.get("task_ids", [])
        out = []
        seen = set()
        for x in ids:
            try:
                xi = int(x)
                if xi not in seen:
                    seen.add(xi)
                    out.append(xi)
            except Exception:
                continue
        return out[:k]
    except Exception:
        return []


def similar_tasks(task_id: int, tasks: list[dict], k: int = 5) -> list[int]:
    """
    给定 task_id，返回最相似的其它 task_id 列表
    """
    target = None
    for t in tasks:
        if t["id"] == task_id:
            target = t
            break
    if target is None:
        return []

    query = f"Find tasks similar to: title={target.get('title')} description={target.get('description')} tags={target.get('tags')}"
    ids = smart_search_tasks(query, tasks, k=k + 1)
    ids = [x for x in ids if x != task_id]
    return ids[:k]