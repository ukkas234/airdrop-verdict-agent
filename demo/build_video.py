#!/usr/bin/env python3
"""Generate demo.html (timed scenes + subtitles) and narration-full.wav
for the Cortensor Airdrop Verdict demo video (rebuild v3 — ENGLISH).

v3 changes vs v2:
- Everything in English: narration (Piper en_US-lessac-medium), on-screen
  text, subtitles. Ukkas asked for English + subtitles after v1.
- Denser visuals (v1 was called ugly: big empty dark slides). Scene 2 is
  now a full real terminal with the complete scout fact block; scene 3
  adds a liquidity-vs-volume bar comparison (28x, visceral); every scene
  fills the frame — no dead black space.
- Narration is Piper en_US (fast, ~0.3 RTF). VoiceStudio needs ~300s/line
  on this CPU — too slow, not used.
Scenes/subtitles/narration lines all use the real SandBase run numbers.

v3.1 fixes (after QC of the first v3 render found the real defects):
- Crossfade between scenes: a scene fades OUT exactly when the next
  fades IN. v3 had ~3s of pure black between every scene (shot gaps).
- Fast staggered reveals: every scene's content is complete ~3s after
  it starts. v3 tied reveals to narration lines, so each frame sat
  half-empty for most of its scene.
- LEAD=2 (animation starts 2s after page load). The record.sh offset
  (Chromium load racing the fixed sleep before ffmpeg starts) varies
  run to run, so alignment is done in POST: mux_final.sh calls
  align_cut.py, which finds the first lit frame in the raw recording
  and cuts so the video starts exactly 2s before scene 1 fades in.
- TARGET 100 (was 115): tighter narration gaps.
- mux trims to TOTAL+LEAD: v3 left a 16s black tail.
- v4 (ukkas: visuals too stiff + ending reads like an ad): motion
  throughout — animated gradient bg, scenes slide in/out, content
  rises in, terminal command types itself, bars grow, VERDICT pulses,
  top progress bar. Ending rewritten: no provider names (DeepSeek /
  OpenRouter / SandBase all out), closes on the verdict + GitHub.
"""
import json, subprocess, os

DEMO = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(DEMO, "audio", "piper-en")
LINES = [
 "Five million O-V-R-A tokens landed in my wallet, uninvited.",
 "Five million tokens I never asked for.",
 "Can I sell them, or is this a trap?",
 "The scout, the first agent, checks live data from DexScreener.",
 "Liquidity: only five thousand, one hundred seventy-seven dollars.",
 "Market cap: eight thousand, three hundred seventy-five dollars.",
 "Twenty-four-hour volume: one hundred forty-five thousand dollars.",
 "Three thousand fifty-eight buys, five hundred seventy-seven sells.",
 "The analyst double-checks the numbers, then gives its verdict.",
 "Risky. Confidence: eighty-five out of one hundred.",
 "Volume is twenty-eight times the liquidity. That is churn, not depth.",
 "In the last six hours: four buys, zero sells.",
 "A buy-only tape is not a working exit.",
 "The pair is twelve hours old, and the chain does not match.",
 "The final agent writes its report to the evidence file.",
 "Five key risks. Next step: hold. Do not buy.",
 "Every number can be re-checked against live sources.",
 "The verdict is written down, with every number traceable.",
 "This whole demo cost zero dollars. No paid API, no card.",
 "Try it on any airdrop. The code is on GitHub.",
]
SHOTS = [(0,2),(3,7),(8,13),(14,16),(17,19)]  # line index ranges (0-based)
TARGET, INTRO, OUTRO, LEAD = 100.0, 2.0, 3.0, 2.0
SR = 22050  # Piper en_US native rate

def wav_dur(path):
    out = subprocess.check_output(["ffprobe","-v","error","-show_entries",
        "format=duration","-of","csv=p=0",path]).decode().strip()
    return float(out)

DURS = [wav_dur(os.path.join(AUD, f"line-{i+1:02d}.wav")) for i in range(20)]
SPEECH = sum(DURS)
rem = TARGET - SPEECH - INTRO - OUTRO
GAP = rem / 23.0
SHOT_GAP = 2 * GAP
print(f"speech={SPEECH:.2f}s gaps: intra={GAP:.2f}s shot={SHOT_GAP:.2f}s")

