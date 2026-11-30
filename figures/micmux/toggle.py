"""「動きを触って確かめる」の図。figs.py から呼ぶ。

Space は 3 状態のラジオ（sp0: 初期 / sp1: 押している / sp2: 離した）。
チェックボックスにすると、ページを開いた時点で「離した」側のアニメーションが再生されてしまうため。

CSS のアニメーションは、規則が当たり始めた時点で頭から再生される。これを使って、押した・離した瞬間からの流れを見せる。
注意が 2 つある。
- アニメーション名が同じままだと再生し直されない。押した側と離した側で別名のキーフレームを使う。
- armed を条件にした規則にアニメーションを書くと、armed を切り替えた瞬間に頭から再生し直されてしまう。
  そこで「時間で進む流れ」は armed に依らない規則で動かし、armed は外側のグループ（.ifarmed / .ifdis）の
  見える・見えないだけで表す。実装（client.rs の control）でも、押している間の arm はその場でマイクを開き、
  disarm はその場で閉じる。
"""

# 流れのタイミング（秒）。押したときは実際の速さ（START から約 0.1 秒でマイクが開く）に近づけて短くする
KEY = 0.4    # Space のキー入力が Claude Code に届く
DET = 0.7    # Claude Code → bridge の検出が届く
SIG0 = 0.75  # START が bridge を出る（検出したらすぐ送る）
SIG1 = 1.15  # START が connect に届く（マイクが開く）
AUD = 1.2    # 手元から音声が流れ始める
HOP = 0.7    # 音声が connect から bridge まで届くのにかかる時間
VHOP = 0.45  # 音声が bridge から Claude Code まで届くのにかかる時間（距離が短いので速め）
VAUD = AUD + HOP  # bridge から Claude Code へ流し始める（最初の音声が bridge に届いた直後）
# 離したとき。bridge は録音が消えてから 300 ms 待って STOP を送るので、その間を見せる
OFF_SIG0 = 1.3
OFF_SIG1 = 1.7


