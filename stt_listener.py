import threading
import numpy as np
import sounddevice as sd
import speech_recognition as sr
from PyQt5.QtCore import QObject, pyqtSignal
from config import WAKE_WORDS


class VoiceListener(QObject):
    """Background STT listener using Python SpeechRecognition (English, Bengali, Hindi)."""

    wake_detected = pyqtSignal()
    command_received = pyqtSignal(str)
    status_message = pyqtSignal(str)

    def __init__(self, sample_rate: int = 16000):
        super().__init__()
        self.running = False
        self.paused = False
        self.sample_rate = sample_rate
        self.recognizer = sr.Recognizer()

    def start(self):
        if self.running:
            return
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self.running = False

    def _record_audio_data(self, seconds: float) -> tuple[sr.AudioData, float]:
        frames = int(seconds * self.sample_rate)
        audio_np = sd.rec(
            frames,
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
        )
        sd.wait()
        rms = float(np.sqrt(np.mean(audio_np.astype(np.float32) ** 2)))
        return sr.AudioData(audio_np.tobytes(), self.sample_rate, 2), rms

    def _recognize_multilang(self, audio: sr.AudioData) -> str:
        """Try English, Bengali, and Hindi using SpeechRecognition."""
        for lang in ("bn-BD", "en-US", "hi-IN"):
            try:
                text = self.recognizer.recognize_google(audio, language=lang)
                if text and text.strip():
                    return text.strip()
            except sr.UnknownValueError:
                continue
            except Exception:
                continue
        return ""

    def _loop(self):
        try:
            sd.query_devices(kind="input")
        except Exception as e:
            self.status_message.emit(f"Mic unavailable ({e}). Use right-click menu.")
            return

        while self.running:
            if self.paused:
                sd.sleep(150)
                continue
            try:
                self.wake_detected.emit()
                audio, rms = self._record_audio_data(5.0)
                if self.paused or rms < 150:
                    continue
                cmd_text = self._recognize_multilang(audio)
                if cmd_text:
                    self.status_message.emit(f"You: {cmd_text}")
                    self.command_received.emit(cmd_text)
            except Exception:
                continue
