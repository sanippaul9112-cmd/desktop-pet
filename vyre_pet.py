import os
import sys
import random
import time
import threading
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect, pyqtSignal
from PyQt5.QtGui import QPixmap, QTransform, QIcon, QFont, QColor, QPainter, QPainterPath
from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QMenu,
    QAction,
    QSystemTrayIcon,
    QInputDialog,
    QVBoxLayout,
)

from tts_engine import EdgeTTSEngine
from stt_listener import VoiceListener
import ai_brain

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SPRITES_DIR = os.path.join(BASE_DIR, "assets", "sprites")

ANIM_STATES = [
    "01_walking",
    "03_talking",
    "04_listening",
    "05_sitting_taskbar",
    "06_standing_up",
    "07_working_display",
    "08_closing_display",
    "09_sleeping",
    "10_celebrating",
    "11_picked_up",
    "12_thinking",
    "13_waving",
    "14_drinking",
    "15_dancing",
    "16_gaming",
    "17_shy_blushing",
    "18_reading",
    "19_magic_spell",
    "20_sad",
]


class SpeechBubble(QWidget):
    """Floating speech/status bubble displayed above the desktop pet."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.label = QLabel(self)
        self.label.setWordWrap(True)
        self.label.setFont(QFont("Segoe UI", 9, QFont.Medium))
        self.label.setStyleSheet("color: #1e293b; padding: 8px 12px;")
        self.label.setMaximumWidth(240)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 12)
        layout.addWidget(self.label)
        self.hide()

    def show_message(self, text: str, anchor_rect: QRect, duration_ms: int = 4500):
        self.label.setText(text)
        self.adjustSize()
        x = anchor_rect.center().x() - self.width() // 2
        y = anchor_rect.top() - self.height() + 6
        screen = QApplication.primaryScreen().availableGeometry()
        x = max(screen.left() + 8, min(x, screen.right() - self.width() - 8))
        y = max(screen.top() + 8, y)
        self.move(x, y)
        self.show()
        self.raise_()
        if duration_ms > 0:
            QTimer.singleShot(duration_ms, self.hide)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(2, 2, -2, -10)
        path = QPainterPath()
        path.addRoundedRect(rect.x(), rect.y(), rect.width(), rect.height(), 12, 12)
        painter.setBrush(QColor(255, 255, 255, 240))
        painter.setPen(QColor(148, 163, 184, 180))
        painter.drawPath(path)


class TimerOverlay(QWidget):
    """Wide pill-shaped countdown timer displayed right below the laptop webcam."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(260, 40)
        self.remaining = 0
        self.label_text = "Timer"
        self.on_finish = None

        self.text_label = QLabel(self)
        self.text_label.setAlignment(Qt.AlignCenter)
        self.text_label.setGeometry(0, 0, 260, 40)
        self.text_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.text_label.setStyleSheet("color: #38bdf8;")

        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self._tick)
        self.hide()

    def start_timer(self, seconds: int, label: str = "Timer", on_finish=None):
        self.remaining = max(1, int(seconds))
        self.label_text = label
        self.on_finish = on_finish
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.center().x() - self.width() // 2, screen.top() + 8)
        self._update_text()
        self.show()
        self.raise_()
        self.tick_timer.start(1000)

    def _update_text(self):
        mins, secs = divmod(self.remaining, 60)
        hrs, mins = divmod(mins, 60)
        t_str = f"{hrs:02d}:{mins:02d}:{secs:02d}" if hrs else f"{mins:02d}:{secs:02d}"
        self.text_label.setText(f"{t_str}  •  {self.label_text}")

    def _tick(self):
        self.remaining -= 1
        if self.remaining <= 0:
            self.tick_timer.stop()
            self.hide()
            if self.on_finish:
                self.on_finish(self.label_text)
        else:
            self._update_text()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(1, 1, self.width() - 2, self.height() - 2, 19, 19)
        painter.setBrush(QColor(15, 23, 42, 230))
        painter.setPen(QColor(56, 189, 248, 180))
        painter.drawPath(path)


