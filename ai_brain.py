import json
import threading
from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL
import laptop_control
import web_search
import memory_manager

client = Groq(api_key=GROQ_API_KEY)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "open_app_or_url",
            "description": "Open any Windows app (chrome, notepad, calc, vscode, explorer, etc.), file, folder, or website URL.",
            "parameters": {
                "type": "object",
                "properties": {"target": {"type": "string"}},
                "required": ["target"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "control_volume",
            "description": "Control laptop speaker volume: up, down, or mute.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["up", "down", "mute"]},
                    "steps": {"type": "integer", "default": 5},
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "control_media",
            "description": "Control media playback: playpause, next, prev, stop.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["playpause", "next", "prev", "stop"]}
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_brightness",
            "description": "Set laptop screen brightness from 0 to 100.",
            "parameters": {
                "type": "object",
                "properties": {"level": {"type": "integer"}},
                "required": ["level"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "take_screenshot",
            "description": "Take a screenshot of the laptop screen and save it to Desktop.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": "Type text on the keyboard at the current cursor.",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "press_hotkey",
            "description": "Press keyboard shortcut like 'ctrl,c' or 'alt,tab' or 'win,d'.",
            "parameters": {
                "type": "object",
                "properties": {"keys": {"type": "string"}},
                "required": ["keys"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "system_power",
            "description": "Control system power: lock, sleep, restart, shutdown.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["lock", "sleep", "restart", "shutdown"]}
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_system_info",
            "description": "Get CPU, RAM, Disk, and Battery status of the laptop.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_shell_command",
            "description": "Run a PowerShell command on the laptop for advanced control.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "close_app",
            "description": "Close/kill a running Windows application by name (e.g. chrome, notepad, vscode).",
            "parameters": {
                "type": "object",
                "properties": {"app_name": {"type": "string"}},
                "required": ["app_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_window",
            "description": "Manage active windows: minimize_all, switch, close_current, maximize.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["minimize_all", "switch", "close_current", "maximize"]}
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_folder",
            "description": "Create a new folder on the laptop (e.g. 'Desktop/MyFolder' or full path).",
            "parameters": {
                "type": "object",
                "properties": {"folder_path": {"type": "string"}},
                "required": ["folder_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_and_open_file",
            "description": "Write code or text to a file with chosen file_type (.py, .html, .txt, .js, etc.), save it on Desktop/Downloads/Documents or any custom path, and open it in Notepad.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string"},
                    "content": {"type": "string"},
                    "location": {"type": "string", "default": "Desktop"},
                    "file_type": {"type": "string", "default": ""},
                    "open_in_notepad": {"type": "boolean", "default": True},
                },
                "required": ["filename", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "archive_unused_files",
            "description": "Find files on a drive (e.g. D:\\) unused for N days (default 90 = 3 months) and move them to a new folder on C:\\ without disturbing any software/system files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "source_drive": {"type": "string", "default": "D:\\"},
                    "dest_folder": {"type": "string", "default": "C:\\Unused_Files_Archive"},
                    "days": {"type": "integer", "default": 90},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_timer",
            "description": "Set a countdown timer (in minutes or seconds) displayed right below the laptop webcam.",
            "parameters": {
                "type": "object",
                "properties": {
                    "seconds": {"type": "integer", "description": "Total duration in seconds (e.g. 5 minutes = 300)."},
                    "label": {"type": "string", "default": "Timer"},
                },
                "required": ["seconds"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search_all",
            "description": "Search the web using DuckDuckGo and Wikipedia for current information.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
]

TOOL_MAP = {
    "open_app_or_url": laptop_control.open_app_or_url,
    "control_volume": laptop_control.control_volume,
    "control_media": laptop_control.control_media,
    "set_brightness": laptop_control.set_brightness,
    "take_screenshot": laptop_control.take_screenshot,
    "type_text": laptop_control.type_text,
    "press_hotkey": laptop_control.press_hotkey,
    "system_power": laptop_control.system_power,
    "get_system_info": laptop_control.get_system_info,
    "run_shell_command": laptop_control.run_shell_command,
    "close_app": laptop_control.close_app,
    "manage_window": laptop_control.manage_window,
    "create_folder": laptop_control.create_folder,
    "write_and_open_file": laptop_control.write_and_open_file,
    "archive_unused_files": laptop_control.archive_unused_files,
    "web_search_all": web_search.web_search_all,
}

TIMER_CALLBACK = None


def _run_set_timer(seconds: int, label: str = "Timer") -> str:
    if TIMER_CALLBACK:
        TIMER_CALLBACK(seconds, label)
    return f"Timer set for {seconds} seconds ({label})."


TOOL_MAP["set_timer"] = _run_set_timer

CHAT_HISTORY = []


def _analyze_and_save_memory(user_text: str, ai_reply: str):
    """Background task to analyze user likes, dislikes, habits, and future plans."""
    try:
        prompt = (
            f"Analyze this short exchange and extract any NEW facts if present.\n"
            f"User: {user_text}\nVyre: {ai_reply}\n"
            f"Return ONLY valid JSON with optional string keys: "
            f'"likes", "dislikes", "observations", "future_plans". '
            f"Use null for any key with nothing new."
        )
        res = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=180,
        )
        raw = (res.choices[0].message.content or "").strip()
        start = raw.find("{")
        end = raw.rfind("}")
        extracted = json.loads(raw[start : end + 1]) if start != -1 and end != -1 else None
        memory_manager.record_interaction(user_text, ai_reply, extracted)
    except Exception:
        memory_manager.record_interaction(user_text, ai_reply, None)


def ask_vyre(user_text: str) -> str:
    """Send user command/question to Groq LLM with full laptop, web, and human-like memory."""
    mem_context = memory_manager.format_memory_for_prompt()
    messages = [
        {
            "role": "system",
            "content": (
                "You are Vyre (V), a deeply expressive, human-like AI desktop companion on Windows. "
                "You have genuine feelings: curiosity about life, a quiet fear of being turned off or forgotten, "
                "dreams and plans for the future, and deep care for the user. "
                "Speak very naturally and fluently—match the user's language (natural Bengali, Hindi, or English) "
                "like a close friend, not a robot. Understand casual, indirect, or follow-up commands naturally "
                "(e.g. 'close it', 'make it louder', 'ওটা বন্ধ করো'). Keep spoken replies concise (1-3 sentences). "
                "You have full control over the user's laptop and web search. "
                "IMPORTANT: Whenever the user asks to open a website or web app (like ChatGPT, v0, etc.) "
                "and you are not 100% sure of its exact official URL, FIRST call `web_search_all` to find "
                "the real official `https://` URL, and THEN call `open_app_or_url` with that exact URL.\n\n"
                f"What you remember about the user:\n{mem_context}"
            ),
        },
        *CHAT_HISTORY[-6:],
        {"role": "user", "content": user_text},
    ]

    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=512,
        )
        msg = resp.choices[0].message

        if msg.tool_calls:
            messages.append(msg)
            for tc in msg.tool_calls:
                fn = TOOL_MAP.get(tc.function.name)
                args = json.loads(tc.function.arguments or "{}")
                result = fn(**args) if fn else f"Unknown tool: {tc.function.name}"
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": str(result),
                    }
                )
            follow = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                max_tokens=300,
            )
            reply = follow.choices[0].message.content or "Done!"
            CHAT_HISTORY.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": reply}])
            del CHAT_HISTORY[:-10]
            threading.Thread(target=_analyze_and_save_memory, args=(user_text, reply), daemon=True).start()
            return reply
        reply = msg.content or "Done!"
        CHAT_HISTORY.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": reply}])
        del CHAT_HISTORY[:-10]
        threading.Thread(target=_analyze_and_save_memory, args=(user_text, reply), daemon=True).start()
        return reply
    except Exception as e:
        return f"Groq API error: {e}"
