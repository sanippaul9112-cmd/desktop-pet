import asyncio
import json
import os
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
import edge_tts

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILES_FILE = os.path.join(BASE_DIR, "voice_profiles.json")
UPLOADS_DIR = os.path.join(BASE_DIR, "assets", "custom_voices")
PREVIEW_FILE = os.path.join(BASE_DIR, "assets", "preview.mp3")
os.makedirs(UPLOADS_DIR, exist_ok=True)

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Vyre Voice Studio</title>
<style>
  body { font-family: 'Segoe UI', sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 30px; }
  .card { max-width: 680px; margin: auto; background: #1e293b; border-radius: 16px; padding: 28px; box-shadow: 0 10px 30px rgba(0,0,0,0.4); }
  h1 { margin-top: 0; color: #38bdf8; font-size: 24px; }
  label { display: block; margin-top: 16px; font-weight: 600; color: #cbd5e1; }
  select, input[type="text"], input[type="file"], textarea {
    width: 100%; padding: 10px; margin-top: 6px; border-radius: 8px; border: 1px solid #334155;
    background: #0f172a; color: #f8fafc; box-sizing: border-box;
  }
  input[type="range"] { width: 100%; margin-top: 8px; accent-color: #38bdf8; }
  .row { display: flex; gap: 12px; margin-top: 20px; }
  button {
    flex: 1; padding: 12px; border: none; border-radius: 8px; font-weight: 600; cursor: pointer;
    background: #38bdf8; color: #0f172a; font-size: 15px;
  }
  button.secondary { background: #10b981; color: #0f172a; }
  button:hover { opacity: 0.9; }
  .val { color: #38bdf8; font-weight: bold; }
  .box { margin-top: 20px; padding: 14px; background: #0f172a; border-radius: 8px; border: 1px solid #334155; }
  audio { width: 100%; margin-top: 14px; }
</style>
</head>
<body>
<div class="card">
  <h1>🎙️ Vyre Voice Studio</h1>
  <p style="color:#94a3b8;">Design, edit, or upload a voice and generate a Voice ID to use in Vyre Desktop Pet.</p>

  <label>1. Choose Base Voice</label>
  <select id="voice">
    <option value="OFF">-- Off (Use Uploaded Voice) --</option>
    <option value="en-US-AvaMultilingualNeural" selected>Ava Multilingual (Female - Soft, BN/HI/EN)</option>
    <option value="en-US-EmmaMultilingualNeural">Emma Multilingual (Female - Warm, BN/HI/EN)</option>
    <option value="en-US-AndrewMultilingualNeural">Andrew Multilingual (Male - Deep, BN/HI/EN)</option>
    <option value="en-US-BrianMultilingualNeural">Brian Multilingual (Male - Bold, BN/HI/EN)</option>
    <option value="fr-FR-VivienneMultilingualNeural">Vivienne Multilingual (Female - Sweet, BN/HI/EN)</option>
    <option value="fr-FR-RemyMultilingualNeural">Remy Multilingual (Male - Smooth, BN/HI/EN)</option>
    <option value="de-DE-SeraphinaMultilingualNeural">Seraphina Multilingual (Female - Bright, BN/HI/EN)</option>
    <option value="de-DE-FlorianMultilingualNeural">Florian Multilingual (Male - Calm, BN/HI/EN)</option>
    <option value="bn-BD-NabanitaNeural">Nabanita (Bengali Female - Soft)</option>
    <option value="bn-BD-PradeepNeural">Pradeep (Bengali Male - Bold)</option>
    <option value="bn-IN-TanishaaNeural">Tanishaa (Bengali IN Female - Sweet)</option>
    <option value="bn-IN-BashkarNeural">Bashkar (Bengali IN Male - Deep)</option>
    <option value="hi-IN-SwaraNeural">Swara (Hindi Female - Hindi/EN)</option>
    <option value="hi-IN-MadhurNeural">Madhur (Hindi Male - Hindi/EN)</option>
    <option value="en-US-JennyNeural">Jenny (English Female - Friendly)</option>
    <option value="en-US-AriaNeural">Aria (English Female - Expressive)</option>
    <option value="en-US-GuyNeural">Guy (English Male - Deep)</option>
    <option value="en-US-ChristopherNeural">Christopher (English Male - Reliable)</option>
    <option value="en-US-AnaNeural">Ana (English Child/Cartoon - Cute)</option>
    <option value="en-GB-SoniaNeural">Sonia (British Female - Elegant)</option>
    <option value="en-GB-RyanNeural">Ryan (British Male - Crisp)</option>
  </select>

  <label>2. Or Upload Reference Voice (.wav / .mp3) (Optional)</label>
  <input type="file" id="uploadFile" accept=".wav,.mp3" onchange="document.getElementById('voice').disabled = this.files.length > 0">

  <label>3. Pitch (মোটা / চিকন): <span id="pitchVal" class="val">0Hz</span></label>
  <input type="range" id="pitch" min="-50" max="50" value="0" oninput="document.getElementById('pitchVal').innerText=this.value+'Hz'">

  <label>4. Speed / Rate (গতি): <span id="rateVal" class="val">0%</span></label>
  <input type="range" id="rate" min="-40" max="40" value="0" oninput="document.getElementById('rateVal').innerText=(this.value>=0?'+':'')+this.value+'%'">

  <label>5. Test Text</label>
  <textarea id="text" rows="2">হ্যালো! আমি ভাইয়ার, তোমার ডেস্কটপ পেট। কেমন আছো?</textarea>

  <div class="row">
    <button id="previewBtn" onclick="previewVoice()">▶ Preview Voice</button>
    <button class="secondary" onclick="saveProfile()">💾 Generate Voice ID</button>
  </div>

  <div id="loadingBox" style="display:none; margin-top:14px; color:#38bdf8; font-weight:600;">
    ⏳ Generating voice, please wait...
  </div>

  <audio id="player" controls style="display:none;"></audio>

  <div class="box" id="resultBox" style="display:none;">
    <div><strong>Your Voice ID:</strong> <span id="voiceId" class="val" style="font-size:18px;"></span></div>
    <div style="color:#94a3b8; font-size:13px; margin-top:6px;">Copy this Voice ID and share it with me to apply it permanently to Vyre!</div>
  </div>
</div>

<script>
async function previewVoice() {
  const btn = document.getElementById('previewBtn');
  const loading = document.getElementById('loadingBox');
  btn.disabled = true;
  loading.style.display = 'block';
  try {
    const payload = {
      voice: document.getElementById('voice').value,
      pitch: parseInt(document.getElementById('pitch').value),
      rate: parseInt(document.getElementById('rate').value),
      text: document.getElementById('text').value
    };
    const res = await fetch('/api/preview', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      const player = document.getElementById('player');
      player.src = '/preview.mp3?t=' + Date.now();
      player.style.display = 'block';
      player.play();
    }
  } finally {
    loading.style.display = 'none';
    btn.disabled = false;
  }
}

async function saveProfile() {
  const fileInput = document.getElementById('uploadFile');
  let uploadedName = "";
  if (fileInput.files.length > 0) {
    uploadedName = fileInput.files[0].name;
  }
  const payload = {
    voice: document.getElementById('voice').value,
    pitch: parseInt(document.getElementById('pitch').value),
    rate: parseInt(document.getElementById('rate').value),
    uploaded_ref: uploadedName
  };
  const res = await fetch('/api/save', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  document.getElementById('voiceId').innerText = data.voice_id;
  document.getElementById('resultBox').style.display = 'block';
}
</script>
</body>
</html>
"""


def _load_profiles() -> dict:
    if os.path.exists(PROFILES_FILE):
        with open(PROFILES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_profiles(data: dict):
    with open(PROFILES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class VoiceStudioHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path.startswith("/?"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
        elif self.path.startswith("/preview.mp3"):
            if os.path.exists(PREVIEW_FILE):
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.end_headers()
                with open(PREVIEW_FILE, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))

        if self.path == "/api/preview":
            voice = body.get("voice", "en-US-AvaMultilingualNeural")
            pitch = int(body.get("pitch", 0))
            rate = int(body.get("rate", 0))
            text = body.get("text", "Hello!")
            pitch_str = f"{pitch:+d}Hz"
            rate_str = f"{rate:+d}%"

            async def _gen():
                comm = edge_tts.Communicate(text, voice, rate=rate_str, pitch=pitch_str)
                await comm.save(PREVIEW_FILE)

            asyncio.run(_gen())
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

        elif self.path == "/api/save":
            vid = f"VYRE-VOICE-{uuid.uuid4().hex[:6].upper()}"
            profiles = _load_profiles()
            profiles[vid] = body
            _save_profiles(profiles)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"voice_id": vid}).encode("utf-8"))


if __name__ == "__main__":
    host, port = "127.0.0.1", 5055
    url = f"http://{host}:{port}"
    print(f"Vyre Voice Studio running at {url}")
    webbrowser.open(url)
    HTTPServer((host, port), VoiceStudioHandler).serve_forever()