class VyreDesktopPet(QWidget):
    """Interactive AI Desktop Pet with Groq, Edge-TTS, STT ('Hey V'), and Laptop Control."""

    ai_reply_ready = pyqtSignal(str)
    tts_started = pyqtSignal(str)
    tts_finished = pyqtSignal()
    timer_requested = pyqtSignal(int, str)

    def __init__(self):
        super().__init__()
        self.pet_size = 180
        self.facing_right = True
        self.state = "05_sitting_taskbar"
        self.frame_idx = 0
        self.auto_roam = True
        self.is_dragging = False
        self.drag_offset = QPoint()
        self.current_task = None
        self.used_working_display = False
        self.pending_action = None
        self.last_interaction = time.time()
        self.vy = 0.0
        self.gravity = 1.2

        self.tts = EdgeTTSEngine()
        self.frames = {}
        self.load_all_sprites()

        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(self.pet_size, self.pet_size)

        self.sprite_label = QLabel(self)
        self.sprite_label.setAlignment(Qt.AlignCenter)
        self.sprite_label.setGeometry(0, 0, self.pet_size, self.pet_size)

        self.bubble = SpeechBubble()
        self.timer_overlay = TimerOverlay()
        self.timer_requested.connect(
            lambda secs, lbl: self.timer_overlay.start_timer(
                secs, lbl, on_finish=lambda l: self._handle_ai_reply(f"Time's up! Your timer for {l} is finished.")
            )
        )
        ai_brain.TIMER_CALLBACK = lambda secs, lbl: self.timer_requested.emit(secs, lbl)
        self.place_on_taskbar()

        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.next_frame)
        self.anim_timer.start(120)

        self.move_timer = QTimer(self)
        self.move_timer.timeout.connect(self.update_movement)
        self.move_timer.start(30)

        self.ai_timer = QTimer(self)
        self.ai_timer.timeout.connect(self.autonomous_step)
        self.ai_timer.start(7000)

        # Daily routine & battery reminder timer (every 30 minutes)
        self.routine_timer = QTimer(self)
        self.routine_timer.timeout.connect(self.check_routine_and_battery)
        self.routine_timer.start(1800000)

        self.ai_reply_ready.connect(self._handle_ai_reply)
        self.tts_started.connect(self._on_tts_start_ui)
        self.tts_finished.connect(self._on_tts_done_ui)

        self.voice = VoiceListener()
        self.voice.wake_detected.connect(self._on_wake_word)
        self.voice.command_received.connect(self._on_voice_command)
        self.voice.status_message.connect(lambda m: self.say(m, 3500))
        self.voice.start()

        self.setup_tray()
        self.set_state("13_waving")
        self.say("Hi! I'm Vyre. Say anything!", 4000)

    def load_all_sprites(self):
        for anim in ANIM_STATES:
            anim_dir = os.path.join(SPRITES_DIR, anim)
            pixmaps = []
            if os.path.isdir(anim_dir):
                for fname in sorted(os.listdir(anim_dir)):
                    if fname.endswith(".png"):
                        pixmaps.append(QPixmap(os.path.join(anim_dir, fname)))
            self.frames[anim] = pixmaps

    def place_on_taskbar(self):
        """Align bottom of character flush with the Windows taskbar line."""
        screen = QApplication.primaryScreen().availableGeometry()
        x = max(screen.left(), min(self.x(), screen.right() - self.pet_size))
        if self.x() == 0 and self.y() == 0:
            x = screen.center().x() - self.pet_size // 2
        y = screen.bottom() - self.pet_size + 1
        self.move(x, y)

    def setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        if self.frames.get("05_sitting_taskbar"):
            self.tray.setIcon(QIcon(self.frames["05_sitting_taskbar"][0]))
        self.tray.setToolTip("Vyre AI Desktop Pet")
        self.tray.setContextMenu(self.build_menu())
        self.tray.show()

    def say(self, text: str, duration_ms: int = 4500):
        self.bubble.show_message(text, self.geometry(), duration_ms)

    def set_state(self, new_state: str, pending_action: str = None):
        if new_state not in self.frames or not self.frames[new_state]:
            return
        self.state = new_state
        self.frame_idx = 0
        self.pending_action = pending_action
        self.update_sprite()
        self.show()
        self.raise_()

    def stand_and_then(self, next_state: str):
        if self.state == "05_sitting_taskbar":
            self.set_state("06_standing_up", pending_action=next_state)
        else:
            self.set_state(next_state)

    def next_frame(self):
        pixmaps = self.frames.get(self.state, [])
        if not pixmaps:
            return
        self.frame_idx += 1
        if self.frame_idx >= len(pixmaps):
            self.frame_idx = 0
            if self.state == "06_standing_up":
                nxt = self.pending_action or "01_walking"
                self.pending_action = None
                self.set_state(nxt)
                return
            elif self.state == "08_closing_display":
                self.set_state("10_celebrating")
                return
            elif self.state == "10_celebrating":
                self.set_state("04_listening")
                return
        self.update_sprite()

    def update_sprite(self):
        pixmaps = self.frames.get(self.state, [])
        if not pixmaps:
            return
        pm = pixmaps[self.frame_idx % len(pixmaps)]
        if not self.facing_right:
            pm = pm.transformed(QTransform().scale(-1, 1))
        scaled = pm.scaled(
            self.pet_size,
            self.pet_size,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.sprite_label.setPixmap(scaled)

    def update_movement(self):
        if self.is_dragging:
            return

        screen = QApplication.primaryScreen().availableGeometry()
        ground_y = screen.bottom() - self.pet_size + 1
        new_x = self.x()
        new_y = self.y()

        # Apply gravity if above the taskbar line
        if new_y < ground_y:
            self.vy += self.gravity
            new_y = min(ground_y, int(new_y + self.vy))
            if new_y >= ground_y:
                self.vy = 0.0
        else:
            self.vy = 0.0
            new_y = ground_y

        if self.state == "01_walking":
            speed = 2
            dx = speed if self.facing_right else -speed
            new_x += dx
            if new_x <= screen.left():
                new_x = screen.left()
                self.facing_right = True
            elif new_x + self.pet_size >= screen.right():
                new_x = screen.right() - self.pet_size
                self.facing_right = False

        if new_x != self.x() or new_y != self.y():
            self.move(new_x, new_y)
            if self.bubble.isVisible():
                self.bubble.move(
                    self.geometry().center().x() - self.bubble.width() // 2,
                    self.geometry().top() - self.bubble.height() + 6,
                )

    def check_routine_and_battery(self):
        """Remind user to drink water/take a break and warn if battery < 20%."""
        try:
            import psutil
            bat = psutil.sensors_battery()
            if bat and not bat.power_plugged and bat.percent <= 20:
                self._handle_ai_reply(f"Battery is low at {bat.percent} percent. Please plug in your charger!")
                return
        except Exception:
            pass
        msg = random.choice([
            "Hey, don't forget to drink some water!",
            "You've been working hard. Take a short 2-minute break!",
        ])
        self.set_state("14_drinking")
        self._handle_ai_reply(msg)

    def autonomous_step(self):
        if not self.auto_roam or self.is_dragging or self.current_task:
            return
        if self.state in (
            "03_talking",
            "06_standing_up",
            "08_closing_display",
            "07_working_display",
        ):
            return
        # Stay standing & listening for 2 minutes (120s) after last interaction
        if time.time() - self.last_interaction < 120:
            return
        if time.time() - self.last_interaction >= 180:
            self.place_on_taskbar()
            self.set_state("09_sleeping")
            return
        choice = random.choice(["walk", "sit", "sleep", "dance", "game", "read", "keep"])
        if choice == "walk":
            self.facing_right = random.choice([True, False])
            self.stand_and_then("01_walking")
        elif choice == "sit":
            self.place_on_taskbar()
            self.set_state("05_sitting_taskbar")
        elif choice == "sleep":
            self.place_on_taskbar()
            self.set_state("09_sleeping")
        elif choice == "dance":
            self.set_state("15_dancing")
        elif choice == "game":
            self.set_state("16_gaming")
        elif choice == "read":
            self.set_state("18_reading")

    def _on_wake_word(self):
        self.last_interaction = time.time()
        self.set_state("04_listening")
        self.say("Listening...", 0)

    def _on_voice_command(self, cmd: str):
        self.last_interaction = time.time()
        self.run_ai_command(cmd)

    def run_ai_command(self, cmd: str):
        self.last_interaction = time.time()
        self.current_task = cmd
        # Show working display for PC control, web search, and deep research commands
        action_keywords = (
            "open", "search", "research", "deep research", "find", "google", "wiki",
            "wikipedia", "who is", "what is", "how to", "tell me about", "latest",
            "news", "weather", "play", "volume", "brightness", "screenshot", "lock",
            "shutdown", "restart", "run", "close", "type", "press", "battery",
            "cpu", "ram", "খোল", "ওপেন", "সার্চ", "রিসার্চ", "খুঁজ", "জানাও", "কী", "কে",
        )
        if any(k in cmd.lower() for k in action_keywords):
            self.used_working_display = True
            self.set_state("07_working_display")
        else:
            self.used_working_display = False
            self.set_state("12_thinking")
        self.say(f"Thinking: {cmd}", 0)

        def _worker():
            reply = ai_brain.ask_vyre(cmd)
            self.ai_reply_ready.emit(reply)

        threading.Thread(target=_worker, daemon=True).start()

    def _handle_ai_reply(self, reply: str):
        self.current_task = None
        self.tts.speak(
            reply,
            on_start=lambda: self.tts_started.emit(reply),
            on_done=lambda: self.tts_finished.emit(),
        )

    def _on_tts_start_ui(self, reply: str):
        self.voice.paused = True
        self.set_state("03_talking")
        self.say(reply, 0)

    def _on_tts_done_ui(self):
        self.bubble.hide()
        self.last_interaction = time.time()
        QTimer.singleShot(400, lambda: setattr(self.voice, "paused", False))
        if self.used_working_display:
            self.used_working_display = False
            self.set_state("08_closing_display")
        else:
            self.set_state("04_listening")

    def prompt_command(self):
        self.set_state("04_listening")
        text, ok = QInputDialog.getText(
            self, "Command Vyre", "Ask anything or give a laptop command:"
        )
        if ok and text.strip():
            self.run_ai_command(text.strip())
        else:
            self.set_state("05_sitting_taskbar")

    def stop_task(self):
        self.current_task = None
        self.set_state("08_closing_display")
        self.say("Task stopped.", 3000)

    def set_pet_size(self, size: int):
        self.pet_size = size
        self.setFixedSize(size, size)
        self.sprite_label.setGeometry(0, 0, size, size)
        self.place_on_taskbar()
        self.update_sprite()

    def build_menu(self) -> QMenu:
        menu = QMenu(self)

        act_cmd = QAction("Give Command / Talk to V...", self)
        act_cmd.triggered.connect(self.prompt_command)
        menu.addAction(act_cmd)

        if self.current_task:
            act_stop = QAction("Stop Current Task", self)
            act_stop.triggered.connect(self.stop_task)
            menu.addAction(act_stop)

        menu.addSeparator()

        act_sit = QAction("Sit on Taskbar", self)
        act_sit.triggered.connect(
            lambda: (self.place_on_taskbar(), self.set_state("05_sitting_taskbar"))
        )
        menu.addAction(act_sit)

        act_walk = QAction("Walk Around", self)
        act_walk.triggered.connect(lambda: self.stand_and_then("01_walking"))
        menu.addAction(act_walk)

        act_listen = QAction("Listen", self)
        act_listen.triggered.connect(lambda: self.set_state("04_listening"))
        menu.addAction(act_listen)

        menu.addSeparator()

        act_roam = QAction("Auto-Roam", self, checkable=True)
        act_roam.setChecked(self.auto_roam)
        act_roam.triggered.connect(lambda checked: setattr(self, "auto_roam", checked))
        menu.addAction(act_roam)

        size_menu = menu.addMenu("Size")
        for label, sz in [("Small (140px)", 140), ("Medium (180px)", 180), ("Large (240px)", 240)]:
            a = QAction(label, self)
            a.triggered.connect(lambda _, s=sz: self.set_pet_size(s))
            size_menu.addAction(a)

        menu.addSeparator()
        act_quit = QAction("Quit Vyre", self)
        act_quit.triggered.connect(QApplication.instance().quit)
        menu.addAction(act_quit)

        return menu

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.last_interaction = time.time()
            self.is_dragging = True
            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            self.set_state("11_picked_up")
            event.accept()
        elif event.button() == Qt.RightButton:
            self.build_menu().exec_(event.globalPos())

    def mouseMoveEvent(self, event):
        if self.is_dragging and event.buttons() & Qt.LeftButton:
            self.move(event.globalPos() - self.drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.is_dragging:
            self.is_dragging = False
            self.vy = 0.0
            self.set_state("04_listening")
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.prompt_command()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pet = VyreDesktopPet()
    pet.show()
    sys.exit(app.exec_())
