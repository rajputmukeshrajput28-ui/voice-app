import io, os, re, wave
from fastapi import FastAPI, Body, HTTPException
from fastapi.responses import HTMLResponse, Response
from google import genai

app = FastAPI()
G_VOICES = {"कथावाचक": "Charon", "आदमी": "Orus", "औरत": "Kore", "बूढ़ी औरत": "Gacrux", "बच्चा": "Leda"}
MOODS = [("shivering from cold, trembling voice", r"ठंड|सर्दी|काँप|कांप"),
         ("scared, hushed", r"डर|भूत|बचाओ|कौन है"),
         ("angry", r"गुस्सा|गुस्से|चुप रहो|निकल जाओ"),
         ("sad, emotional", r"दुख|आँसू|आंसू|दर्द|रोते|रोती")]

PAGE = """<!doctype html><html lang="hi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>मेरा वॉइस ओवर</title>
<style>:root{color-scheme:light dark}body{font:18px system-ui;max-width:600px;margin:auto;padding:16px}
textarea,select,button,audio{width:100%;box-sizing:border-box;font:inherit;margin:4px 0;padding:10px}
.b{border:1px solid #888;border-radius:10px;padding:8px;margin:10px 0}
button{background:#b0124f;color:#fff;border:0;border-radius:8px}</style>
<h2>AI वॉइस ओवर</h2><div id="list"></div>
<button id="add">+ लाइन जोड़ें</button><button id="go">पूरी आवाज़ बनाओ</button>
<p id="m"></p><audio id="a" controls></audio><a id="d" download="voiceover.wav" hidden>⬇ डाउनलोड</a>
<script>
const names=NAMES;
function row(){const b=document.createElement('div');b.className='b';
b.innerHTML='<select></select><textarea rows="3" placeholder="डायलॉग"></textarea><button>हटाओ</button>';
names.forEach(n=>b.firstChild.add(new Option(n)));b.querySelector('button').onclick=()=>b.remove();list.append(b)}
row();add.onclick=row;
go.onclick=async()=>{const rows=[...list.children].map(b=>({who:b.querySelector('select').value,text:b.querySelector('textarea').value}));
m.textContent='बन रहा है…';d.hidden=true;go.disabled=true;
try{const r=await fetch('/tts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({rows})});
if(!r.ok)throw Error((await r.json()).detail);
const u=URL.createObjectURL(await r.blob());a.src=d.href=u;d.hidden=false;m.textContent='तैयार है।'}
catch(e){m.textContent='गलती: '+e.message}
go.disabled=false};
</script></html>"""

@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE.replace("NAMES", str(list(G_VOICES)))

def groups(rows):  # एक request में ज़्यादा से ज़्यादा 2 किरदार
    part = []
    for row in rows:
        if len({r["who"] for r in part} | {row["who"]}) > 2:
            yield part
            part = []
        part.append(row)
    if part:
        yield part

@app.post("/tts")
def tts(rows: list[dict] = Body(..., embed=True)):
    rows = [r for r in rows if r.get("text", "").strip() and r.get("who") in G_VOICES]
    if not rows:
        raise HTTPException(400, "डायलॉग लिखें।")
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise HTTPException(500, "Render में GEMINI_API_KEY नहीं है।")
    client = genai.Client(api_key=key)
    out = io.BytesIO()
    final = wave.open(out, "wb")
    final.setparams((1, 2, 24000, 0, "NONE", "NONE"))
    try:
        for group in groups(rows):
            who = list(dict.fromkeys(r["who"] for r in group))
            parts = []
            for r in group:
                meta = {}
                mood = next((s for s, p in MOODS if re.search(p, r["text"])), None)
                if mood:
                    meta["style"] = mood
                if len(who) == 2:
                    meta["speaker"] = f"S{who.index(r['who'])}"
                parts.append({"text": r["text"], **({"speech_metadata": meta} if meta else {})})
            if len(who) == 2:
                speech = {"multi_speaker_voice_config": {"speaker_voice_configs": [
                    {"speaker": f"S{i}", "voice_config": {"prebuilt_voice_config": {"voice_name": G_VOICES[w]}}}
                    for i, w in enumerate(who)]}}
            else:
                speech = {"voice_config": {"voice": G_VOICES[who[0]]}}
            res = client.models.generate_content(
                model="gemini-3.8-flash-tts", contents=[{"role": "user", "parts": parts}],
                config={"response_modalities": ["AUDIO"], "speech_config": speech})
            data = res.candidates[0].content.parts[0].inline_data.data
            with wave.open(io.BytesIO(data)) as w:
                final.writeframes(w.readframes(w.getnframes()))
    except Exception as e:
        raise HTTPException(500, str(e)[:200])
    final.close()
    return Response(out.getvalue(), media_type="audio/wav")
