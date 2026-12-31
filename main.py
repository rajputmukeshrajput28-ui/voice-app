My Render deploy failed. Read its logs, find the cause, and help me fix it.

Workspace ID: tea-dcr1fc6gekts738gfp40
Service ID: srv-dcr1jgu8bjmc73ajr8rg
Failed deploy ID: dep-dcr6dvv40ujc73eelm8g

Use the Render MCP server. If you don't have it, read render.com/agents.md and set it up first.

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
    # ===== अपडेट: इसके ऊपर का कोड वैसा ही रहने दें =====
import edge_tts
from fastapi import Body
from fastapi.responses import HTMLResponse, Response

app.router.routes = [r for r in app.router.routes if getattr(r, "path", "") not in ("/", "/tts")]
M, F = "hi-IN-MadhurNeural", "hi-IN-SwaraNeural"
# किरदार: (आवाज़, सुर, गति)
CAST = {"आदमी": (M, 0, 0), "भारी आदमी": (M, -18, -5),
        "कथावाचक": ("en-US-BrianMultilingualNeural", -4, -5), "बच्चा": (F, 25, 5),
        "लड़की 22 साल": (F, 6, 3), "औरत": (F, 0, 0),
        "औरत 50 साल": (F, -8, -10), "भारी औरत": (F, -15, -5)}
# इफ़ेक्ट: (सुर, गति, आवाज़ का ज़ोर, हकलाना)
FX = {"सामान्य": (0, 0, 0, False), "ठंड से काँपते हुए": (6, -18, -10, True),
      "डरा हुआ": (10, 8, -10, True), "फुसफुसाहट": (-4, -12, -45, False),
      "गुस्सा": (8, 12, 30, False), "दुखी": (-8, -18, -15, False)}

PAGE2 = """<!doctype html><html lang="hi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>मेरा वॉइस ओवर</title>
<style>:root{color-scheme:light dark}body{font:18px system-ui;max-width:600px;margin:auto;padding:16px}
textarea,select,button,audio{width:100%;box-sizing:border-box;font:inherit;margin:4px 0;padding:10px}
textarea{height:90px}.b{border:1px solid #888;border-radius:10px;padding:8px;margin:10px 0}
button{background:#b0124f;color:#fff;border:0;border-radius:8px}</style>
<h2>मेरा वॉइस ओवर</h2>
<div id="list"></div>
<button id="add">+ लाइन जोड़ें</button>
<button id="go">पूरी आवाज़ बनाओ</button>
<p id="m"></p><audio id="a" controls></audio><a id="d" download="voiceover.mp3" hidden>⬇ डाउनलोड MP3</a>
<script>
const data=DATA;
const rows=()=>[...list.children].map(b=>({who:b.querySelector('.w').value,fx:b.querySelector('.f').value,text:b.querySelector('textarea').value}));
const save=()=>{try{localStorage.setItem('rows2',JSON.stringify(rows()))}catch(e){}};
function row(r={}){
const b=document.createElement('div');b.className='b';
b.innerHTML='<select class="w"></select><select class="f"></select><textarea placeholder="डायलॉग"></textarea><button>हटाओ</button>';
const w=b.querySelector('.w'),f=b.querySelector('.f');
data.who.forEach(n=>w.add(new Option(n)));data.fx.forEach(n=>f.add(new Option(n)));
w.value=r.who||data.who[0];f.value=r.fx||data.fx[0];b.querySelector('textarea').value=r.text||'';
b.querySelector('button').onclick=()=>{b.remove();save()};
b.oninput=save;b.onchange=save;list.append(b)}
let old=[];try{old=JSON.parse(localStorage.getItem('rows2'))||[]}catch(e){}
old.length?old.forEach(row):row();
add.onclick=()=>{row();save()};
go.onclick=async()=>{m.textContent='बन रहा है…';d.hidden=true;go.disabled=true;
try{const r=await fetch('/tts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({rows:rows()})});
if(!r.ok)throw 0;const u=URL.createObjectURL(await r.blob());a.src=d.href=u;d.hidden=false;m.textContent='तैयार है।'}
catch(x){m.textContent='नहीं बना। डायलॉग और इंटरनेट जाँचें।'}
go.disabled=false};
</script></html>"""

@app.get("/", response_class=HTMLResponse)
def home2():
    return PAGE2.replace("DATA", str({"who": list(CAST), "fx": list(FX)}))

@app.post("/tts")
async def tts2(rows: list[dict] = Body(..., embed=True)):
    audio = bytearray()
    for row in rows:
        text = row.get("text", "").strip()
        if not text:
            continue
        voice, pitch, rate = CAST.get(row.get("who"), CAST["आदमी"])
        p, r, vol, shiver = FX.get(row.get("fx"), FX["सामान्य"])
        if shiver:  # हर दूसरे शब्द पर पहला अक्षर अटकता है
            text = " ".join(f"{w[0]}... {w}" if i % 2 == 0 and w[0].isalpha() else w
                            for i, w in enumerate(text.split()))
        speak = edge_tts.Communicate(text, voice, pitch=f"{pitch + p:+d}Hz",
                                     rate=f"{rate + r:+d}%", volume=f"{vol:+d}%")
        async for chunk in speak.stream():
            if chunk["type"] == "audio":
                audio.extend(chunk["data"])
    if not audio:
        return Response(status_code=400)
    return Response(bytes(audio), media_type="audio/mpeg")
