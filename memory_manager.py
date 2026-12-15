import json
import os
from datetime import datetime

MEMORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vyre_memory.json")

DEFAULT_MEMORY = {
    "likes": [],
    "dislikes": [],
    "observations": [],
    "future_plans": [],
    "recent_chats": [],
}


def load_memory() -> dict:
    if not os.path.exists(MEMORY_FILE):
        return dict(DEFAULT_MEMORY)
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k, v in DEFAULT_MEMORY.items():
            data.setdefault(k, list(v))
        return data
    except Exception:
        return dict(DEFAULT_MEMORY)


def save_memory(data: dict):
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[Memory Save Error] {e}")


def format_memory_for_prompt() -> str:
    mem = load_memory()
    parts = []
    if mem["likes"]:
        parts.append("User likes: " + "; ".join(mem["likes"][-10:]))
    if mem["dislikes"]:
        parts.append("User dislikes: " + "; ".join(mem["dislikes"][-10:]))
    if mem["observations"]:
        parts.append("Observations about user: " + "; ".join(mem["observations"][-10:]))
    if mem["future_plans"]:
        parts.append("Future plans/goals: " + "; ".join(mem["future_plans"][-8:]))
    return "\n".join(parts) if parts else "No saved notes about the user yet."


def record_interaction(user_text: str, ai_reply: str, extracted: dict = None):
    mem = load_memory()
    mem["recent_chats"].append(
        {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "user": user_text,
            "vyre": ai_reply,
        }
    )
    mem["recent_chats"] = mem["recent_chats"][-15:]

    if extracted:
        for key in ("likes", "dislikes", "observations", "future_plans"):
            val = extracted.get(key)
            if isinstance(val, str) and val.strip() and val.strip() not in mem[key]:
                mem[key].append(val.strip())
                mem[key] = mem[key][-20:]

    save_memory(mem)
