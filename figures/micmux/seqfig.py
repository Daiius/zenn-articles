"""「1 ステップずつ追う」のシーケンス図。figs.py から呼ぶ。

記事の mermaid のシーケンス図と、手順・文言・矢印の種類（実線 = 人の操作と音声 / 点線 = 自動）を揃えてある。
ただし bridge の起動と終了は、実装どおり connect から矢印を引く（connect が ssh 越しに micmux bridge を起動し、
接続が切れると bridge も終わる）。mermaid を直したら、ここの STEPS も合わせて直す。

一度に見せるのは WIN 行。超えたら古い行から上へスクロールしてヘッダーの裏に隠す。
Zenn の html-embed は iframe の高さが 500px で頭打ちになるので、どの幅でも 500px に収めること。
"""

PARTS = [  # (key, 広い版のラベル, 狭い版のラベル（| で改行）)
    ("term", "ターミナル", "ターミナル"),
    ("conn", "micmux connect", "micmux|connect"),
    ("brid", "micmux bridge", "micmux|bridge"),
    ("app", "Claude Code", "Claude|Code"),
]
GROUPS = [("接続元 (macOS)", "term", "conn"), ("接続先 (Debian)", "brid", "app")]

# 行: ("msg", from, to, ラベル, 狭い版のラベル, 自動か) / ("note", 範囲, 文言)。範囲は "all" か参加者の key
# 各ステップ: (行のリスト, 説明)
STEPS = [
    ([("msg", "term", "term", "ssh 接続を開始", "ssh 接続", False)],
     "いつも通り ssh 接続を開始します。"),
    ([("msg", "term", "conn", "Match exec で micmux connect を自動起動", "connect 起動", True),
      ("msg", "conn", "brid", "micmux bridge を起動（ssh 経由）", "bridge 起動", True)],
     ".ssh/config の Match exec で micmux connect が起動し、connect が ssh 経由で micmux bridge を起動します。"),
    ([("note", "all", "音声入力の開始シーケンス"),
      ("msg", "term", "app", "音声入力をトリガー（Space 長押しなど）", "Space 長押し", False)],
     "Claude Code で音声入力をトリガーします（Space 長押しなど）。"),
    ([("msg", "app", "brid", "マイクを使用", "マイクを使用", True)],
     "Claude Code がマイクを使い始めます。使うのは bridge が用意した仮想マイクです。"),
    ([("msg", "brid", "brid", "音声入力開始を検出", "開始を検出", True)],
     "bridge が音声入力の開始を検出します。"),
    ([("msg", "brid", "conn", "START（ssh 経由）", "START", True)],
     "bridge が START を ssh 経由で手元へ送ります。"),
    ([("msg", "conn", "conn", "接続元のマイク使用開始", "マイク ON", True)],
     "接続元（手元）のマイクを使い始めます。"),
    ([("note", "term", "「こんにちは！」"),
      ("msg", "term", "conn", "", "", False)],
     "手元のマイクに向かって「こんにちは！」と話します。"),
    ([("msg", "conn", "brid", "音声（ssh 経由）「こんにちは！」", "音声", False)],
     "音声が ssh 経由で bridge へ届きます。"),
    ([("msg", "brid", "app", "音声入力", "音声入力", False),
      ("note", "app", "「こんにちは！」")],
     "bridge から Claude Code へ音声入力として渡り、「こんにちは！」が入力されます。"),
    ([("note", "all", "音声入力の終了シーケンス"),
      ("msg", "term", "app", "音声入力を終了（Space 離すなど）", "Space 離す", False)],
     "音声入力を終了します（Space を離すなど）。"),
    ([("msg", "app", "brid", "マイク使用終了", "使用終了", True)],
     "Claude Code がマイクの使用を終えます。"),
    ([("msg", "brid", "brid", "音声入力終了を検出", "終了を検出", True)],
     "bridge が音声入力の終了を検出します。"),
    ([("msg", "brid", "conn", "STOP（ssh 経由）", "STOP", True)],
     "bridge が STOP を ssh 経由で手元へ送ります。"),
    ([("msg", "conn", "conn", "接続元のマイク使用終了", "マイク OFF", True)],
     "接続元のマイクの使用を終えます。"),
    ([("msg", "term", "term", "ssh 切断", "ssh 切断", False)],
     "作業を終えて ssh を切断します。"),
    ([("msg", "term", "conn", "micmux connect が自動で終了", "connect 終了", True),
      ("msg", "conn", "brid", "接続が切れ、micmux bridge も終了", "bridge 終了", True)],
     "ssh の終了に気づいて micmux connect が終了します。接続が切れた micmux bridge も後片付けをして終了します。"),
]
MIC_ON = range(7, 15)  # 手元のマイクが開いているステップ（1 始まり）
# ステップのグループ。番号のボタン・説明欄・区切りのノートをこの色で塗り分ける
# (key, 名前, 薄い色, 枠の色, 濃い色, 文字色, ステップ)
PHASES = [
    ("conn", "接続・切断", "#f1f5f9", "#cbd5e1", "#475569", "#334155", [1, 2, 16, 17]),
    ("start", "音声入力の開始", "#ecfdf5", "#a7f3d0", "#059669", "#065f46", range(3, 11)),
    ("end", "音声入力の終了", "#f5f3ff", "#ddd6fe", "#7c3aed", "#5b21b6", range(11, 16)),
]