def toggle(FONT, BUTTON, switch_css):
    on = ".mm:has(#mm-sp1:checked)"
    off = ".mm:has(#mm-sp2:checked)"
    armed = ":has(#mm-armed:checked)"
    disarmed = ":not(:has(#mm-armed:checked))"
    css = f"""<style>
.mm{{font-family:{FONT};color:#1f2937;max-width:720px;margin:0 auto}}
.mm input{{position:absolute;opacity:0;pointer-events:none}}
.mm .ctl{{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:0 0 8px}}
.mm .ctl label{{{BUTTON};gap:10px;padding:6px 10px;font-size:15px;font-weight:600;line-height:1.25;text-align:left}}
.mm .ctl small{{display:block;font-size:11.5px;font-weight:400;color:#64748b}}
.mm .sp-release{{display:none !important}}
{on} .sp-press{{display:none !important}}
{on} .sp-release{{display:flex !important}}
.mm .cap{{flex:none;display:flex;align-items:center;justify-content:center;width:84px;height:30px;border-radius:7px;
background:linear-gradient(#fff,#eef2f7);border:1px solid #94a3b8;box-shadow:0 4px 0 #94a3b8,0 5px 6px rgba(15,23,42,.15);
font-size:12px;font-weight:600;letter-spacing:.04em;color:#475569;transform:translateY(-2px)}}
.mm .sp-press:active .cap,.mm .sp-release .cap{{transform:translateY(2px);box-shadow:0 0 0 #94a3b8,0 1px 2px rgba(15,23,42,.2);
background:linear-gradient(#dbeafe,#bfdbfe);border-color:#2563eb;color:#1d4ed8}}
@keyframes mm-capdn{{from{{transform:translateY(-2px);box-shadow:0 4px 0 #94a3b8,0 5px 6px rgba(15,23,42,.15)}}}}
@keyframes mm-capup{{from{{transform:translateY(2px);box-shadow:0 0 0 #94a3b8;background:#bfdbfe;border-color:#2563eb}}}}
{on} .sp-release .cap{{animation:mm-capdn .12s ease-out}}
{off} .sp-press .cap{{animation:mm-capup .18s ease-out}}
.mm .sw{{flex:none;position:relative;width:38px;height:22px;border-radius:11px;background:#cbd5e1;transition:background .2s}}
.mm .sw::after{{content:"";position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;background:#fff;transition:transform .2s}}
.mm{armed} label[for=mm-armed],.mm .sp-release{{border-color:#2563eb;background:#eff6ff}}
.mm{armed} label[for=mm-armed] .sw{{background:#2563eb}}
.mm{armed} label[for=mm-armed] .sw::after{{transform:translateX(16px)}}
.mm svg{{width:100%;height:auto}}
.mm .bx{{fill:#f8fafc;stroke:#cbd5e1}}
.mm .pipe{{fill:#eef2ff;stroke:#a5b4fc;stroke-dasharray:6 4}}
.mm .node{{fill:#fff;stroke:#94a3b8}}
.mm text{{font-size:13px;fill:#1f2937}}
.mm .small{{font-size:11px;fill:#64748b}}
.mm .title{{font-size:12px;fill:#475569;font-weight:600}}
.mm .lane{{stroke:#cbd5e1;stroke-width:2}}
.mm .blue{{stroke:#2563eb;stroke-width:2;opacity:0}}
.mm .key,.mm .det,.mm .sig,.mm .dot,.mm .vdot,.mm .lampr,.mm .deny{{opacity:0}}
.mm .key{{fill:#64748b}}
.mm .dot,.mm .vdot{{fill:#2563eb}}
.mm .sig circle,.mm .det{{fill:#f59e0b}}
.mm .sig text{{font-size:10px;font-weight:700;fill:#b45309}}
.mm .deny{{fill:#dc2626;font-size:12px;font-weight:700}}
.mm .mic path,.mm .mic line{{fill:none;stroke-width:1.6;stroke-linecap:round}}
.mm .lamp rect{{fill:#e5e7eb;stroke:#94a3b8}}.mm .lamp path,.mm .lamp line{{stroke:#94a3b8}}
.mm .micon rect{{fill:#ef4444;stroke:#b91c1c}}.mm .micon path,.mm .micon line{{stroke:#b91c1c}}
.mm .ring{{fill:none;stroke:#ef4444;stroke-width:1.5;transform-box:fill-box;transform-origin:center;animation:mm-ring 1.4s ease-out infinite}}
.mm .ring.r2{{animation-delay:.7s}}
@keyframes mm-ring{{from{{transform:scale(.6);opacity:.8}}to{{transform:scale(1.8);opacity:0}}}}
.mm .ifarmed,.mm .ifdis{{opacity:0;transition:opacity .2s}}
.mm{armed} .ifarmed,.mm{disarmed} .ifdis{{opacity:1}}
.mm .wide{{--d:350px;--v:30px}}.mm .narrow{{--d:150px;--v:22px}}
@keyframes mm-r{{from{{transform:translateX(0)}}to{{transform:translateX(var(--d))}}}}
@keyframes mm-r2{{from{{transform:translateX(0)}}to{{transform:translateX(var(--d))}}}}
@keyframes mm-l{{from{{transform:translateX(0)}}to{{transform:translateX(calc(var(--d) * -1))}}}}
@keyframes mm-dn{{from{{transform:translateY(0)}}to{{transform:translateY(var(--v))}}}}
@keyframes mm-dn2{{from{{transform:translateY(0)}}to{{transform:translateY(var(--v))}}}}
@keyframes mm-up{{from{{transform:translateY(0)}}to{{transform:translateY(calc(var(--v) * -1))}}}}
@keyframes mm-on{{to{{opacity:1}}}}
@keyframes mm-vis{{from,to{{opacity:1}}}}
@keyframes mm-vis2{{from,to{{opacity:1}}}}
@keyframes mm-hl{{from,to{{stroke:#f59e0b;stroke-width:2}}}}
@keyframes mm-hl2{{from,to{{stroke:#f59e0b;stroke-width:2}}}}
@keyframes mm-lane-o{{from,to{{stroke:#f59e0b}}}}
@keyframes mm-lane-o2{{from,to{{stroke:#f59e0b}}}}
/* 押した: キー入力 → 検出 → START → マイク ON → 音声（connect → bridge → Claude Code） */
{on} .key{{animation:mm-r {KEY}s linear,mm-vis {KEY}s linear}}
{on} .app{{animation:mm-hl .01s {KEY}s forwards}}
{on} .det{{animation:mm-dn {DET - KEY:.2f}s linear {KEY}s,mm-vis {DET - KEY:.2f}s linear {KEY}s}}
{on} .brid{{animation:mm-hl .01s {DET}s forwards}}
{on} .sig-start{{animation:mm-l {SIG1 - SIG0:.2f}s linear {SIG0}s,mm-vis {SIG1 - SIG0:.2f}s linear {SIG0}s}}
{on} .lane-ctl{{animation:mm-lane-o .01s {SIG0}s forwards}}
{on} .lampr,{on} .deny{{animation:mm-on .01s {SIG1}s forwards}}
{on} .blue-h{{animation:mm-on .01s {AUD}s forwards}}
{on} .dot{{animation:mm-on .01s {AUD}s forwards,mm-r {HOP}s linear {AUD}s infinite}}
{on} .dot.d2{{animation-delay:{AUD + HOP / 3:.2f}s,{AUD + HOP / 3:.2f}s}}
{on} .dot.d3{{animation-delay:{AUD + HOP * 2 / 3:.2f}s,{AUD + HOP * 2 / 3:.2f}s}}
{on} .blue-v{{animation:mm-on .01s {VAUD:.2f}s forwards}}
{on} .vdot{{animation:mm-on .01s {VAUD:.2f}s forwards,mm-up {VHOP}s linear {VAUD:.2f}s infinite}}
{on} .vdot.d2{{animation-delay:{VAUD + VHOP / 3:.2f}s,{VAUD + VHOP / 3:.2f}s}}
{on} .vdot.d3{{animation-delay:{VAUD + VHOP * 2 / 3:.2f}s,{VAUD + VHOP * 2 / 3:.2f}s}}
/* 離した: キー入力 → Claude Code が録音を終える（ここで bridge → Claude Code は止まる）→ 検出 → STOP → マイク OFF。
   STOP が届くまでは手元のマイクと音声が残る（backwards で開始前に from を当てる） */
{off} .key{{animation:mm-r2 {KEY}s linear,mm-vis2 {KEY}s linear}}
{off} .app{{animation:mm-hl2 {KEY}s}}
{off} .det{{animation:mm-dn2 {DET - KEY:.2f}s linear {KEY}s,mm-vis2 {DET - KEY:.2f}s linear {KEY}s}}
{off} .brid{{animation:mm-hl2 {OFF_SIG1 - DET:.2f}s {DET}s}}
{off} .sig-stop{{animation:mm-l {OFF_SIG1 - OFF_SIG0:.2f}s linear {OFF_SIG0}s,mm-vis {OFF_SIG1 - OFF_SIG0:.2f}s linear {OFF_SIG0}s}}
{off} .lane-ctl{{animation:mm-lane-o2 {OFF_SIG1 - OFF_SIG0:.2f}s {OFF_SIG0}s}}
{off} .lampr,{off} .blue-h{{animation:mm-vis2 .01s {OFF_SIG1}s backwards}}
{off} .dot{{animation:mm-vis2 .01s {OFF_SIG1}s backwards,mm-r {HOP}s linear infinite}}
{off} .dot.d2{{animation-delay:{OFF_SIG1}s,{HOP / 3:.2f}s}}
{off} .dot.d3{{animation-delay:{OFF_SIG1}s,{HOP * 2 / 3:.2f}s}}
{off} .blue-v{{animation:mm-vis2 .01s {KEY}s backwards}}
{off} .vdot{{animation:mm-vis2 .01s {KEY}s backwards,mm-up {VHOP}s linear infinite}}
{off} .vdot.d2{{animation-delay:{KEY}s,{VHOP / 3:.2f}s}}
{off} .vdot.d3{{animation-delay:{KEY}s,{VHOP * 2 / 3:.2f}s}}
/* 説明: ①②③ を順に足していく */
.mm .status{{font-size:13.5px;margin-top:6px;padding:8px 10px;border-radius:8px;background:#f1f5f9;line-height:1.5;min-height:4.5em}}
.mm .ph{{display:none}}
.mm:not(:has(#mm-sp1:checked)):not(:has(#mm-sp2:checked)) .ph-idle{{display:block}}
{on} .ph-on,{off} .ph-off{{display:block;opacity:0;animation:mm-on .3s forwards}}
{on} .ph2{{animation-delay:{SIG0}s}}
{off} .ph2{{animation-delay:{OFF_SIG0}s}}
{on} .ph3{{animation-delay:{SIG1}s}}
{off} .ph3{{animation-delay:{OFF_SIG1}s}}
.mm .ph-a,.mm .ph-d{{display:none !important}}
.mm{armed} .ph-a,.mm{disarmed} .ph-d{{display:inline !important}}
{switch_css("mm")}
@media (max-width:679px){{.mm .status{{min-height:7.5em}}.mm .cap{{width:62px}}.mm .ctl label{{gap:8px}}}}
</style>"""

    def svg(wide):
        if wide:
            W, H = 720, 236
            L = dict(bx=(8, 8, 190, 220), term=(28, 52, 150, 40), conn=(28, 130, 150, 40),
                     lamp=(48, 206), deny=(103, 190), pipe=(210, 40, 300, 180), rb=(522, 8, 190, 220),
                     app=(542, 52, 150, 40), brid=(542, 130, 150, 40), x0=178, x1=542, ytl=72, yv=140, yc=160)
        else:
            W, H = 360, 262
            L = dict(bx=(2, 4, 104, 222), term=(9, 44, 90, 32), conn=(9, 118, 90, 44),
                     lamp=(22, 198), deny=(54, 180), pipe=(114, 40, 132, 174), rb=(254, 4, 104, 222),
                     app=(261, 44, 90, 44), brid=(261, 118, 90, 44), x0=99, x1=261, ytl=60, yv=130, yc=150)
        o = [f'<svg class="{"wide" if wide else "narrow"}" viewBox="0 0 {W} {H}" role="img" aria-label="micmux の通信の流れ">']

        def rect(cls, r, rx=6):
            return f'<rect class="{cls}" x="{r[0]}" y="{r[1]}" width="{r[2]}" height="{r[3]}" rx="{rx}"/>'

        def label(r, lines, size=None):
            cx = r[0] + r[2] / 2
            st = f' style="font-size:{size}px"' if size else ""
            if len(lines) == 1:
                return f'<text x="{cx}" y="{r[1] + r[3] / 2 + 4.5}" text-anchor="middle"{st}>{lines[0]}</text>'
            return (f'<text x="{cx}" y="{r[1] + r[3] / 2 - 3}" text-anchor="middle">{lines[0]}</text>'
                    f'<text x="{cx}" y="{r[1] + r[3] / 2 + 14}" text-anchor="middle"{st}>{lines[1]}</text>')

        x0, x1 = L["x0"], L["x1"]
        mid = (x0 + x1) / 2
        yv, yc = L["yv"], L["yc"]
        ay = L["app"][1] + L["app"][3]
        by = L["brid"][1]
        xd, xa = (600, 634) if wide else (291, 321)

        o.append(rect("bx", L["bx"], 10 if wide else 8))
        o.append(rect("bx", L["rb"], 10 if wide else 8))
        o.append(rect("pipe", L["pipe"], 14 if wide else 12))
        if wide:
            o.append('<text class="title" x="20" y="28">接続元 (macOS/Linux)</text><text class="title" x="534" y="28">接続先 (Linux)</text>')
            o.append('<text class="title" x="360" y="32" text-anchor="middle">Match exec でいつもの ssh と同時に接続</text>')
        else:
            o.append('<text class="title" x="54" y="20" text-anchor="middle">接続元</text><text class="small" x="54" y="34" text-anchor="middle">macOS/Linux</text>')
            o.append('<text class="title" x="306" y="20" text-anchor="middle">接続先</text><text class="small" x="306" y="34" text-anchor="middle">Linux</text>')
            o.append(f'<text class="small" x="180" y="{H - 14}" text-anchor="middle">3 本とも、Match exec でいつもの ssh と同時に接続</text>')
        # ssh の 3 本と、接続先の中の 2 本（ノードより先に描いて、ノードの下に潜らせる）
        o.append(f'<line class="lane" x1="{x0}" y1="{L["ytl"]}" x2="{x1}" y2="{L["ytl"]}"/>')
        o.append(f'<text class="small" x="{mid}" y="{L["ytl"] - 8}" text-anchor="middle">{"通常の接続（キー入力・画面）" if wide else "通常の接続"}</text>')
        o.append(f'<circle class="key" cx="{x0 + 8}" cy="{L["ytl"]}" r="4"/>')
        o.append(f'<line class="lane" x1="{x0}" y1="{yv}" x2="{x1}" y2="{yv}"/><text class="small" x="{mid}" y="{yv - 8}" text-anchor="middle">音声 →</text>')
        o.append(f'<line class="lane lane-ctl" x1="{x0}" y1="{yc}" x2="{x1}" y2="{yc}" stroke-dasharray="4 4"/>')
        o.append(f'<text class="small" x="{mid}" y="{yc + 20}" text-anchor="middle">{"← 録音要求（START / STOP）" if wide else "← 録音要求"}</text>')
        o.append(f'<line class="lane" x1="{xd}" y1="{ay}" x2="{xd}" y2="{by}" stroke-dasharray="3 3"/>')
        o.append(f'<line class="lane" x1="{xa}" y1="{ay}" x2="{xa}" y2="{by}"/>')
        ym = (ay + by) / 2 + 4
        o.append(f'<text class="small" x="{xd - 5}" y="{ym}" text-anchor="end">検出</text><text class="small" x="{xa + 5}" y="{ym}">音声</text>')
        # armed のときだけ見える層: 音声の流れ
        o.append('<g class="ifarmed">')
        o.append(f'<line class="blue blue-h" x1="{x0}" y1="{yv}" x2="{x1}" y2="{yv}"/>')
        o.append(f'<line class="blue blue-v" x1="{xa}" y1="{ay}" x2="{xa}" y2="{by}"/>')
        o += [f'<circle class="dot{c}" cx="{x0 + 8}" cy="{yv}" r="5"/>' for c in ("", " d2", " d3")]
        o += [f'<circle class="vdot{c}" cx="{xa}" cy="{by - 4}" r="4"/>' for c in ("", " d2", " d3")]
        o.append('</g>')
        for cls, word in (("sig-start", "START"), ("sig-stop", "STOP")):
            o.append(f'<g class="sig {cls}"><circle cx="{x1 - 6}" cy="{yc}" r="5"/><text x="{x1 - 6}" y="{yc - 8}" text-anchor="middle">{word}</text></g>')
        o.append(f'<circle class="det" cx="{xd}" cy="{ay + 4}" r="4.5"/>')
        # ノード
        o.append(rect("node", L["term"]) + label(L["term"], ["ターミナル"]))
        o.append(rect("node", L["conn"]) + label(L["conn"], ["micmux connect"] if wide else ["micmux", "connect"]))
        o.append(rect("node app", L["app"]) + label(L["app"], ["tmux / Claude Code"] if wide else ["tmux /", "Claude Code"], None if wide else 12))
        o.append(rect("node brid", L["brid"]) + label(L["brid"], ["micmux bridge"] if wide else ["micmux", "bridge"]))
        lx, ly = L["lamp"]
        r = 8 if wide else 7
        sc = 1 if wide else .9
        # マイクの形: 本体（角丸の縦長）・受けの弧・脚
        mic = ('<rect x="-4" y="-10" width="8" height="13" rx="4"/>'
               '<path d="M-7.5 -1.5a7.5 7.5 0 0 0 15 0"/><line x1="0" y1="6" x2="0" y2="9.5"/><line x1="-4" y1="9.5" x2="4" y2="9.5"/>')
        o.append(f'<g class="mic lamp" transform="translate({lx} {ly}) scale({sc})">{mic}</g>'
                 f'<g class="ifarmed"><g class="lampr"><circle class="ring" cx="{lx}" cy="{ly}" r="{r + 3}"/>'
                 f'<circle class="ring r2" cx="{lx}" cy="{ly}" r="{r + 3}"/>'
                 f'<g class="mic micon" transform="translate({lx} {ly}) scale({sc})">{mic}</g></g></g>'
                 f'<text class="small" x="{lx + (24 if wide else 20)}" y="{ly + 4}">{"手元のマイク" if wide else "マイク"}</text>')
        o.append(f'<g class="ifdis"><text class="deny" x="{L["deny"][0]}" y="{L["deny"][1]}" text-anchor="middle">'
                 f'{"✕ 拒否（disarmed）" if wide else "✕ 拒否"}</text></g>')
        o.append("</svg>")
        return "\n".join(o)

    body = f"""<div class="mm">
<input type="checkbox" id="mm-armed" checked><input type="radio" name="mm-sp" id="mm-sp0" checked><input type="radio" name="mm-sp" id="mm-sp1"><input type="radio" name="mm-sp" id="mm-sp2">
<div class="ctl">
<label for="mm-armed"><span class="sw"></span><span>armed<small>録音を許可</small></span></label>
<label class="sp-press" for="mm-sp1"><span class="cap">Space</span><span>を押す<small>録音を始める</small></span></label>
<label class="sp-release" for="mm-sp2"><span class="cap">Space</span><span>を離す<small>録音を終える</small></span></label>
</div>
{svg(True)}
{svg(False)}
<div class="status">
<span class="ph ph-idle">Space を押すと、録音が始まるまでの流れを順に再生します。録音中に armed を切り替えることもできます。</span>
<span class="ph ph-on ph1">① Space が届き、Claude Code が仮想マイクを開く。bridge が気づく</span>
<span class="ph ph-on ph2">② bridge が START を手元へ送る</span>
<span class="ph ph-on ph3"><span class="ph-a">③ 手元のマイクが開き、音声が bridge を経て Claude Code へ届く（実際は START から約 0.1 秒でマイクが開く）</span><span class="ph-d">③ disarmed なので断る（armed にすると、その場でマイクが開く）</span></span>
<span class="ph ph-off ph1">① Space を離すと Claude Code が録音を終える。bridge が気づく</span>
<span class="ph ph-off ph2">② 300 ms 待って、STOP を手元へ送る</span>
<span class="ph ph-off ph3"><span class="ph-a">③ 手元のマイクが閉じ、待機中に戻る</span><span class="ph-d">③ 待機中に戻る（マイクは閉じたまま）</span></span>
</div>
</div>"""
    return css + "\n" + body
