import asyncio
import ctypes
import os
import tempfile
import threading
import time
import edge_tts
from config import EDGE_TTS_VOICE, EDGE_TTS_PITCH, EDGE_TTS_RATE


class TTSEngine:
    """Base interface for TTS so Edge-TTS can be swapped with any other TTS later."""

    def speak(self, text: str, on_start=None, on_done=None):
        raise NotImplementedError


def _play_mp3_winmm(path: str):
    """Play an MP3 file synchronously using Windows MCI (winmm.dll) and wait until finished."""
    winmm = ctypes.windll.winmm
    alias = f"vyre_tts_{int(time.time() * 1000)}"
    winmm.mciSendStringW(f'open "{path}" type mpegvideo alias {alias}', None, 0, None)
    winmm.mciSendStringW(f"play {alias}", None, 0, None)
    buf = ctypes.create_unicode_buffer(64)
    while True:
        time.sleep(0.15)
        winmm.mciSendStringW(f"status {alias} mode", buf, 64, None)
        if buf.value.lower() != "playing":
            break
    winmm.mciSendStringW(f"close {alias}", None, 0, None)


class EdgeTTSEngine(TTSEngine):
    """Microsoft Edge Natural Language TTS engine."""

    def __init__(self, voice: str = EDGE_TTS_VOICE, pitch: str = EDGE_TTS_PITCH, rate: str = EDGE_TTS_RATE):
        self.voice = voice
        self.pitch = pitch
        self.rate = rate
        self._lock = threading.Lock()

    async def _synthesize(self, text: str, out_path: str):
        communicate = edge_tts.Communicate(text, self.voice, rate=self.rate, pitch=self.pitch)
        await communicate.save(out_path)

    def speak(self, text: str, on_start=None, on_done=None):
        if not text or not text.strip():
            return

        def _worker():
            with self._lock:
                tmp_path = os.path.join(
                    tempfile.gettempdir(), f"vyre_tts_{int(time.time() * 1000)}.mp3"
                )
                try:
                    asyncio.run(self._synthesize(text, tmp_path))
                    if on_start:
                        on_start()
                    _play_mp3_winmm(tmp_path)
                except Exception as e:
                    print(f"[EdgeTTS Error] {e}")
                finally:
                    if os.path.exists(tmp_path):
                        try:
                            os.remove(tmp_path)
                        except OSError:
                            pass
                    if on_done:
                        on_done()

        threading.Thread(target=_worker, daemon=True).start()