def phase(k):
    return next(ph for ph in PHASES if k in ph[6])
WIN = 7  # 一度に見せる行数


def rows():
    """(ステップ番号, 行) を順に並べる"""
    return [(k, r) for k, (rs, _) in enumerate(STEPS, 1) for r in rs]


def last_row(k):
    return max(i for i, (s, _) in enumerate(rows()) if s == k)


def svg(cls, width, xs, head_h, row, font, hfont, hw, narrow, mid):
    gl = 16  # 箱のラベルの高さ
    hb = gl + head_h + 6  # 固定するヘッダー帯の高さ
    top = hb + 6
    h = top + row * WIN + 4
    P = {k: x for (k, *_), x in zip(PARTS, xs)}
    gpad = 3 if narrow else 8  # 狭い版は箱どうしが重ならないよう詰める
    gx = {name: (P[a] - hw / 2 - gpad, P[b] + hw / 2 + gpad) for name, a, b in GROUPS}
    out = [f'<svg class="{cls}" viewBox="0 0 {width} {h}" role="img" aria-label="micmux の音声入力の流れ">',
           f'<defs><marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
           '<path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>']
    # 箱（接続元・接続先）は全体の背景
    for name, _, _ in GROUPS:
        x0, x1 = gx[name]
        out.append(f'<rect class="grp" x="{x0}" y="2" width="{x1 - x0}" height="{h - 4}" rx="8"/>')
    out += [f'<line class="ll" x1="{x}" y1="{gl + 2 + head_h}" x2="{x}" y2="{h - 2}"/>' for x in xs]
    # 行（スクロールする部分）
    out.append('<g class="rows">')
    for i, (k, r) in enumerate(rows()):
        y0 = top + row * i
        if r[0] == "note":
            _, span, text = r
            nf = font
            if span == "all":
                nx0, nx1 = xs[0] - hw / 2, xs[-1] + hw / 2
            else:
                nx0, nx1 = P[span] - hw / 2 + 4, P[span] + hw / 2 - 4
                if narrow:  # 参加者の幅に収まるよう、「」を外して小さくする
                    text, nf = text.strip("「」"), font - 1
            pc = f" n-{phase(k)[0]}" if span == "all" else ""
            out.append(f'<g class="m m{k} note{pc}"><rect x="{nx0}" y="{y0 + 4}" width="{nx1 - nx0}" height="{row - 8}" rx="4"/>'
                       f'<text x="{(nx0 + nx1) / 2}" y="{y0 + row / 2 + font * 0.36}" text-anchor="middle" style="font-size:{nf}px">{text}</text></g>')
            continue
        _, a, b, label, nlabel, auto = r
        label = nlabel if narrow else label
        y = y0 + row * 0.66
        xa, xb = P[a], P[b]
        if a == b:
            d = f"M{xa} {y - 7}h30v14h-26"
            tx, ty, anchor = xa + 36, y + 5, "start"
        else:
            d = f"M{xa} {y}L{xb + (-4 if xb > xa else 4)} {y}"
            tx, ty, anchor = (xa + xb) / 2, y - 7, "middle"
        c = f"m m{k}" + (" auto" if auto else "")
        t = f'<text x="{tx}" y="{ty}" text-anchor="{anchor}" style="font-size:{font}px">{label}</text>' if label else ""
        out.append(f'<g class="{c}"><path d="{d}" marker-end="url(#{mid})"/>{t}</g>')
    out.append('</g>')
    # ヘッダー（固定）。上へ送った行はこの帯の裏に隠れる。箱の部分は箱の色で塗る
    out.append(f'<rect class="hbg" x="0" y="0" width="{width}" height="{hb}"/>')
    for name, _, _ in GROUPS:
        x0, x1 = gx[name]
        out.append(f'<path class="grp" d="M{x0} {hb}V10a8 8 0 0 1 8 -8H{x1 - 8}a8 8 0 0 1 8 8V{hb}"/>')
        out.append(f'<rect class="grpf" x="{x0 + 0.5}" y="10" width="{x1 - x0 - 1}" height="{hb - 9}"/>')
        out.append(f'<text class="gt" x="{(x0 + x1) / 2}" y="{gl - 1}" text-anchor="middle">{name}</text>')
    for (key, wl, nl), x in zip(PARTS, xs):
        lines = (nl if narrow else wl).split("|")
        out.append(f'<rect class="hd" x="{x - hw / 2}" y="{gl + 2}" width="{hw}" height="{head_h}" rx="6"/>')
        st = f' style="font-size:{hfont}px"'
        cy = gl + 2 + head_h / 2
        if len(lines) == 1:
            out.append(f'<text x="{x}" y="{cy + hfont * 0.36}" text-anchor="middle"{st}>{lines[0]}</text>')
        else:
            out.append(f'<text x="{x}" y="{cy - 2}" text-anchor="middle"{st}>{lines[0]}</text>'
                       f'<text x="{x}" y="{cy + hfont + 1}" text-anchor="middle"{st}>{lines[1]}</text>')
    out.append(f'<circle class="lamp" cx="{xs[1] + hw / 2 - 9}" cy="{gl + 11}" r="5"/>')
    out.append("</svg>")
    return "\n".join(out), row


