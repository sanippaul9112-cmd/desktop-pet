import os

GROQ_API_KEY = os.environ.get(
    "GROQ_API_KEY",
    "api key pls pate only on here",
)
GROQ_MODEL = "openai/gpt-oss-120b"

WAKE_WORDS = ["hey v", "hey vyre", "hey we", "হে ভি", "হেই ভি"]

# Edge-TTS natural language voice (multilingual supports English & Bengali)
EDGE_TTS_VOICE = "en-US-AndrewMultilingualNeural"
EDGE_TTS_PITCH = "+24Hz"
EDGE_TTS_RATE = "+0%"
