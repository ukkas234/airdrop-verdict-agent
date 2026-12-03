#!/usr/bin/env python3
"""Generate demo.html (timed scenes + subtitles) and narration-full.wav
for the Cortensor Airdrop Verdict demo video. Single source of truth:
the measured Piper line durations below."""
import json, subprocess, os

DEMO = os.path.dirname(os.path.abspath(__file__))
DURS = [2.754,3.195,2.673,4.287,4.240,3.602,4.751,4.914,3.416,3.184,
        5.517,3.230,3.033,3.764,3.683,4.171,3.277,3.985,2.232,3.671]
LINES = [
 "Airdrop masuk sendiri ke wallet saya.",
 "Lima juta token OVRA, tanpa saya minta.",
 "Bisa dijual, atau ini jebakan?",
 "Scout, agen pertama, cek data live dari DexScreener.",
 "Likuiditas cuma lima ribu seratus tujuh puluh tujuh dolar.",
 "Market cap delapan ribu tiga ratus tujuh puluh lima.",
 "Volume dua puluh empat jam, seratus empat puluh lima ribu dolar.",
 "Tiga ribu lima puluh delapan beli, lima ratus tujuh puluh tujuh jual.",
 "Analyst cek ulang angkanya, lalu kasih verdict.",
 "RISKY, confidence delapan puluh lima.",
 "Volume dua puluh delapan kali lipat likuiditas, itu churn, bukan kedalaman.",
 "Enam jam terakhir, empat beli, nol jual.",
 "Tape beli saja, bukan exit yang berfungsi.",
 "Pair baru dua belas jam, dan chain-nya tidak cocok.",
 "Agen terakhir menulis laporannya ke file evidence.",
 "Lima risiko utama, dan langkah berikut: hold, jangan beli.",
 "Semua angka bisa dicek ulang dari sumber live.",
 "Seluruh demo jalan di DeepSeek gratis lewat SandBase.",
 "Nol dolar, tanpa kartu.",
 "Dipakai karena kuota OpenRouter habis hari ini.",
]
SHOTS = [(0,2),(3,7),(8,13),(14,16),(17,19)]  # line index ranges (0-based)
INTRO, GAP, SHOT_GAP, OUTRO, LEAD = 1.0, 0.4, 1.0, 2.0, 2.0

# ---- timeline (seconds, relative to timeline t=0 = intro start) ----
starts, ends, t = [], [], INTRO
for si,(a,b) in enumerate(SHOTS):
    for i in range(a,b+1):
        starts.append(t); ends.append(t+DURS[i]); t += DURS[i]
        if i < b: t += GAP
        elif si < len(SHOTS)-1: t += SHOT_GAP
TOTAL = t + OUTRO
print("timeline total (excl lead):", round(TOTAL,2), "s; video incl lead:", round(TOTAL+LEAD,2))

# ---- subtitles ----
subs = ""
for i,(s,e) in enumerate(zip(starts,ends)):
    subs += (f'<div class="sub" style="animation:fadeIn .25s ease {s+LEAD:.2f}s forwards,'
             f'fadeOut .25s ease {e+LEAD:.2f}s forwards">{LINES[i]}</div>\n')

# ---- scene reveal helpers ----
def rev(at):
    return f'animation:fadeIn .35s ease {at+LEAD:.2f}s forwards'

def scene_anim(s, e):
    return (f'animation:fadeIn .45s ease {s+LEAD:.2f}s forwards,'
            f'fadeOut .45s ease {e+LEAD:.2f}s forwards')

S1_START, S2_START, S3_START, S4_START, S5_START = [starts[a] for a,_ in SHOTS]
S_ENDS = [ends[b] for _,b in SHOTS]

html = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}
body{width:1280px;height:720px;background:#0b0e14;color:#e6edf3;font-family:'DejaVu Sans',sans-serif;overflow:hidden;cursor:none}
.scene{position:absolute;inset:0;padding:56px 64px;opacity:0}
@keyframes fadeIn{to{opacity:1}}
@keyframes fadeOut{to{opacity:0}}
.kicker{color:#8b949e;font-size:22px;letter-spacing:3px;text-transform:uppercase;margin-bottom:18px}
h1{font-size:64px;line-height:1.08}
.big{font-size:88px;font-weight:700;line-height:1.05}
.red{color:#f85149}.green{color:#3fb950}.amber{color:#d29922}.mut{color:#8b949e}
.term{background:#11161f;border:1px solid #30363d;border-radius:12px;padding:26px 30px;font-family:'DejaVu Sans Mono',monospace;font-size:26px;line-height:1.55}
.term .hd{color:#8b949e;font-size:20px;margin-bottom:12px}
.rev{opacity:0}
.sub{position:absolute;left:0;right:0;bottom:0;padding:18px 64px 26px;font-size:30px;line-height:1.3;text-align:center;color:#fff;background:rgba(0,0,0,.72);opacity:0;z-index:50}
.bullet{font-size:30px;line-height:1.5;margin-top:14px}
.bullet b{color:#f85149}
.file{font-family:'DejaVu Sans Mono',monospace;font-size:24px;line-height:1.6}
.file .fn{color:#79c0ff;font-size:22px;margin-bottom:14px}
.center{text-align:center}
</style></head><body>
"""
# Scene 1
html += f"""<section class="scene" style="{scene_anim(S1_START, S_ENDS[0])}">
<div class="kicker">Cortensor #5 &middot; Airdrop Verdict</div>
<h1>Airdrop masuk sendiri.<br>Bisa dijual, atau jebakan?</h1>
<div class="big green" style="margin-top:28px">5.000.000 $OVRA</div>
<div class="mut" style="font-size:24px;margin-top:14px;font-family:'DejaVu Sans Mono',monospace">0xeeded0dc8fed5635ae3088e5524ddf18d85d5f32 &middot; HyperEVM<br>wallet 0xf19b&hellip;e06</div></section>
"""
# Scene 2
r = [starts[3],starts[4],starts[5],starts[6],starts[7]]
html += f"""<section class="scene" style="{scene_anim(S2_START, S_ENDS[1])}">
<div class="kicker">Scout &middot; data live dari DexScreener</div>
<div class="term"><div class="hd">$ python -m verdict.run 0xeeded0&hellip;5f32 --chain hyper-evm</div>
<div class="rev" style="{rev(r[0])}">price <b class="green">$0.000008502</b> &middot; liquidity <b class="amber">$5,177.17</b></div>
<div class="rev" style="{rev(r[1])}">mcap <b>$8,375</b> &middot; 24h volume <b>$145,695.30</b></div>
<div class="rev" style="{rev(r[2])}">24h txns: <b class="green">3,058 buys</b> / <b class="red">577 sells</b> &middot; pair age ~12h</div>
<div class="rev" style="{rev(r[3])}">wallet balance: <b class="amber">INCONCLUSIVE</b> (RPC returned empty)</div>
<div class="rev" style="{rev(r[4])}"><span class="mut">retrieved 2026-12-03 14:22 WIB &middot; pair created 2026-12-02</span></div>
</div></section>
"""
# Scene 3
r = [starts[8],starts[9],starts[10],starts[11],starts[13]]
html += f"""<section class="scene" style="{scene_anim(S3_START, S_ENDS[2])}">
<div class="kicker">Analyst &middot; cek ulang angka Scout</div>
<div class="big red rev" style="{rev(r[0])}">VERDICT: RISKY</div>
<div class="rev" style="font-size:34px;margin-top:10px;{rev(r[1])}">confidence: <b>85</b> / 100</div>
<div class="bullet rev" style="{rev(r[2])}"><b>&bull;</b> Volume <b>28&times;</b> likuiditas ($145,695 vs $5,177) &mdash; churn, bukan depth</div>
<div class="bullet rev" style="{rev(r[3])}"><b>&bull;</b> Buy-only tape: 6 jam terakhir <b>4 beli / 0 jual</b></div>
<div class="bullet rev" style="{rev(r[4])}"><b>&bull;</b> Chain mismatch: pair bilang <b>elysium</b>, bukan hyper-evm</div>
</section>
"""
# Scene 4
r = [starts[14],starts[15],starts[16]]
html += f"""<section class="scene" style="{scene_anim(S4_START, S_ENDS[3])}">
<div class="kicker">Verdict &middot; laporan tertulis</div>
<div class="file"><div class="fn">evidence/sandbase-verdict.md</div>
<div class="rev" style="{rev(r[0])}">1. Depth near-zero &mdash; ratusan dolar gerakkan harga<br>2. No functioning exit &mdash; buy-only tape</div>
<div class="rev" style="{rev(r[1])}">3. Chain mismatch &mdash; token marketable belum terkonfirmasi<br>4. Wallet balance INCONCLUSIVE (RPC gagal)</div>
<div class="rev" style="{rev(r[2])}">5. Tanpa verifikasi explorer / holder / supply<br><br><span class="amber">Next step: Hold &mdash; no buy side.</span></div>
</div></section>
"""
# Scene 5
r = [starts[17],starts[19]]
html += f"""<section class="scene center" style="{scene_anim(S5_START, S_ENDS[4])}">
<div class="kicker">Biaya demo</div>
<div class="big green rev" style="{rev(r[0])}">$0</div>
<div class="rev" style="font-size:32px;margin-top:16px;{rev(r[0])}">DeepSeek V4.1 Flash via SandBase &mdash; gratis, tanpa kartu</div>
<div class="mut rev" style="font-size:26px;margin-top:14px;{rev(r[1])}">OpenRouter: kuota 50/hari habis &mdash; reset besok 07:00 WIB</div>
<div class="mut" style="font-size:22px;margin-top:44px">Airdrop Verdict &middot; Cortensor Hackathon #5</div>
</section>
"""
html += subs + "</body></html>"
open(os.path.join(DEMO,"demo.html"),"w").write(html)
print("demo.html written", len(html), "bytes")

# ---- narration wav: intro silence + lines + gaps ----
AUD = os.path.join(DEMO,"audio","piper")
def silence(sec, path):
    subprocess.run(["ffmpeg","-y","-v","error","-f","lavfi","-i",
        f"anullsrc=r=22050:cl=mono","-t",str(sec),"-c:a","pcm_s16le",path],check=True)
silence(GAP, "/tmp/sil04.wav"); silence(SHOT_GAP, "/tmp/sil10.wav")
silence(INTRO, "/tmp/sil_intro.wav"); silence(OUTRO, "/tmp/sil_outro.wav")
parts = ["/tmp/sil_intro.wav"]
for si,(a,b) in enumerate(SHOTS):
    for i in range(a,b+1):
        parts.append(os.path.join(AUD, f"line-{i+1:02d}.wav"))
        if i < b: parts.append("/tmp/sil04.wav")
        elif si < len(SHOTS)-1: parts.append("/tmp/sil10.wav")
parts.append("/tmp/sil_outro.wav")
with open("/tmp/concat.txt","w") as f:
    for p in parts: f.write(f"file '{p}'\n")
subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",
    "/tmp/concat.txt","-c:a","pcm_s16le",
    os.path.join(DEMO,"narration-full.wav")],check=True)
d = subprocess.check_output(["ffprobe","-v","error","-show_entries",
    "format=duration","-of","csv=p=0",os.path.join(DEMO,"narration-full.wav")]).decode().strip()
print("narration-full.wav:", d, "s (target", round(TOTAL,2), ")")
with open(os.path.join(DEMO,"timeline.json"),"w") as f:
    json.dump({"starts":starts,"ends":ends,"total":TOTAL,"lead":LEAD},f,indent=1)
