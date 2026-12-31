import re
import edge_tts
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, Response

app = FastAPI()

# नाम: (voice, pitch) -- pitch बदलकर अलग किरदार
VOICES = {
    "पुरुष (मधुर)": ("hi-IN-MadhurNeural", "+0Hz"),
    "महिला (स्वरा)": ("hi-IN-SwaraNeural", "+0Hz"),
    "भारी आवाज़ (डरावनी)": ("hi-IN-MadhurNeural", "-18Hz"),
    "बच्चा": ("hi-IN-SwaraNeural", "+25Hz"),
    "आदमी 2 (एंड्रयू)": ("en-US-AndrewMultilingualNeural", "+0Hz"),
    "आदमी 3 (ब्रायन)": ("en-US-BrianMultilingualNeural", "+0Hz"),
    "औरत 2 (एवा)": ("en-US-AvaMultilingualNeural", "+0Hz"),
    "औरत 3 (एम्मा)": ("en-US-EmmaMultilingualNeural", "+0Hz"),
}

PAGE = """<!doctype html><html lang="hi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>मेरा वॉइस ओवर</title>
<style>:root{color-scheme:light dark}body{font:18px system-ui;max-width:600px;margin:auto;padding:16px}
textarea,select,button,input,audio{width:100%;box-sizing:border-box;font:inherit;margin:6px 0;padding:10px}
textarea{height:220px}button{background:#b0124f;color:#fff;border:0;border-radius:8px}</style>
<h2>मेरा वॉइस ओवर</h2>
<form id="f">
<textarea name="script" required placeholder="स्क्रिप्ट पेस्ट करें। किरदार के लिए लाइन ऐसे लिखें:
महिला: कौन है वहाँ?"></textarea>
<label>बाकी लाइनों की आवाज़<select name="voice">OPTIONS</select></label>
<label>गति %<input name="speed" type="number" value="0" min="-50" max="50"></label>
<button>आवाज़ बनाओ</button></form>
<p id="m"></p><audio id="a" controls></audio><a id="d" download="voiceover.mp3" hidden>⬇ डाउनलोड MP3</a>
<script>
f.onsubmit=async e=>{e.preventDefault();m.textContent='बन रहा है…';d.hidden=true;
try{const r=await fetch('/tts',{method:'POST',body:new FormData(f)});
if(!r.ok)throw 0;const u=URL.createObjectURL(await r.blob());a.src=d.href=u;d.hidden=false;m.textContent='तैयार है।'}
catch(x){m.textContent='नहीं बना। इंटरनेट जाँचें और दोबारा कोशिश करें।'}};
</script></html>"""

SHORT = {"पुरुष": "पुरुष (मधुर)", "महिला": "महिला (स्वरा)",
         "भूत": "भारी आवाज़ (डरावनी)", "बच्चा": "बच्चा",
         "आदमी 2": "आदमी 2 (एंड्रयू)", "आदमी 3": "आदमी 3 (ब्रायन)", "औरत 2": "औरत 2 (एवा)", "औरत 3": "औरत 3 (एम्मा)"}

@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE.replace("OPTIONS", "".join(f"<option>{n}</option>" for n in VOICES))

@app.post("/tts")
async def tts(script: str = Form(...), voice: str = Form(...), speed: int = Form(0)):
    audio = bytearray()
    for line in filter(None, map(str.strip, script.splitlines())):
        name = voice
        m = re.match(rf"^({'|'.join(SHORT)})\s*[:：]\s*(.+)$", line)
        if m:
            name, line = SHORT[m[1]], m[2]
        v, pitch = VOICES.get(name, VOICES["पुरुष (मधुर)"])
        speak = edge_tts.Communicate(line, v, rate=f"{speed:+d}%", pitch=pitch)
        async for chunk in speak.stream():
            if chunk["type"] == "audio":
                audio.extend(chunk["data"])
    return Response(bytes(audio), media_type="audio/mpeg")