def seq(FONT, BUTTON, BP, switch_css):
    n = len(STEPS)
    wide, rw = svg("wide", 720, [90, 270, 450, 630], 34, 34, 14, 15, 150, False, "sqa")
    narrow, rn = svg("narrow", 360, [45, 135, 225, 315], 40, 31, 13, 13, 82, True, "sqb")
    phase_css = "\n".join(
        f".sq .num.g-{key}{{background:{light};border-color:{border};color:{text}}}\n"
        f".sq .t-{key}{{color:{text}}}.sq .tag.t-{key}{{background:{light};border:1px solid {border}}}\n"
        f".sq .n-{key} rect{{fill:{light};stroke:{strong}}}.sq .n-{key} text{{fill:{text};font-weight:600}}"
        for key, _, light, border, strong, text, _ in PHASES)
    css = [f""".sq{{font-family:{FONT};color:#1f2937;max-width:720px;margin:0 auto}}
.sq input{{position:absolute;opacity:0;pointer-events:none}}
.sq .nav{{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 6px;align-items:center;justify-content:center}}
.sq .nav label,.sq .nav .dis{{{BUTTON}}}
.sq .pn{{display:none !important;padding:0 14px;min-height:46px !important;font-size:17px;font-weight:600;order:0;white-space:nowrap;flex:1 1 0}}
.sq .pn.nx{{order:2}}
.sq .pn.dis{{color:#cbd5e1;border-color:#e5e7eb;cursor:default}}
.sq .nums{{order:3;flex-basis:100%;display:flex;gap:3px}}
.sq .num{{flex:1 1 0;min-width:0;min-height:30px !important;font-size:12.5px;padding:0;border-radius:7px !important}}
.sq .num.gs{{margin-left:10px}}
.sq .cnt{{order:1;font-size:16px;font-weight:600;min-width:80px;text-align:center;line-height:1.2}}
.sq .cnt small{{display:none;font-size:11px;font-weight:700}}
.sq .cnt span{{display:none}}
.sq svg{{width:100%;height:auto}}
.sq .wide{{--r:{rw}px}}.sq .narrow{{--r:{rn}px}}
.sq text{{fill:#1f2937}}
.sq .grp{{fill:#f8fafc;stroke:#cbd5e1}}
.sq .hbg{{fill:#fff}}
.sq .grpf{{fill:#f8fafc}}
.sq .gt{{font-size:12px;font-weight:600;fill:#475569}}
.sq .hd{{fill:#fff;stroke:#94a3b8}}
.sq .ll{{stroke:#cbd5e1;stroke-dasharray:3 4}}
.sq .rows{{transition:transform .45s ease}}
.sq .m{{opacity:0;transition:opacity .3s}}
.sq .m path{{fill:none;stroke:#64748b;stroke-width:1.5}}
.sq .m.auto path{{stroke-dasharray:5 4}}
.sq .m text{{fill:#475569}}
.sq .note rect{{fill:#fef9c3;stroke:#eab308}}
.sq .note text{{fill:#713f12}}
@keyframes sq-draw{{from{{stroke-dashoffset:400}}to{{stroke-dashoffset:0}}}}
.sq .lamp{{fill:#e5e7eb;stroke:#94a3b8}}
.sq .cap{{font-size:15px;margin-top:4px;padding:8px 12px 8px 10px;border-radius:8px;background:#f8fafc;border:1px solid #e2e8f0;border-left:5px solid #cbd5e1;line-height:1.55;min-height:3.1em;box-sizing:content-box;transition:border-color .3s}}
.sq .tag{{display:inline-block;font-size:12px;font-weight:700;padding:1px 8px;border-radius:999px;margin-right:6px;vertical-align:1px}}
.sq .cap span{{display:none}}
.sq .lg{{font-size:12.5px;color:#64748b;margin-top:4px}}
{phase_css}
{switch_css("sq")}
@media (max-width:{BP - 1}px){{
.sq .nums{{display:none}}
.sq .cap{{font-size:14.5px;min-height:4.65em}}
.sq .cnt small{{display:block}}
.sq .cap .tag{{display:none}}
}}"""]
    for k in range(1, n + 1):
        on = f".sq:has(#sq{k}:checked)"
        past = ",".join(f".m{i}" for i in range(1, k))
        if past:
            css.append(f"{on} :is({past}){{opacity:.45}}")
        css.append(f"{on} .m{k}{{opacity:1}}")
        css.append(f"{on} .m{k} path{{stroke:#2563eb;stroke-width:2.2}}")
        css.append(f"{on} .m{k}.auto path{{stroke:#f59e0b}}")
        css.append(f"{on} .m{k}:not(.note) text{{fill:#1d4ed8;font-weight:600}}")
        css.append(f"{on} .m{k}.auto text{{fill:#b45309}}")
        css.append(f"{on} .m{k}:not(.auto) path{{stroke-dasharray:400;animation:sq-draw .7s ease-out}}")
        off = last_row(k) - (WIN - 2)
        if off > 0:
            css.append(f"{on} .rows{{transform:translateY(calc(var(--r) * -{off}))}}")
        strong = phase(k)[4]
        css.append(f"{on} label.num[for=sq{k}]{{background:{strong};color:#fff;border-color:{strong}}}")
        css.append(f"{on} .cap{{border-left-color:{strong}}}")
        css.append(f"{on} .c{k},{on} .n{k}{{display:inline}}")
        css.append(f"{on} .pv{k},{on} .nx{k}{{display:flex !important}}")
    mic = ",".join(f".sq:has(#sq{k}:checked) .lamp" for k in MIC_ON)
    css.append(f"{mic}{{fill:#ef4444;stroke:#b91c1c}}")

    radios = "".join(f'<input type="radio" name="sq" id="sq{k}"{" checked" if k == 1 else ""}>' for k in range(1, n + 1))
    nav = ['<div class="nav">', '<span class="pn dis pv1">← 前</span>']
    nav += [f'<label class="pn pv{k + 1}" for="sq{k}">← 前</label>' for k in range(1, n)]
    def first_of_group(k):
        return k > 1 and phase(k) is not phase(k - 1)
    nav.append('<div class="nums">' + "".join(
        f'<label class="num g-{phase(k)[0]}{" gs" if first_of_group(k) else ""}" for="sq{k}">{k}</label>' for k in range(1, n + 1)) + '</div>')
    nav.append('<div class="cnt">' + "".join(
        f'<span class="n{k}">{k} / {n}<small class="t-{phase(k)[0]}">{phase(k)[1]}</small></span>' for k in range(1, n + 1)) + "</div>")
    nav += [f'<label class="pn nx nx{k - 1}" for="sq{k}">次 →</label>' for k in range(2, n + 1)]
    nav.append(f'<span class="pn nx dis nx{n}">次 →</span>')
    nav.append("</div>")
    caps = "".join(f'<span class="c{k}"><b class="tag t-{phase(k)[0]}">{phase(k)[1]}</b>{k}. {cap}</span>'
                   for k, (_, cap) in enumerate(STEPS, 1))
    return ("<style>\n" + "\n".join(css) + "\n</style>\n"
            + '<div class="sq">' + radios + "\n" + "\n".join(nav) + "\n" + wide + "\n" + narrow
            + f'\n<div class="cap">{caps}</div>'
            + '\n<div class="lg">実線: 人の操作と音声 / 点線: 自動で動く部分</div>\n</div>')