starts, ends, t = [], [], INTRO
for si,(a,b) in enumerate(SHOTS):
    for i in range(a,b+1):
        starts.append(t); ends.append(t+DURS[i]); t += DURS[i]
        if i < b: t += GAP
        elif si < len(SHOTS)-1: t += SHOT_GAP
TOTAL = t + OUTRO
print("timeline total (excl lead):", round(TOTAL,2), "s; video incl lead:", round(TOTAL+LEAD,2))

subs = ""
for i,(s,e) in enumerate(zip(starts,ends)):
    subs += (f'<div class="sub" style="animation:fadeIn .25s ease {s+LEAD:.2f}s forwards,'
             f'fadeOut .25s ease {e+LEAD:.2f}s forwards">{LINES[i]}</div>\n')

def rev(at):
    return f'animation:riseIn .4s ease {at+LEAD:.2f}s forwards'

def scene_anim(s, next_s=None):
    # Crossfade + slide: this scene slides OUT to the left exactly when
    # the next slides IN from the right, so there is never a black gap
    # between scenes. Last scene has no fadeOut — the video ends on the
    # end card.
    a = f'animation:slideIn .45s ease {s+LEAD:.2f}s forwards'
    if next_s is not None:
        a += f',slideOut .45s ease {next_s+LEAD:.2f}s forwards'
    return a

def stagger(scene_start, k):
    # Reveals fill the frame fast: k-th element appears 0.6s after the
    # previous one, so every scene is complete ~3s after it starts.
    return scene_start + 0.6 * (k + 1)

S1_START, S2_START, S3_START, S4_START, S5_START = [starts[a] for a,_ in SHOTS]

html = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}
body{width:1280px;height:720px;background:linear-gradient(115deg,#0b0e14,#0e1626 45%,#101a2e 70%,#0b0e14);background-size:220% 220%;color:#e6edf3;font-family:'DejaVu Sans',sans-serif;overflow:hidden;cursor:none;animation:bgmove 26s ease-in-out infinite alternate}
.scene{position:absolute;inset:0;padding:48px 64px;opacity:0}
@keyframes bgmove{from{background-position:0% 0%}to{background-position:100% 100%}}
@keyframes fadeIn{to{opacity:1}}
@keyframes fadeOut{to{opacity:0}}
@keyframes riseIn{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
@keyframes slideIn{from{opacity:0;transform:translateX(34px)}to{opacity:1;transform:translateX(0)}}
@keyframes slideOut{to{opacity:0;transform:translateX(-34px)}}
@keyframes growX{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes typing{from{width:0}to{width:100%}}
@keyframes pulse{0%,100%{text-shadow:0 0 0 rgba(248,81,73,0)}50%{text-shadow:0 0 28px rgba(248,81,73,.55)}}
@keyframes prog{from{width:0}to{width:100%}}
.kicker{color:#8b949e;font-size:22px;letter-spacing:3px;text-transform:uppercase;margin-bottom:16px}
.kicker::before{content:"";display:inline-block;width:24px;height:4px;background:#3fb950;margin-right:12px;vertical-align:middle}
.cmd{display:inline-block;white-space:nowrap;overflow:hidden;width:0}
.pulse{animation:pulse 2.2s ease-in-out infinite}
.prog{position:absolute;top:0;left:0;height:5px;background:linear-gradient(90deg,#3fb950,#79c0ff);z-index:60;width:0}
h1{font-size:60px;line-height:1.08}
.big{font-size:84px;font-weight:700;line-height:1.05}
.red{color:#f85149}.green{color:#3fb950}.amber{color:#d29922}.mut{color:#8b949e}
.term{background:#11161f;border:1px solid #30363d;border-radius:12px;padding:24px 30px;font-family:'DejaVu Sans Mono',monospace;font-size:25px;line-height:1.5}
.term .hd{color:#8b949e;font-size:20px;margin-bottom:12px}
.rev{opacity:0}
.sub{position:absolute;left:0;right:0;bottom:0;padding:16px 64px 24px;font-size:29px;line-height:1.3;text-align:center;color:#fff;background:rgba(0,0,0,.72);opacity:0;z-index:50}
.bullet{font-size:30px;line-height:1.5;margin-top:12px}
.bullet b{color:#f85149}
.file{font-family:'DejaVu Sans Mono',monospace;font-size:24px;line-height:1.6}
.file .fn{color:#79c0ff;font-size:22px;margin-bottom:12px}
.center{text-align:center}
.chips{display:flex;gap:16px;margin-top:34px}
.chip{flex:1;background:#11161f;border:1px solid #30363d;border-radius:12px;padding:18px 20px}
.chip .l{color:#8b949e;font-size:18px;text-transform:uppercase;letter-spacing:2px}
.chip .v{font-size:28px;font-weight:700;margin-top:6px}
.bar-row{margin-top:18px}
.bar-row .bl{font-size:24px;margin-bottom:8px}
.bar{height:30px;border-radius:6px;background:#21262d;overflow:hidden}
.bar > div{height:100%;border-radius:6px}
</style></head><body>
"""
# Scene 1 — the problem (dense: hook + amount + ids + stat chips)
html += f"""<div class="prog" style="animation:prog {TOTAL+LEAD:.0f}s linear {LEAD:.0f}s forwards"></div>
<section class="scene" style="{scene_anim(S1_START, S2_START)}">
<div class="kicker">Cortensor #5 &middot; Airdrop Verdict</div>
<h1>An airdrop landed on its own.<br>Can I sell it &mdash; or is it a trap?</h1>
<div class="big green" style="margin-top:24px">5,000,000 $OVRA</div>
<div class="mut" style="font-size:23px;margin-top:12px;font-family:'DejaVu Sans Mono',monospace">0xeeded0dc8fed5635ae3088e5524ddf18d85d5f32 &middot; HyperEVM<br>wallet 0xf19b&hellip;e06</div>
<div class="chips"><div class="chip"><div class="l">Received</div><div class="v">3 Dec 2026</div></div>
<div class="chip"><div class="l">Chain</div><div class="v">HyperEVM</div></div>
<div class="chip"><div class="l">Pair age</div><div class="v">~12 hours</div></div></div></section>
"""
# Scene 2 — scout: real terminal, full fact block
r = [stagger(S2_START, k) for k in range(5)]
html += f"""<section class="scene" style="{scene_anim(S2_START, S3_START)}">
<div class="kicker">Scout &middot; live data from DexScreener</div>
<div class="term"><div class="hd cmd" style="animation:typing 1.6s steps(76) {S2_START+LEAD+0.3:.2f}s forwards">$ python -m verdict.run 0xeeded0&hellip;5f32 --chain hyper-evm --profile sandbase</div>
<div class="rev" style="{rev(r[0])}">price <b class="green">$0.000008502</b> &middot; liquidity <b class="amber">$5,177.17</b> &middot; mcap <b>$8,375</b></div>
<div class="rev" style="{rev(r[1])}">24h volume <b>$145,695.30</b> &middot; 24h txns: <b class="green">3,058 buys</b> / <b class="red">577 sells</b></div>
<div class="rev" style="{rev(r[2])}">6h txns: <b class="green">4 buys</b> / <b class="red">0 sells</b> &middot; pair created 2026-12-02</div>
<div class="rev" style="{rev(r[3])}">wallet balance: <b class="amber">INCONCLUSIVE</b> (all public RPCs returned empty)</div>
<div class="rev" style="{rev(r[4])}"><span class="mut">retrieved 2026-12-03 14:22 WIB &middot; chain reported by pair: elysium</span></div>
</div>
<div class="mut" style="font-size:22px;margin-top:20px">Sells work &mdash; not a honeypot. But the market is thin.</div></section>
"""
# Scene 3 — analyst: verdict + bullets + bar comparison
r = [stagger(S3_START, k) for k in range(5)]
html += f"""<section class="scene" style="{scene_anim(S3_START, S4_START)}">
<div class="kicker">Analyst &middot; double-checks the scout numbers</div>
<div class="big red rev" style="{rev(r[0])}"><span class="pulse">VERDICT: RISKY</span></div>
<div class="rev" style="font-size:34px;margin-top:8px;{rev(r[1])}">confidence: <b>85</b> / 100</div>
<div class="bullet rev" style="{rev(r[2])}"><b>&bull;</b> Volume <b>28&times;</b> liquidity ($145,695 vs $5,177) &mdash; churn, not depth</div>
<div class="bullet rev" style="{rev(r[3])}"><b>&bull;</b> Buy-only tape: last 6h <b>4 buys / 0 sells</b> &mdash; no working exit</div>
<div class="bar-row rev" style="{rev(r[4])}">
<div class="bl">Liquidity &nbsp;<b class="amber">$5,177</b></div>
<div class="bar"><div style="width:4%;background:#d29922;transform:scaleX(0);transform-origin:left;animation:growX .8s ease {r[4]+LEAD:.2f}s forwards"></div></div>
<div class="bl" style="margin-top:12px">24h volume &nbsp;<b class="red">$145,695</b></div>
<div class="bar"><div style="width:100%;background:#f85149;transform:scaleX(0);transform-origin:left;animation:growX .8s ease {r[4]+LEAD:.2f}s forwards"></div></div>
</div></section>
"""
# Scene 4 — verdict file, full contents
r = [stagger(S4_START, k) for k in range(3)]
html += f"""<section class="scene" style="{scene_anim(S4_START, S5_START)}">
<div class="kicker">Verdict &middot; written report</div>
<div class="file"><div class="fn">evidence/sandbase-verdict.md &nbsp;<span class="mut">&mdash; written by the verdict agent, 3 Dec 2026 14:29 WIB</span></div>
<div class="rev" style="{rev(r[0])}">1. Depth near-zero &mdash; a few hundred dollars move the price<br>2. No functioning exit &mdash; buy-only tape</div>
<div class="rev" style="{rev(r[1])}">3. Chain mismatch &mdash; marketable token unconfirmed<br>4. Wallet balance INCONCLUSIVE (RPC failed)</div>
<div class="rev" style="{rev(r[2])}">5. No explorer verification / holder count / supply<br><br><span class="amber">Next step: Hold &mdash; no buy side.</span></div>
</div></section>
"""
# Scene 5 — cost
r = [stagger(S5_START, 0), stagger(S5_START, 1)]
html += f"""<section class="scene center" style="{scene_anim(S5_START)}">
<div class="kicker">The verdict</div>
<div class="big green rev" style="{rev(r[0])}">$0</div>
<div class="rev" style="font-size:32px;margin-top:16px;{rev(r[0])}">No paid API. No card.</div>
<div class="mut rev" style="font-size:26px;margin-top:14px;{rev(r[1])}">Every number traceable &mdash; full code + evidence on GitHub</div>
<div class="mut" style="font-size:22px;margin-top:40px">Airdrop Verdict &middot; Cortensor Hackathon #5 &middot; github.com/ukkas234/airdrop-verdict-agent</div>
</section>
"""
html += subs + "</body></html>"
open(os.path.join(DEMO,"demo.html"),"w").write(html)
print("demo.html written", len(html), "bytes")

# ---- narration wav: intro silence + lines + gaps (Piper 22050 Hz mono) ----
def silence(sec, path):
    subprocess.run(["ffmpeg","-y","-v","error","-f","lavfi","-i",
        f"anullsrc=r={SR}:cl=mono","-t",str(sec),"-c:a","pcm_s16le",path],check=True)
silence(GAP, "/tmp/sil_gap.wav"); silence(SHOT_GAP, "/tmp/sil_shot.wav")
silence(INTRO, "/tmp/sil_intro.wav"); silence(OUTRO, "/tmp/sil_outro.wav")
parts = ["/tmp/sil_intro.wav"]
for si,(a,b) in enumerate(SHOTS):
    for i in range(a,b+1):
        parts.append(os.path.join(AUD, f"line-{i+1:02d}.wav"))
        if i < b: parts.append("/tmp/sil_gap.wav")
        elif si < len(SHOTS)-1: parts.append("/tmp/sil_shot.wav")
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
    json.dump({"starts":starts,"ends":ends,"total":TOTAL,"lead":LEAD,
               "durs":DURS,"gap":GAP,"shot_gap":SHOT_GAP},f,indent=1)
