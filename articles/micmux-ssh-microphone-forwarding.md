---
title: "ssh 先の Claude Code に手元のマイクで音声入力する話"
emoji: "🎙️"
type: "tech" # tech: 技術記事 / idea: アイデア
topics: ["ssh", "claudecode", "voice", "音声認識", "rust"]
published: true
published_at: 2026-12-01 07:30
---

## こんな使い方をしている人向けです
- リモート開発サーバーに Claude Code を常駐させ、手元の端末から ssh 接続する方
- Claude アプリからでなく、ターミナルから使用することが中心の方
- 手元の端末のマイクから、ssh 先マシンで音声入力を使用したい方

## Claude アプリで良くないですか？ → 9割くらいそうかも...
remote control を使用すれば Claude アプリから音声入力できます。

ですが最初に `claude` コマンドをリポジトリ中で打つときにはターミナル + ssh からですし、ちょっとしたコマンドを手動で実行したかったりします。

そこで Claude アプリとターミナルを行き来しなくても済むようにしたい、という計画を立てています。今回は音声入力を ssh 越しの Claude Code でも行えるように工夫してみました。


## 作ったもの
普段の ssh 接続をする際に、`.ssh/config` に追記した設定で音声入力関連の処理を起動する、軽量な仕組みを作りました。
@[card](https://github.com/Daiius/micmux#readme)


### おおよその仕組み
特に次の点に注意しています...
- デバイスのマイクを必要なタイミングでだけ On にする
- フットプリントやパフォーマンスへの影響を最小化する
- 様々なターミナルエミュレーターや tmux といった環境でも動作する

「Space を押す」「Space を離す」で、録音が始まるまで・終わるまでの流れを順に再生します。armed を切ると、録音要求を断る様子も見られます。

```html-embed
<style>
.mm{font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;color:#1f2937;max-width:720px;margin:0 auto}
.mm input{position:absolute;opacity:0;pointer-events:none}
.mm .ctl{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:0 0 8px}
.mm .ctl label{display:flex;align-items:center;justify-content:center;min-height:42px;border:1.5px solid #cbd5e1;border-radius:10px;background:#fff;cursor:pointer;user-select:none;-webkit-tap-highlight-color:transparent;gap:10px;padding:6px 10px;font-size:15px;font-weight:600;line-height:1.25;text-align:left}
.mm .ctl small{display:block;font-size:11.5px;font-weight:400;color:#64748b}
.mm .sp-release{display:none !important}
.mm:has(#mm-sp1:checked) .sp-press{display:none !important}
.mm:has(#mm-sp1:checked) .sp-release{display:flex !important}
.mm .cap{flex:none;display:flex;align-items:center;justify-content:center;width:84px;height:30px;border-radius:7px;
background:linear-gradient(#fff,#eef2f7);border:1px solid #94a3b8;box-shadow:0 4px 0 #94a3b8,0 5px 6px rgba(15,23,42,.15);
font-size:12px;font-weight:600;letter-spacing:.04em;color:#475569;transform:translateY(-2px)}
.mm .sp-press:active .cap,.mm .sp-release .cap{transform:translateY(2px);box-shadow:0 0 0 #94a3b8,0 1px 2px rgba(15,23,42,.2);
background:linear-gradient(#dbeafe,#bfdbfe);border-color:#2563eb;color:#1d4ed8}
@keyframes mm-capdn{from{transform:translateY(-2px);box-shadow:0 4px 0 #94a3b8,0 5px 6px rgba(15,23,42,.15)}}
@keyframes mm-capup{from{transform:translateY(2px);box-shadow:0 0 0 #94a3b8;background:#bfdbfe;border-color:#2563eb}}
.mm:has(#mm-sp1:checked) .sp-release .cap{animation:mm-capdn .12s ease-out}
.mm:has(#mm-sp2:checked) .sp-press .cap{animation:mm-capup .18s ease-out}
.mm .sw{flex:none;position:relative;width:38px;height:22px;border-radius:11px;background:#cbd5e1;transition:background .2s}
.mm .sw::after{content:"";position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;background:#fff;transition:transform .2s}
.mm:has(#mm-armed:checked) label[for=mm-armed],.mm .sp-release{border-color:#2563eb;background:#eff6ff}
.mm:has(#mm-armed:checked) label[for=mm-armed] .sw{background:#2563eb}
.mm:has(#mm-armed:checked) label[for=mm-armed] .sw::after{transform:translateX(16px)}
.mm svg{width:100%;height:auto}
.mm .bx{fill:#f8fafc;stroke:#cbd5e1}
.mm .pipe{fill:#eef2ff;stroke:#a5b4fc;stroke-dasharray:6 4}
.mm .node{fill:#fff;stroke:#94a3b8}
.mm text{font-size:13px;fill:#1f2937}
.mm .small{font-size:11px;fill:#64748b}
.mm .title{font-size:12px;fill:#475569;font-weight:600}
.mm .lane{stroke:#cbd5e1;stroke-width:2}
.mm .blue{stroke:#2563eb;stroke-width:2;opacity:0}
.mm .key,.mm .det,.mm .sig,.mm .dot,.mm .vdot,.mm .lampr,.mm .deny{opacity:0}
.mm .key{fill:#64748b}
.mm .dot,.mm .vdot{fill:#2563eb}
.mm .sig circle,.mm .det{fill:#f59e0b}
.mm .sig text{font-size:10px;font-weight:700;fill:#b45309}
.mm .deny{fill:#dc2626;font-size:12px;font-weight:700}
.mm .mic path,.mm .mic line{fill:none;stroke-width:1.6;stroke-linecap:round}
.mm .lamp rect{fill:#e5e7eb;stroke:#94a3b8}.mm .lamp path,.mm .lamp line{stroke:#94a3b8}
.mm .micon rect{fill:#ef4444;stroke:#b91c1c}.mm .micon path,.mm .micon line{stroke:#b91c1c}
.mm .ring{fill:none;stroke:#ef4444;stroke-width:1.5;transform-box:fill-box;transform-origin:center;animation:mm-ring 1.4s ease-out infinite}
.mm .ring.r2{animation-delay:.7s}
@keyframes mm-ring{from{transform:scale(.6);opacity:.8}to{transform:scale(1.8);opacity:0}}
.mm .ifarmed,.mm .ifdis{opacity:0;transition:opacity .2s}
.mm:has(#mm-armed:checked) .ifarmed,.mm:not(:has(#mm-armed:checked)) .ifdis{opacity:1}
.mm .wide{--d:350px;--v:30px}.mm .narrow{--d:150px;--v:22px}
@keyframes mm-r{from{transform:translateX(0)}to{transform:translateX(var(--d))}}
@keyframes mm-r2{from{transform:translateX(0)}to{transform:translateX(var(--d))}}
@keyframes mm-l{from{transform:translateX(0)}to{transform:translateX(calc(var(--d) * -1))}}
@keyframes mm-dn{from{transform:translateY(0)}to{transform:translateY(var(--v))}}
@keyframes mm-dn2{from{transform:translateY(0)}to{transform:translateY(var(--v))}}
@keyframes mm-up{from{transform:translateY(0)}to{transform:translateY(calc(var(--v) * -1))}}
@keyframes mm-on{to{opacity:1}}
@keyframes mm-vis{from,to{opacity:1}}
@keyframes mm-vis2{from,to{opacity:1}}
@keyframes mm-hl{from,to{stroke:#f59e0b;stroke-width:2}}
@keyframes mm-hl2{from,to{stroke:#f59e0b;stroke-width:2}}
@keyframes mm-lane-o{from,to{stroke:#f59e0b}}
@keyframes mm-lane-o2{from,to{stroke:#f59e0b}}
/* 押した: キー入力 → 検出 → START → マイク ON → 音声（connect → bridge → Claude Code） */
.mm:has(#mm-sp1:checked) .key{animation:mm-r 0.4s linear,mm-vis 0.4s linear}
.mm:has(#mm-sp1:checked) .app{animation:mm-hl .01s 0.4s forwards}
.mm:has(#mm-sp1:checked) .det{animation:mm-dn 0.30s linear 0.4s,mm-vis 0.30s linear 0.4s}
.mm:has(#mm-sp1:checked) .brid{animation:mm-hl .01s 0.7s forwards}
.mm:has(#mm-sp1:checked) .sig-start{animation:mm-l 0.40s linear 0.75s,mm-vis 0.40s linear 0.75s}
.mm:has(#mm-sp1:checked) .lane-ctl{animation:mm-lane-o .01s 0.75s forwards}
.mm:has(#mm-sp1:checked) .lampr,.mm:has(#mm-sp1:checked) .deny{animation:mm-on .01s 1.15s forwards}
.mm:has(#mm-sp1:checked) .blue-h{animation:mm-on .01s 1.2s forwards}
.mm:has(#mm-sp1:checked) .dot{animation:mm-on .01s 1.2s forwards,mm-r 0.7s linear 1.2s infinite}
.mm:has(#mm-sp1:checked) .dot.d2{animation-delay:1.43s,1.43s}
.mm:has(#mm-sp1:checked) .dot.d3{animation-delay:1.67s,1.67s}
.mm:has(#mm-sp1:checked) .blue-v{animation:mm-on .01s 1.90s forwards}
.mm:has(#mm-sp1:checked) .vdot{animation:mm-on .01s 1.90s forwards,mm-up 0.45s linear 1.90s infinite}
.mm:has(#mm-sp1:checked) .vdot.d2{animation-delay:2.05s,2.05s}
.mm:has(#mm-sp1:checked) .vdot.d3{animation-delay:2.20s,2.20s}
/* 離した: キー入力 → Claude Code が録音を終える（ここで bridge → Claude Code は止まる）→ 検出 → STOP → マイク OFF。
   STOP が届くまでは手元のマイクと音声が残る（backwards で開始前に from を当てる） */
.mm:has(#mm-sp2:checked) .key{animation:mm-r2 0.4s linear,mm-vis2 0.4s linear}
.mm:has(#mm-sp2:checked) .app{animation:mm-hl2 0.4s}
.mm:has(#mm-sp2:checked) .det{animation:mm-dn2 0.30s linear 0.4s,mm-vis2 0.30s linear 0.4s}
.mm:has(#mm-sp2:checked) .brid{animation:mm-hl2 1.00s 0.7s}
.mm:has(#mm-sp2:checked) .sig-stop{animation:mm-l 0.40s linear 1.3s,mm-vis 0.40s linear 1.3s}
.mm:has(#mm-sp2:checked) .lane-ctl{animation:mm-lane-o2 0.40s 1.3s}
.mm:has(#mm-sp2:checked) .lampr,.mm:has(#mm-sp2:checked) .blue-h{animation:mm-vis2 .01s 1.7s backwards}
.mm:has(#mm-sp2:checked) .dot{animation:mm-vis2 .01s 1.7s backwards,mm-r 0.7s linear infinite}
.mm:has(#mm-sp2:checked) .dot.d2{animation-delay:1.7s,0.23s}
.mm:has(#mm-sp2:checked) .dot.d3{animation-delay:1.7s,0.47s}
.mm:has(#mm-sp2:checked) .blue-v{animation:mm-vis2 .01s 0.4s backwards}
.mm:has(#mm-sp2:checked) .vdot{animation:mm-vis2 .01s 0.4s backwards,mm-up 0.45s linear infinite}
.mm:has(#mm-sp2:checked) .vdot.d2{animation-delay:0.4s,0.15s}
.mm:has(#mm-sp2:checked) .vdot.d3{animation-delay:0.4s,0.30s}
/* 説明: ①②③ を順に足していく */
.mm .status{font-size:13.5px;margin-top:6px;padding:8px 10px;border-radius:8px;background:#f1f5f9;line-height:1.5;min-height:4.5em}
.mm .ph{display:none}
.mm:not(:has(#mm-sp1:checked)):not(:has(#mm-sp2:checked)) .ph-idle{display:block}
.mm:has(#mm-sp1:checked) .ph-on,.mm:has(#mm-sp2:checked) .ph-off{display:block;opacity:0;animation:mm-on .3s forwards}
.mm:has(#mm-sp1:checked) .ph2{animation-delay:0.75s}
.mm:has(#mm-sp2:checked) .ph2{animation-delay:1.3s}
.mm:has(#mm-sp1:checked) .ph3{animation-delay:1.15s}
.mm:has(#mm-sp2:checked) .ph3{animation-delay:1.7s}
.mm .ph-a,.mm .ph-d{display:none !important}
.mm:has(#mm-armed:checked) .ph-a,.mm:not(:has(#mm-armed:checked)) .ph-d{display:inline !important}
.mm .wide{display:block}.mm .narrow{display:none}
@media (max-width:679px){.mm .wide{display:none}.mm .narrow{display:block}}
@media (max-width:679px){.mm .status{min-height:7.5em}.mm .cap{width:62px}.mm .ctl label{gap:8px}}
</style>
<div class="mm">
<input type="checkbox" id="mm-armed" checked><input type="radio" name="mm-sp" id="mm-sp0" checked><input type="radio" name="mm-sp" id="mm-sp1"><input type="radio" name="mm-sp" id="mm-sp2">
<div class="ctl">
<label for="mm-armed"><span class="sw"></span><span>armed<small>録音を許可</small></span></label>
<label class="sp-press" for="mm-sp1"><span class="cap">Space</span><span>を押す<small>録音を始める</small></span></label>
<label class="sp-release" for="mm-sp2"><span class="cap">Space</span><span>を離す<small>録音を終える</small></span></label>
</div>
<svg class="wide" viewBox="0 0 720 236" role="img" aria-label="micmux の通信の流れ">
<rect class="bx" x="8" y="8" width="190" height="220" rx="10"/>
<rect class="bx" x="522" y="8" width="190" height="220" rx="10"/>
<rect class="pipe" x="210" y="40" width="300" height="180" rx="14"/>
<text class="title" x="20" y="28">接続元 (macOS/Linux)</text><text class="title" x="534" y="28">接続先 (Linux)</text>
<text class="title" x="360" y="32" text-anchor="middle">Match exec でいつもの ssh と同時に接続</text>
<line class="lane" x1="178" y1="72" x2="542" y2="72"/>
<text class="small" x="360.0" y="64" text-anchor="middle">通常の接続（キー入力・画面）</text>
<circle class="key" cx="186" cy="72" r="4"/>
<line class="lane" x1="178" y1="140" x2="542" y2="140"/><text class="small" x="360.0" y="132" text-anchor="middle">音声 →</text>
<line class="lane lane-ctl" x1="178" y1="160" x2="542" y2="160" stroke-dasharray="4 4"/>
<text class="small" x="360.0" y="180" text-anchor="middle">← 録音要求（START / STOP）</text>
<line class="lane" x1="600" y1="92" x2="600" y2="130" stroke-dasharray="3 3"/>
<line class="lane" x1="634" y1="92" x2="634" y2="130"/>
<text class="small" x="595" y="115.0" text-anchor="end">検出</text><text class="small" x="639" y="115.0">音声</text>
<g class="ifarmed">
<line class="blue blue-h" x1="178" y1="140" x2="542" y2="140"/>
<line class="blue blue-v" x1="634" y1="92" x2="634" y2="130"/>
<circle class="dot" cx="186" cy="140" r="5"/>
<circle class="dot d2" cx="186" cy="140" r="5"/>
<circle class="dot d3" cx="186" cy="140" r="5"/>
<circle class="vdot" cx="634" cy="126" r="4"/>
<circle class="vdot d2" cx="634" cy="126" r="4"/>
<circle class="vdot d3" cx="634" cy="126" r="4"/>
</g>
<g class="sig sig-start"><circle cx="536" cy="160" r="5"/><text x="536" y="152" text-anchor="middle">START</text></g>
<g class="sig sig-stop"><circle cx="536" cy="160" r="5"/><text x="536" y="152" text-anchor="middle">STOP</text></g>
<circle class="det" cx="600" cy="96" r="4.5"/>
<rect class="node" x="28" y="52" width="150" height="40" rx="6"/><text x="103.0" y="76.5" text-anchor="middle">ターミナル</text>
<rect class="node" x="28" y="130" width="150" height="40" rx="6"/><text x="103.0" y="154.5" text-anchor="middle">micmux connect</text>
<rect class="node app" x="542" y="52" width="150" height="40" rx="6"/><text x="617.0" y="76.5" text-anchor="middle">tmux / Claude Code</text>
<rect class="node brid" x="542" y="130" width="150" height="40" rx="6"/><text x="617.0" y="154.5" text-anchor="middle">micmux bridge</text>
<g class="mic lamp" transform="translate(48 206) scale(1)"><rect x="-4" y="-10" width="8" height="13" rx="4"/><path d="M-7.5 -1.5a7.5 7.5 0 0 0 15 0"/><line x1="0" y1="6" x2="0" y2="9.5"/><line x1="-4" y1="9.5" x2="4" y2="9.5"/></g><g class="ifarmed"><g class="lampr"><circle class="ring" cx="48" cy="206" r="11"/><circle class="ring r2" cx="48" cy="206" r="11"/><g class="mic micon" transform="translate(48 206) scale(1)"><rect x="-4" y="-10" width="8" height="13" rx="4"/><path d="M-7.5 -1.5a7.5 7.5 0 0 0 15 0"/><line x1="0" y1="6" x2="0" y2="9.5"/><line x1="-4" y1="9.5" x2="4" y2="9.5"/></g></g></g><text class="small" x="72" y="210">手元のマイク</text>
<g class="ifdis"><text class="deny" x="103" y="190" text-anchor="middle">✕ 拒否（disarmed）</text></g>
</svg>
<svg class="narrow" viewBox="0 0 360 262" role="img" aria-label="micmux の通信の流れ">
<rect class="bx" x="2" y="4" width="104" height="222" rx="8"/>
<rect class="bx" x="254" y="4" width="104" height="222" rx="8"/>
<rect class="pipe" x="114" y="40" width="132" height="174" rx="12"/>
<text class="title" x="54" y="20" text-anchor="middle">接続元</text><text class="small" x="54" y="34" text-anchor="middle">macOS/Linux</text>
<text class="title" x="306" y="20" text-anchor="middle">接続先</text><text class="small" x="306" y="34" text-anchor="middle">Linux</text>
<text class="small" x="180" y="248" text-anchor="middle">3 本とも、Match exec でいつもの ssh と同時に接続</text>
<line class="lane" x1="99" y1="60" x2="261" y2="60"/>
<text class="small" x="180.0" y="52" text-anchor="middle">通常の接続</text>
<circle class="key" cx="107" cy="60" r="4"/>
<line class="lane" x1="99" y1="130" x2="261" y2="130"/><text class="small" x="180.0" y="122" text-anchor="middle">音声 →</text>
<line class="lane lane-ctl" x1="99" y1="150" x2="261" y2="150" stroke-dasharray="4 4"/>
<text class="small" x="180.0" y="170" text-anchor="middle">← 録音要求</text>
<line class="lane" x1="291" y1="88" x2="291" y2="118" stroke-dasharray="3 3"/>
<line class="lane" x1="321" y1="88" x2="321" y2="118"/>
<text class="small" x="286" y="107.0" text-anchor="end">検出</text><text class="small" x="326" y="107.0">音声</text>
<g class="ifarmed">
<line class="blue blue-h" x1="99" y1="130" x2="261" y2="130"/>
<line class="blue blue-v" x1="321" y1="88" x2="321" y2="118"/>
<circle class="dot" cx="107" cy="130" r="5"/>
<circle class="dot d2" cx="107" cy="130" r="5"/>
<circle class="dot d3" cx="107" cy="130" r="5"/>
<circle class="vdot" cx="321" cy="114" r="4"/>
<circle class="vdot d2" cx="321" cy="114" r="4"/>
<circle class="vdot d3" cx="321" cy="114" r="4"/>
</g>
<g class="sig sig-start"><circle cx="255" cy="150" r="5"/><text x="255" y="142" text-anchor="middle">START</text></g>
<g class="sig sig-stop"><circle cx="255" cy="150" r="5"/><text x="255" y="142" text-anchor="middle">STOP</text></g>
<circle class="det" cx="291" cy="92" r="4.5"/>
<rect class="node" x="9" y="44" width="90" height="32" rx="6"/><text x="54.0" y="64.5" text-anchor="middle">ターミナル</text>
<rect class="node" x="9" y="118" width="90" height="44" rx="6"/><text x="54.0" y="137.0" text-anchor="middle">micmux</text><text x="54.0" y="154.0" text-anchor="middle">connect</text>
<rect class="node app" x="261" y="44" width="90" height="44" rx="6"/><text x="306.0" y="63.0" text-anchor="middle">tmux /</text><text x="306.0" y="80.0" text-anchor="middle" style="font-size:12px">Claude Code</text>
<rect class="node brid" x="261" y="118" width="90" height="44" rx="6"/><text x="306.0" y="137.0" text-anchor="middle">micmux</text><text x="306.0" y="154.0" text-anchor="middle">bridge</text>
<g class="mic lamp" transform="translate(22 198) scale(0.9)"><rect x="-4" y="-10" width="8" height="13" rx="4"/><path d="M-7.5 -1.5a7.5 7.5 0 0 0 15 0"/><line x1="0" y1="6" x2="0" y2="9.5"/><line x1="-4" y1="9.5" x2="4" y2="9.5"/></g><g class="ifarmed"><g class="lampr"><circle class="ring" cx="22" cy="198" r="10"/><circle class="ring r2" cx="22" cy="198" r="10"/><g class="mic micon" transform="translate(22 198) scale(0.9)"><rect x="-4" y="-10" width="8" height="13" rx="4"/><path d="M-7.5 -1.5a7.5 7.5 0 0 0 15 0"/><line x1="0" y1="6" x2="0" y2="9.5"/><line x1="-4" y1="9.5" x2="4" y2="9.5"/></g></g></g><text class="small" x="42" y="202">マイク</text>
<g class="ifdis"><text class="deny" x="54" y="180" text-anchor="middle">✕ 拒否</text></g>
</svg>
<div class="status">
<span class="ph ph-idle">Space を押すと、録音が始まるまでの流れを順に再生します。録音中に armed を切り替えることもできます。</span>
<span class="ph ph-on ph1">① Space が届き、Claude Code が仮想マイクを開く。bridge が気づく</span>
<span class="ph ph-on ph2">② bridge が START を手元へ送る</span>
<span class="ph ph-on ph3"><span class="ph-a">③ 手元のマイクが開き、音声が bridge を経て Claude Code へ届く（実際は START から約 0.1 秒でマイクが開く）</span><span class="ph-d">③ disarmed なので断る（armed にすると、その場でマイクが開く）</span></span>
<span class="ph ph-off ph1">① Space を離すと Claude Code が録音を終える。bridge が気づく</span>
<span class="ph ph-off ph2">② 300 ms 待って、STOP を手元へ送る</span>
<span class="ph ph-off ph3"><span class="ph-a">③ 手元のマイクが閉じ、待機中に戻る</span><span class="ph-d">③ 待機中に戻る（マイクは閉じたまま）</span></span>
</div>
</div>
```

:::details 図が表示されない場合（mermaid 版）

```mermaid
flowchart TD
  subgraph local["接続元 (macOS/Linux)"]
    mic(["マイク"]) --> connect["micmux connect"]
    connect -.->|接続先の<br>音声入力時だけ使用| mic
  end
  subgraph ssh["Match exec でいつもの ssh と同時に接続"]
    voice["音声 ↓"]
    control["↑ マイクの On/Off"]
  end
  subgraph remote["接続先 (Linux)"]
    app["Claude Code"]
    bridge["micmux bridge"] --> vmic(["仮想マイク"])
    app -.->|音声入力開始/終了を検出| bridge
  end
  connect --- voice --- bridge
  connect -.- control -.- bridge 
  vmic --> app
```

:::

### シーケンス図

番号か「次 →」で、1 ステップずつ進められます。

```html-embed
<style>
.sq{font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;color:#1f2937;max-width:720px;margin:0 auto}
.sq input{position:absolute;opacity:0;pointer-events:none}
.sq .nav{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 6px;align-items:center;justify-content:center}
.sq .nav label,.sq .nav .dis{display:flex;align-items:center;justify-content:center;min-height:42px;border:1.5px solid #cbd5e1;border-radius:10px;background:#fff;cursor:pointer;user-select:none;-webkit-tap-highlight-color:transparent}
.sq .pn{display:none !important;padding:0 14px;min-height:46px !important;font-size:17px;font-weight:600;order:0;white-space:nowrap;flex:1 1 0}
.sq .pn.nx{order:2}
.sq .pn.dis{color:#cbd5e1;border-color:#e5e7eb;cursor:default}
.sq .nums{order:3;flex-basis:100%;display:flex;gap:3px}
.sq .num{flex:1 1 0;min-width:0;min-height:30px !important;font-size:12.5px;padding:0;border-radius:7px !important}
.sq .num.gs{margin-left:10px}
.sq .cnt{order:1;font-size:16px;font-weight:600;min-width:80px;text-align:center;line-height:1.2}
.sq .cnt small{display:none;font-size:11px;font-weight:700}
.sq .cnt span{display:none}
.sq svg{width:100%;height:auto}
.sq .wide{--r:34px}.sq .narrow{--r:31px}
.sq text{fill:#1f2937}
.sq .grp{fill:#f8fafc;stroke:#cbd5e1}
.sq .hbg{fill:#fff}
.sq .grpf{fill:#f8fafc}
.sq .gt{font-size:12px;font-weight:600;fill:#475569}
.sq .hd{fill:#fff;stroke:#94a3b8}
.sq .ll{stroke:#cbd5e1;stroke-dasharray:3 4}
.sq .rows{transition:transform .45s ease}
.sq .m{opacity:0;transition:opacity .3s}
.sq .m path{fill:none;stroke:#64748b;stroke-width:1.5}
.sq .m.auto path{stroke-dasharray:5 4}
.sq .m text{fill:#475569}
.sq .note rect{fill:#fef9c3;stroke:#eab308}
.sq .note text{fill:#713f12}
@keyframes sq-draw{from{stroke-dashoffset:400}to{stroke-dashoffset:0}}
.sq .lamp{fill:#e5e7eb;stroke:#94a3b8}
.sq .cap{font-size:15px;margin-top:4px;padding:8px 12px 8px 10px;border-radius:8px;background:#f8fafc;border:1px solid #e2e8f0;border-left:5px solid #cbd5e1;line-height:1.55;min-height:3.1em;box-sizing:content-box;transition:border-color .3s}
.sq .tag{display:inline-block;font-size:12px;font-weight:700;padding:1px 8px;border-radius:999px;margin-right:6px;vertical-align:1px}
.sq .cap span{display:none}
.sq .lg{font-size:12.5px;color:#64748b;margin-top:4px}
.sq .num.g-conn{background:#f1f5f9;border-color:#cbd5e1;color:#334155}
.sq .t-conn{color:#334155}.sq .tag.t-conn{background:#f1f5f9;border:1px solid #cbd5e1}
.sq .n-conn rect{fill:#f1f5f9;stroke:#475569}.sq .n-conn text{fill:#334155;font-weight:600}
.sq .num.g-start{background:#ecfdf5;border-color:#a7f3d0;color:#065f46}
.sq .t-start{color:#065f46}.sq .tag.t-start{background:#ecfdf5;border:1px solid #a7f3d0}
.sq .n-start rect{fill:#ecfdf5;stroke:#059669}.sq .n-start text{fill:#065f46;font-weight:600}
.sq .num.g-end{background:#f5f3ff;border-color:#ddd6fe;color:#5b21b6}
.sq .t-end{color:#5b21b6}.sq .tag.t-end{background:#f5f3ff;border:1px solid #ddd6fe}
.sq .n-end rect{fill:#f5f3ff;stroke:#7c3aed}.sq .n-end text{fill:#5b21b6;font-weight:600}
.sq .wide{display:block}.sq .narrow{display:none}
@media (max-width:679px){.sq .wide{display:none}.sq .narrow{display:block}}
@media (max-width:679px){
.sq .nums{display:none}
.sq .cap{font-size:14.5px;min-height:4.65em}
.sq .cnt small{display:block}
.sq .cap .tag{display:none}
}
.sq:has(#sq1:checked) .m1{opacity:1}
.sq:has(#sq1:checked) .m1 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq1:checked) .m1.auto path{stroke:#f59e0b}
.sq:has(#sq1:checked) .m1:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq1:checked) .m1.auto text{fill:#b45309}
.sq:has(#sq1:checked) .m1:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq1:checked) label.num[for=sq1]{background:#475569;color:#fff;border-color:#475569}
.sq:has(#sq1:checked) .cap{border-left-color:#475569}
.sq:has(#sq1:checked) .c1,.sq:has(#sq1:checked) .n1{display:inline}
.sq:has(#sq1:checked) .pv1,.sq:has(#sq1:checked) .nx1{display:flex !important}
.sq:has(#sq2:checked) :is(.m1){opacity:.45}
.sq:has(#sq2:checked) .m2{opacity:1}
.sq:has(#sq2:checked) .m2 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq2:checked) .m2.auto path{stroke:#f59e0b}
.sq:has(#sq2:checked) .m2:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq2:checked) .m2.auto text{fill:#b45309}
.sq:has(#sq2:checked) .m2:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq2:checked) label.num[for=sq2]{background:#475569;color:#fff;border-color:#475569}
.sq:has(#sq2:checked) .cap{border-left-color:#475569}
.sq:has(#sq2:checked) .c2,.sq:has(#sq2:checked) .n2{display:inline}
.sq:has(#sq2:checked) .pv2,.sq:has(#sq2:checked) .nx2{display:flex !important}
.sq:has(#sq3:checked) :is(.m1,.m2){opacity:.45}
.sq:has(#sq3:checked) .m3{opacity:1}
.sq:has(#sq3:checked) .m3 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq3:checked) .m3.auto path{stroke:#f59e0b}
.sq:has(#sq3:checked) .m3:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq3:checked) .m3.auto text{fill:#b45309}
.sq:has(#sq3:checked) .m3:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq3:checked) label.num[for=sq3]{background:#059669;color:#fff;border-color:#059669}
.sq:has(#sq3:checked) .cap{border-left-color:#059669}
.sq:has(#sq3:checked) .c3,.sq:has(#sq3:checked) .n3{display:inline}
.sq:has(#sq3:checked) .pv3,.sq:has(#sq3:checked) .nx3{display:flex !important}
.sq:has(#sq4:checked) :is(.m1,.m2,.m3){opacity:.45}
.sq:has(#sq4:checked) .m4{opacity:1}
.sq:has(#sq4:checked) .m4 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq4:checked) .m4.auto path{stroke:#f59e0b}
.sq:has(#sq4:checked) .m4:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq4:checked) .m4.auto text{fill:#b45309}
.sq:has(#sq4:checked) .m4:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq4:checked) label.num[for=sq4]{background:#059669;color:#fff;border-color:#059669}
.sq:has(#sq4:checked) .cap{border-left-color:#059669}
.sq:has(#sq4:checked) .c4,.sq:has(#sq4:checked) .n4{display:inline}
.sq:has(#sq4:checked) .pv4,.sq:has(#sq4:checked) .nx4{display:flex !important}
.sq:has(#sq5:checked) :is(.m1,.m2,.m3,.m4){opacity:.45}
.sq:has(#sq5:checked) .m5{opacity:1}
.sq:has(#sq5:checked) .m5 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq5:checked) .m5.auto path{stroke:#f59e0b}
.sq:has(#sq5:checked) .m5:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq5:checked) .m5.auto text{fill:#b45309}
.sq:has(#sq5:checked) .m5:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq5:checked) .rows{transform:translateY(calc(var(--r) * -1))}
.sq:has(#sq5:checked) label.num[for=sq5]{background:#059669;color:#fff;border-color:#059669}
.sq:has(#sq5:checked) .cap{border-left-color:#059669}
.sq:has(#sq5:checked) .c5,.sq:has(#sq5:checked) .n5{display:inline}
.sq:has(#sq5:checked) .pv5,.sq:has(#sq5:checked) .nx5{display:flex !important}
.sq:has(#sq6:checked) :is(.m1,.m2,.m3,.m4,.m5){opacity:.45}
.sq:has(#sq6:checked) .m6{opacity:1}
.sq:has(#sq6:checked) .m6 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq6:checked) .m6.auto path{stroke:#f59e0b}
.sq:has(#sq6:checked) .m6:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq6:checked) .m6.auto text{fill:#b45309}
.sq:has(#sq6:checked) .m6:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq6:checked) .rows{transform:translateY(calc(var(--r) * -2))}
.sq:has(#sq6:checked) label.num[for=sq6]{background:#059669;color:#fff;border-color:#059669}
.sq:has(#sq6:checked) .cap{border-left-color:#059669}
.sq:has(#sq6:checked) .c6,.sq:has(#sq6:checked) .n6{display:inline}
.sq:has(#sq6:checked) .pv6,.sq:has(#sq6:checked) .nx6{display:flex !important}
.sq:has(#sq7:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6){opacity:.45}
.sq:has(#sq7:checked) .m7{opacity:1}
.sq:has(#sq7:checked) .m7 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq7:checked) .m7.auto path{stroke:#f59e0b}
.sq:has(#sq7:checked) .m7:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq7:checked) .m7.auto text{fill:#b45309}
.sq:has(#sq7:checked) .m7:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq7:checked) .rows{transform:translateY(calc(var(--r) * -3))}
.sq:has(#sq7:checked) label.num[for=sq7]{background:#059669;color:#fff;border-color:#059669}
.sq:has(#sq7:checked) .cap{border-left-color:#059669}
.sq:has(#sq7:checked) .c7,.sq:has(#sq7:checked) .n7{display:inline}
.sq:has(#sq7:checked) .pv7,.sq:has(#sq7:checked) .nx7{display:flex !important}
.sq:has(#sq8:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7){opacity:.45}
.sq:has(#sq8:checked) .m8{opacity:1}
.sq:has(#sq8:checked) .m8 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq8:checked) .m8.auto path{stroke:#f59e0b}
.sq:has(#sq8:checked) .m8:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq8:checked) .m8.auto text{fill:#b45309}
.sq:has(#sq8:checked) .m8:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq8:checked) .rows{transform:translateY(calc(var(--r) * -5))}
.sq:has(#sq8:checked) label.num[for=sq8]{background:#059669;color:#fff;border-color:#059669}
.sq:has(#sq8:checked) .cap{border-left-color:#059669}
.sq:has(#sq8:checked) .c8,.sq:has(#sq8:checked) .n8{display:inline}
.sq:has(#sq8:checked) .pv8,.sq:has(#sq8:checked) .nx8{display:flex !important}
.sq:has(#sq9:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7,.m8){opacity:.45}
.sq:has(#sq9:checked) .m9{opacity:1}
.sq:has(#sq9:checked) .m9 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq9:checked) .m9.auto path{stroke:#f59e0b}
.sq:has(#sq9:checked) .m9:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq9:checked) .m9.auto text{fill:#b45309}
.sq:has(#sq9:checked) .m9:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq9:checked) .rows{transform:translateY(calc(var(--r) * -6))}
.sq:has(#sq9:checked) label.num[for=sq9]{background:#059669;color:#fff;border-color:#059669}
.sq:has(#sq9:checked) .cap{border-left-color:#059669}
.sq:has(#sq9:checked) .c9,.sq:has(#sq9:checked) .n9{display:inline}
.sq:has(#sq9:checked) .pv9,.sq:has(#sq9:checked) .nx9{display:flex !important}
.sq:has(#sq10:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7,.m8,.m9){opacity:.45}
.sq:has(#sq10:checked) .m10{opacity:1}
.sq:has(#sq10:checked) .m10 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq10:checked) .m10.auto path{stroke:#f59e0b}
.sq:has(#sq10:checked) .m10:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq10:checked) .m10.auto text{fill:#b45309}
.sq:has(#sq10:checked) .m10:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq10:checked) .rows{transform:translateY(calc(var(--r) * -8))}
.sq:has(#sq10:checked) label.num[for=sq10]{background:#059669;color:#fff;border-color:#059669}
.sq:has(#sq10:checked) .cap{border-left-color:#059669}
.sq:has(#sq10:checked) .c10,.sq:has(#sq10:checked) .n10{display:inline}
.sq:has(#sq10:checked) .pv10,.sq:has(#sq10:checked) .nx10{display:flex !important}
.sq:has(#sq11:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7,.m8,.m9,.m10){opacity:.45}
.sq:has(#sq11:checked) .m11{opacity:1}
.sq:has(#sq11:checked) .m11 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq11:checked) .m11.auto path{stroke:#f59e0b}
.sq:has(#sq11:checked) .m11:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq11:checked) .m11.auto text{fill:#b45309}
.sq:has(#sq11:checked) .m11:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq11:checked) .rows{transform:translateY(calc(var(--r) * -10))}
.sq:has(#sq11:checked) label.num[for=sq11]{background:#7c3aed;color:#fff;border-color:#7c3aed}
.sq:has(#sq11:checked) .cap{border-left-color:#7c3aed}
.sq:has(#sq11:checked) .c11,.sq:has(#sq11:checked) .n11{display:inline}
.sq:has(#sq11:checked) .pv11,.sq:has(#sq11:checked) .nx11{display:flex !important}
.sq:has(#sq12:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7,.m8,.m9,.m10,.m11){opacity:.45}
.sq:has(#sq12:checked) .m12{opacity:1}
.sq:has(#sq12:checked) .m12 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq12:checked) .m12.auto path{stroke:#f59e0b}
.sq:has(#sq12:checked) .m12:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq12:checked) .m12.auto text{fill:#b45309}
.sq:has(#sq12:checked) .m12:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq12:checked) .rows{transform:translateY(calc(var(--r) * -11))}
.sq:has(#sq12:checked) label.num[for=sq12]{background:#7c3aed;color:#fff;border-color:#7c3aed}
.sq:has(#sq12:checked) .cap{border-left-color:#7c3aed}
.sq:has(#sq12:checked) .c12,.sq:has(#sq12:checked) .n12{display:inline}
.sq:has(#sq12:checked) .pv12,.sq:has(#sq12:checked) .nx12{display:flex !important}
.sq:has(#sq13:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7,.m8,.m9,.m10,.m11,.m12){opacity:.45}
.sq:has(#sq13:checked) .m13{opacity:1}
.sq:has(#sq13:checked) .m13 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq13:checked) .m13.auto path{stroke:#f59e0b}
.sq:has(#sq13:checked) .m13:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq13:checked) .m13.auto text{fill:#b45309}
.sq:has(#sq13:checked) .m13:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq13:checked) .rows{transform:translateY(calc(var(--r) * -12))}
.sq:has(#sq13:checked) label.num[for=sq13]{background:#7c3aed;color:#fff;border-color:#7c3aed}
.sq:has(#sq13:checked) .cap{border-left-color:#7c3aed}
.sq:has(#sq13:checked) .c13,.sq:has(#sq13:checked) .n13{display:inline}
.sq:has(#sq13:checked) .pv13,.sq:has(#sq13:checked) .nx13{display:flex !important}
.sq:has(#sq14:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7,.m8,.m9,.m10,.m11,.m12,.m13){opacity:.45}
.sq:has(#sq14:checked) .m14{opacity:1}
.sq:has(#sq14:checked) .m14 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq14:checked) .m14.auto path{stroke:#f59e0b}
.sq:has(#sq14:checked) .m14:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq14:checked) .m14.auto text{fill:#b45309}
.sq:has(#sq14:checked) .m14:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq14:checked) .rows{transform:translateY(calc(var(--r) * -13))}
.sq:has(#sq14:checked) label.num[for=sq14]{background:#7c3aed;color:#fff;border-color:#7c3aed}
.sq:has(#sq14:checked) .cap{border-left-color:#7c3aed}
.sq:has(#sq14:checked) .c14,.sq:has(#sq14:checked) .n14{display:inline}
.sq:has(#sq14:checked) .pv14,.sq:has(#sq14:checked) .nx14{display:flex !important}
.sq:has(#sq15:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7,.m8,.m9,.m10,.m11,.m12,.m13,.m14){opacity:.45}
.sq:has(#sq15:checked) .m15{opacity:1}
.sq:has(#sq15:checked) .m15 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq15:checked) .m15.auto path{stroke:#f59e0b}
.sq:has(#sq15:checked) .m15:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq15:checked) .m15.auto text{fill:#b45309}
.sq:has(#sq15:checked) .m15:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq15:checked) .rows{transform:translateY(calc(var(--r) * -14))}
.sq:has(#sq15:checked) label.num[for=sq15]{background:#7c3aed;color:#fff;border-color:#7c3aed}
.sq:has(#sq15:checked) .cap{border-left-color:#7c3aed}
.sq:has(#sq15:checked) .c15,.sq:has(#sq15:checked) .n15{display:inline}
.sq:has(#sq15:checked) .pv15,.sq:has(#sq15:checked) .nx15{display:flex !important}
.sq:has(#sq16:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7,.m8,.m9,.m10,.m11,.m12,.m13,.m14,.m15){opacity:.45}
.sq:has(#sq16:checked) .m16{opacity:1}
.sq:has(#sq16:checked) .m16 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq16:checked) .m16.auto path{stroke:#f59e0b}
.sq:has(#sq16:checked) .m16:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq16:checked) .m16.auto text{fill:#b45309}
.sq:has(#sq16:checked) .m16:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq16:checked) .rows{transform:translateY(calc(var(--r) * -15))}
.sq:has(#sq16:checked) label.num[for=sq16]{background:#475569;color:#fff;border-color:#475569}
.sq:has(#sq16:checked) .cap{border-left-color:#475569}
.sq:has(#sq16:checked) .c16,.sq:has(#sq16:checked) .n16{display:inline}
.sq:has(#sq16:checked) .pv16,.sq:has(#sq16:checked) .nx16{display:flex !important}
.sq:has(#sq17:checked) :is(.m1,.m2,.m3,.m4,.m5,.m6,.m7,.m8,.m9,.m10,.m11,.m12,.m13,.m14,.m15,.m16){opacity:.45}
.sq:has(#sq17:checked) .m17{opacity:1}
.sq:has(#sq17:checked) .m17 path{stroke:#2563eb;stroke-width:2.2}
.sq:has(#sq17:checked) .m17.auto path{stroke:#f59e0b}
.sq:has(#sq17:checked) .m17:not(.note) text{fill:#1d4ed8;font-weight:600}
.sq:has(#sq17:checked) .m17.auto text{fill:#b45309}
.sq:has(#sq17:checked) .m17:not(.auto) path{stroke-dasharray:400;animation:sq-draw .7s ease-out}
.sq:has(#sq17:checked) .rows{transform:translateY(calc(var(--r) * -17))}
.sq:has(#sq17:checked) label.num[for=sq17]{background:#475569;color:#fff;border-color:#475569}
.sq:has(#sq17:checked) .cap{border-left-color:#475569}
.sq:has(#sq17:checked) .c17,.sq:has(#sq17:checked) .n17{display:inline}
.sq:has(#sq17:checked) .pv17,.sq:has(#sq17:checked) .nx17{display:flex !important}
.sq:has(#sq7:checked) .lamp,.sq:has(#sq8:checked) .lamp,.sq:has(#sq9:checked) .lamp,.sq:has(#sq10:checked) .lamp,.sq:has(#sq11:checked) .lamp,.sq:has(#sq12:checked) .lamp,.sq:has(#sq13:checked) .lamp,.sq:has(#sq14:checked) .lamp{fill:#ef4444;stroke:#b91c1c}
</style>
<div class="sq"><input type="radio" name="sq" id="sq1" checked><input type="radio" name="sq" id="sq2"><input type="radio" name="sq" id="sq3"><input type="radio" name="sq" id="sq4"><input type="radio" name="sq" id="sq5"><input type="radio" name="sq" id="sq6"><input type="radio" name="sq" id="sq7"><input type="radio" name="sq" id="sq8"><input type="radio" name="sq" id="sq9"><input type="radio" name="sq" id="sq10"><input type="radio" name="sq" id="sq11"><input type="radio" name="sq" id="sq12"><input type="radio" name="sq" id="sq13"><input type="radio" name="sq" id="sq14"><input type="radio" name="sq" id="sq15"><input type="radio" name="sq" id="sq16"><input type="radio" name="sq" id="sq17">
<div class="nav">
<span class="pn dis pv1">← 前</span>
<label class="pn pv2" for="sq1">← 前</label>
<label class="pn pv3" for="sq2">← 前</label>
<label class="pn pv4" for="sq3">← 前</label>
<label class="pn pv5" for="sq4">← 前</label>
<label class="pn pv6" for="sq5">← 前</label>
<label class="pn pv7" for="sq6">← 前</label>
<label class="pn pv8" for="sq7">← 前</label>
<label class="pn pv9" for="sq8">← 前</label>
<label class="pn pv10" for="sq9">← 前</label>
<label class="pn pv11" for="sq10">← 前</label>
<label class="pn pv12" for="sq11">← 前</label>
<label class="pn pv13" for="sq12">← 前</label>
<label class="pn pv14" for="sq13">← 前</label>
<label class="pn pv15" for="sq14">← 前</label>
<label class="pn pv16" for="sq15">← 前</label>
<label class="pn pv17" for="sq16">← 前</label>
<div class="nums"><label class="num g-conn" for="sq1">1</label><label class="num g-conn" for="sq2">2</label><label class="num g-start gs" for="sq3">3</label><label class="num g-start" for="sq4">4</label><label class="num g-start" for="sq5">5</label><label class="num g-start" for="sq6">6</label><label class="num g-start" for="sq7">7</label><label class="num g-start" for="sq8">8</label><label class="num g-start" for="sq9">9</label><label class="num g-start" for="sq10">10</label><label class="num g-end gs" for="sq11">11</label><label class="num g-end" for="sq12">12</label><label class="num g-end" for="sq13">13</label><label class="num g-end" for="sq14">14</label><label class="num g-end" for="sq15">15</label><label class="num g-conn gs" for="sq16">16</label><label class="num g-conn" for="sq17">17</label></div>
<div class="cnt"><span class="n1">1 / 17<small class="t-conn">接続・切断</small></span><span class="n2">2 / 17<small class="t-conn">接続・切断</small></span><span class="n3">3 / 17<small class="t-start">音声入力の開始</small></span><span class="n4">4 / 17<small class="t-start">音声入力の開始</small></span><span class="n5">5 / 17<small class="t-start">音声入力の開始</small></span><span class="n6">6 / 17<small class="t-start">音声入力の開始</small></span><span class="n7">7 / 17<small class="t-start">音声入力の開始</small></span><span class="n8">8 / 17<small class="t-start">音声入力の開始</small></span><span class="n9">9 / 17<small class="t-start">音声入力の開始</small></span><span class="n10">10 / 17<small class="t-start">音声入力の開始</small></span><span class="n11">11 / 17<small class="t-end">音声入力の終了</small></span><span class="n12">12 / 17<small class="t-end">音声入力の終了</small></span><span class="n13">13 / 17<small class="t-end">音声入力の終了</small></span><span class="n14">14 / 17<small class="t-end">音声入力の終了</small></span><span class="n15">15 / 17<small class="t-end">音声入力の終了</small></span><span class="n16">16 / 17<small class="t-conn">接続・切断</small></span><span class="n17">17 / 17<small class="t-conn">接続・切断</small></span></div>
<label class="pn nx nx1" for="sq2">次 →</label>
<label class="pn nx nx2" for="sq3">次 →</label>
<label class="pn nx nx3" for="sq4">次 →</label>
<label class="pn nx nx4" for="sq5">次 →</label>
<label class="pn nx nx5" for="sq6">次 →</label>
<label class="pn nx nx6" for="sq7">次 →</label>
<label class="pn nx nx7" for="sq8">次 →</label>
<label class="pn nx nx8" for="sq9">次 →</label>
<label class="pn nx nx9" for="sq10">次 →</label>
<label class="pn nx nx10" for="sq11">次 →</label>
<label class="pn nx nx11" for="sq12">次 →</label>
<label class="pn nx nx12" for="sq13">次 →</label>
<label class="pn nx nx13" for="sq14">次 →</label>
<label class="pn nx nx14" for="sq15">次 →</label>
<label class="pn nx nx15" for="sq16">次 →</label>
<label class="pn nx nx16" for="sq17">次 →</label>
<span class="pn nx dis nx17">次 →</span>
</div>
<svg class="wide" viewBox="0 0 720 304" role="img" aria-label="micmux の音声入力の流れ">
<defs><marker id="sqa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>
<rect class="grp" x="7.0" y="2" width="346.0" height="300" rx="8"/>
<rect class="grp" x="367.0" y="2" width="346.0" height="300" rx="8"/>
<line class="ll" x1="90" y1="52" x2="90" y2="302"/>
<line class="ll" x1="270" y1="52" x2="270" y2="302"/>
<line class="ll" x1="450" y1="52" x2="450" y2="302"/>
<line class="ll" x1="630" y1="52" x2="630" y2="302"/>
<g class="rows">
<g class="m m1"><path d="M90 77.44h30v14h-26" marker-end="url(#sqa)"/><text x="126" y="89.44" text-anchor="start" style="font-size:14px">ssh 接続を開始</text></g>
<g class="m m2 auto"><path d="M90 118.44L266 118.44" marker-end="url(#sqa)"/><text x="180.0" y="111.44" text-anchor="middle" style="font-size:14px">Match exec で micmux connect を自動起動</text></g>
<g class="m m2 auto"><path d="M270 152.44L446 152.44" marker-end="url(#sqa)"/><text x="360.0" y="145.44" text-anchor="middle" style="font-size:14px">micmux bridge を起動（ssh 経由）</text></g>
<g class="m m3 note n-start"><rect x="15.0" y="168" width="690.0" height="26" rx="4"/><text x="360.0" y="186.04" text-anchor="middle" style="font-size:14px">音声入力の開始シーケンス</text></g>
<g class="m m3"><path d="M90 220.44L626 220.44" marker-end="url(#sqa)"/><text x="360.0" y="213.44" text-anchor="middle" style="font-size:14px">音声入力をトリガー（Space 長押しなど）</text></g>
<g class="m m4 auto"><path d="M630 254.44L454 254.44" marker-end="url(#sqa)"/><text x="540.0" y="247.44" text-anchor="middle" style="font-size:14px">マイクを使用</text></g>
<g class="m m5 auto"><path d="M450 281.44h30v14h-26" marker-end="url(#sqa)"/><text x="486" y="293.44" text-anchor="start" style="font-size:14px">音声入力開始を検出</text></g>
<g class="m m6 auto"><path d="M450 322.44L274 322.44" marker-end="url(#sqa)"/><text x="360.0" y="315.44" text-anchor="middle" style="font-size:14px">START（ssh 経由）</text></g>
<g class="m m7 auto"><path d="M270 349.44h30v14h-26" marker-end="url(#sqa)"/><text x="306" y="361.44" text-anchor="start" style="font-size:14px">接続元のマイク使用開始</text></g>
<g class="m m8 note"><rect x="19.0" y="372" width="142.0" height="26" rx="4"/><text x="90.0" y="390.04" text-anchor="middle" style="font-size:14px">「こんにちは！」</text></g>
<g class="m m8"><path d="M90 424.44L266 424.44" marker-end="url(#sqa)"/></g>
<g class="m m9"><path d="M270 458.44L446 458.44" marker-end="url(#sqa)"/><text x="360.0" y="451.44" text-anchor="middle" style="font-size:14px">音声（ssh 経由）「こんにちは！」</text></g>
<g class="m m10"><path d="M450 492.44L626 492.44" marker-end="url(#sqa)"/><text x="540.0" y="485.44" text-anchor="middle" style="font-size:14px">音声入力</text></g>
<g class="m m10 note"><rect x="559.0" y="508" width="142.0" height="26" rx="4"/><text x="630.0" y="526.04" text-anchor="middle" style="font-size:14px">「こんにちは！」</text></g>
<g class="m m11 note n-end"><rect x="15.0" y="542" width="690.0" height="26" rx="4"/><text x="360.0" y="560.04" text-anchor="middle" style="font-size:14px">音声入力の終了シーケンス</text></g>
<g class="m m11"><path d="M90 594.44L626 594.44" marker-end="url(#sqa)"/><text x="360.0" y="587.44" text-anchor="middle" style="font-size:14px">音声入力を終了（Space 離すなど）</text></g>
<g class="m m12 auto"><path d="M630 628.44L454 628.44" marker-end="url(#sqa)"/><text x="540.0" y="621.44" text-anchor="middle" style="font-size:14px">マイク使用終了</text></g>
<g class="m m13 auto"><path d="M450 655.44h30v14h-26" marker-end="url(#sqa)"/><text x="486" y="667.44" text-anchor="start" style="font-size:14px">音声入力終了を検出</text></g>
<g class="m m14 auto"><path d="M450 696.44L274 696.44" marker-end="url(#sqa)"/><text x="360.0" y="689.44" text-anchor="middle" style="font-size:14px">STOP（ssh 経由）</text></g>
<g class="m m15 auto"><path d="M270 723.44h30v14h-26" marker-end="url(#sqa)"/><text x="306" y="735.44" text-anchor="start" style="font-size:14px">接続元のマイク使用終了</text></g>
<g class="m m16"><path d="M90 757.44h30v14h-26" marker-end="url(#sqa)"/><text x="126" y="769.44" text-anchor="start" style="font-size:14px">ssh 切断</text></g>
<g class="m m17 auto"><path d="M90 798.44L266 798.44" marker-end="url(#sqa)"/><text x="180.0" y="791.44" text-anchor="middle" style="font-size:14px">micmux connect が自動で終了</text></g>
<g class="m m17 auto"><path d="M270 832.44L446 832.44" marker-end="url(#sqa)"/><text x="360.0" y="825.44" text-anchor="middle" style="font-size:14px">接続が切れ、micmux bridge も終了</text></g>
</g>
<rect class="hbg" x="0" y="0" width="720" height="56"/>
<path class="grp" d="M7.0 56V10a8 8 0 0 1 8 -8H345.0a8 8 0 0 1 8 8V56"/>
<rect class="grpf" x="7.5" y="10" width="345.0" height="47"/>
<text class="gt" x="180.0" y="15" text-anchor="middle">接続元 (macOS)</text>
<path class="grp" d="M367.0 56V10a8 8 0 0 1 8 -8H705.0a8 8 0 0 1 8 8V56"/>
<rect class="grpf" x="367.5" y="10" width="345.0" height="47"/>
<text class="gt" x="540.0" y="15" text-anchor="middle">接続先 (Debian)</text>
<rect class="hd" x="15.0" y="18" width="150" height="34" rx="6"/>
<text x="90" y="40.4" text-anchor="middle" style="font-size:15px">ターミナル</text>
<rect class="hd" x="195.0" y="18" width="150" height="34" rx="6"/>
<text x="270" y="40.4" text-anchor="middle" style="font-size:15px">micmux connect</text>
<rect class="hd" x="375.0" y="18" width="150" height="34" rx="6"/>
<text x="450" y="40.4" text-anchor="middle" style="font-size:15px">micmux bridge</text>
<rect class="hd" x="555.0" y="18" width="150" height="34" rx="6"/>
<text x="630" y="40.4" text-anchor="middle" style="font-size:15px">Claude Code</text>
<circle class="lamp" cx="336.0" cy="27" r="5"/>
</svg>
<svg class="narrow" viewBox="0 0 360 289" role="img" aria-label="micmux の音声入力の流れ">
<defs><marker id="sqb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>
<rect class="grp" x="1.0" y="2" width="178.0" height="285" rx="8"/>
<rect class="grp" x="181.0" y="2" width="178.0" height="285" rx="8"/>
<line class="ll" x1="45" y1="58" x2="45" y2="287"/>
<line class="ll" x1="135" y1="58" x2="135" y2="287"/>
<line class="ll" x1="225" y1="58" x2="225" y2="287"/>
<line class="ll" x1="315" y1="58" x2="315" y2="287"/>
<g class="rows">
<g class="m m1"><path d="M45 81.46000000000001h30v14h-26" marker-end="url(#sqb)"/><text x="81" y="93.46000000000001" text-anchor="start" style="font-size:13px">ssh 接続</text></g>
<g class="m m2 auto"><path d="M45 119.46000000000001L131 119.46000000000001" marker-end="url(#sqb)"/><text x="90.0" y="112.46000000000001" text-anchor="middle" style="font-size:13px">connect 起動</text></g>
<g class="m m2 auto"><path d="M135 150.46L221 150.46" marker-end="url(#sqb)"/><text x="180.0" y="143.46" text-anchor="middle" style="font-size:13px">bridge 起動</text></g>
<g class="m m3 note n-start"><rect x="4.0" y="165" width="352.0" height="23" rx="4"/><text x="180.0" y="181.18" text-anchor="middle" style="font-size:13px">音声入力の開始シーケンス</text></g>
<g class="m m3"><path d="M45 212.46L311 212.46" marker-end="url(#sqb)"/><text x="180.0" y="205.46" text-anchor="middle" style="font-size:13px">Space 長押し</text></g>
<g class="m m4 auto"><path d="M315 243.46L229 243.46" marker-end="url(#sqb)"/><text x="270.0" y="236.46" text-anchor="middle" style="font-size:13px">マイクを使用</text></g>
<g class="m m5 auto"><path d="M225 267.46h30v14h-26" marker-end="url(#sqb)"/><text x="261" y="279.46" text-anchor="start" style="font-size:13px">開始を検出</text></g>
<g class="m m6 auto"><path d="M225 305.46L139 305.46" marker-end="url(#sqb)"/><text x="180.0" y="298.46" text-anchor="middle" style="font-size:13px">START</text></g>
<g class="m m7 auto"><path d="M135 329.46h30v14h-26" marker-end="url(#sqb)"/><text x="171" y="341.46" text-anchor="start" style="font-size:13px">マイク ON</text></g>
<g class="m m8 note"><rect x="8.0" y="351" width="74.0" height="23" rx="4"/><text x="45.0" y="367.18" text-anchor="middle" style="font-size:12px">こんにちは！</text></g>
<g class="m m8"><path d="M45 398.46L131 398.46" marker-end="url(#sqb)"/></g>
<g class="m m9"><path d="M135 429.46L221 429.46" marker-end="url(#sqb)"/><text x="180.0" y="422.46" text-anchor="middle" style="font-size:13px">音声</text></g>
<g class="m m10"><path d="M225 460.46L311 460.46" marker-end="url(#sqb)"/><text x="270.0" y="453.46" text-anchor="middle" style="font-size:13px">音声入力</text></g>
<g class="m m10 note"><rect x="278.0" y="475" width="74.0" height="23" rx="4"/><text x="315.0" y="491.18" text-anchor="middle" style="font-size:12px">こんにちは！</text></g>
<g class="m m11 note n-end"><rect x="4.0" y="506" width="352.0" height="23" rx="4"/><text x="180.0" y="522.18" text-anchor="middle" style="font-size:13px">音声入力の終了シーケンス</text></g>
<g class="m m11"><path d="M45 553.46L311 553.46" marker-end="url(#sqb)"/><text x="180.0" y="546.46" text-anchor="middle" style="font-size:13px">Space 離す</text></g>
<g class="m m12 auto"><path d="M315 584.46L229 584.46" marker-end="url(#sqb)"/><text x="270.0" y="577.46" text-anchor="middle" style="font-size:13px">使用終了</text></g>
<g class="m m13 auto"><path d="M225 608.46h30v14h-26" marker-end="url(#sqb)"/><text x="261" y="620.46" text-anchor="start" style="font-size:13px">終了を検出</text></g>
<g class="m m14 auto"><path d="M225 646.46L139 646.46" marker-end="url(#sqb)"/><text x="180.0" y="639.46" text-anchor="middle" style="font-size:13px">STOP</text></g>
<g class="m m15 auto"><path d="M135 670.46h30v14h-26" marker-end="url(#sqb)"/><text x="171" y="682.46" text-anchor="start" style="font-size:13px">マイク OFF</text></g>
<g class="m m16"><path d="M45 701.46h30v14h-26" marker-end="url(#sqb)"/><text x="81" y="713.46" text-anchor="start" style="font-size:13px">ssh 切断</text></g>
<g class="m m17 auto"><path d="M45 739.46L131 739.46" marker-end="url(#sqb)"/><text x="90.0" y="732.46" text-anchor="middle" style="font-size:13px">connect 終了</text></g>
<g class="m m17 auto"><path d="M135 770.46L221 770.46" marker-end="url(#sqb)"/><text x="180.0" y="763.46" text-anchor="middle" style="font-size:13px">bridge 終了</text></g>
</g>
<rect class="hbg" x="0" y="0" width="360" height="62"/>
<path class="grp" d="M1.0 62V10a8 8 0 0 1 8 -8H171.0a8 8 0 0 1 8 8V62"/>
<rect class="grpf" x="1.5" y="10" width="177.0" height="53"/>
<text class="gt" x="90.0" y="15" text-anchor="middle">接続元 (macOS)</text>
<path class="grp" d="M181.0 62V10a8 8 0 0 1 8 -8H351.0a8 8 0 0 1 8 8V62"/>
<rect class="grpf" x="181.5" y="10" width="177.0" height="53"/>
<text class="gt" x="270.0" y="15" text-anchor="middle">接続先 (Debian)</text>
<rect class="hd" x="4.0" y="18" width="82" height="40" rx="6"/>
<text x="45" y="42.68" text-anchor="middle" style="font-size:13px">ターミナル</text>
<rect class="hd" x="94.0" y="18" width="82" height="40" rx="6"/>
<text x="135" y="36.0" text-anchor="middle" style="font-size:13px">micmux</text><text x="135" y="52.0" text-anchor="middle" style="font-size:13px">connect</text>
<rect class="hd" x="184.0" y="18" width="82" height="40" rx="6"/>
<text x="225" y="36.0" text-anchor="middle" style="font-size:13px">micmux</text><text x="225" y="52.0" text-anchor="middle" style="font-size:13px">bridge</text>
<rect class="hd" x="274.0" y="18" width="82" height="40" rx="6"/>
<text x="315" y="36.0" text-anchor="middle" style="font-size:13px">Claude</text><text x="315" y="52.0" text-anchor="middle" style="font-size:13px">Code</text>
<circle class="lamp" cx="167.0" cy="27" r="5"/>
</svg>
<div class="cap"><span class="c1"><b class="tag t-conn">接続・切断</b>1. いつも通り ssh 接続を開始します。</span><span class="c2"><b class="tag t-conn">接続・切断</b>2. .ssh/config の Match exec で micmux connect が起動し、connect が ssh 経由で micmux bridge を起動します。</span><span class="c3"><b class="tag t-start">音声入力の開始</b>3. Claude Code で音声入力をトリガーします（Space 長押しなど）。</span><span class="c4"><b class="tag t-start">音声入力の開始</b>4. Claude Code がマイクを使い始めます。使うのは bridge が用意した仮想マイクです。</span><span class="c5"><b class="tag t-start">音声入力の開始</b>5. bridge が音声入力の開始を検出します。</span><span class="c6"><b class="tag t-start">音声入力の開始</b>6. bridge が START を ssh 経由で手元へ送ります。</span><span class="c7"><b class="tag t-start">音声入力の開始</b>7. 接続元（手元）のマイクを使い始めます。</span><span class="c8"><b class="tag t-start">音声入力の開始</b>8. 手元のマイクに向かって「こんにちは！」と話します。</span><span class="c9"><b class="tag t-start">音声入力の開始</b>9. 音声が ssh 経由で bridge へ届きます。</span><span class="c10"><b class="tag t-start">音声入力の開始</b>10. bridge から Claude Code へ音声入力として渡り、「こんにちは！」が入力されます。</span><span class="c11"><b class="tag t-end">音声入力の終了</b>11. 音声入力を終了します（Space を離すなど）。</span><span class="c12"><b class="tag t-end">音声入力の終了</b>12. Claude Code がマイクの使用を終えます。</span><span class="c13"><b class="tag t-end">音声入力の終了</b>13. bridge が音声入力の終了を検出します。</span><span class="c14"><b class="tag t-end">音声入力の終了</b>14. bridge が STOP を ssh 経由で手元へ送ります。</span><span class="c15"><b class="tag t-end">音声入力の終了</b>15. 接続元のマイクの使用を終えます。</span><span class="c16"><b class="tag t-conn">接続・切断</b>16. 作業を終えて ssh を切断します。</span><span class="c17"><b class="tag t-conn">接続・切断</b>17. ssh の終了に気づいて micmux connect が終了します。接続が切れた micmux bridge も後片付けをして終了します。</span></div>
<div class="lg">実線: 人の操作と音声 / 点線: 自動で動く部分</div>
</div>
```

:::details 図が表示されない場合（mermaid 版）

```mermaid
sequenceDiagram
  box 接続元 (macOS)
    participant term as ターミナル
    participant connect as micmux<br>connect
  end
  box 接続先 (Debian)
    participant bridge as micmux<br>bridge
    participant tmux as Claude Code
  end
  term ->> term : ssh 接続を開始
  activate term
  term -->> connect : .ssh/config の<br>Match execで<br>接続時に自動実行
  activate connect
  connect -->> bridge : 
  activate bridge
  note over term, tmux : 音声入力の開始シーケンス
  term ->> tmux : 音声入力をトリガー（Space 長押しなど）
  tmux -->> bridge : マイクを使用
  bridge -->> bridge : 音声入力開始を検出
  activate bridge
  bridge -->> connect : START（ssh 経由）
  connect -->> connect : 接続元の<br>マイク使用開始
  activate connect
  note over term : "こんにちは！"
  term ->> connect : 
  connect ->> bridge : 音声（ssh 経由）<br>"こんにちは！"
  bridge ->> tmux : 音声入力
  note over tmux : "こんにちは！"

  note over term, tmux : 音声入力の終了シーケンス
  term ->> tmux : 音声入力を終了（Space 離すなど）
  tmux -->> bridge : マイク使用終了
  bridge -->> bridge : 音声入力終了を検出
  bridge -->> connect : STOP（ssh 経由）
  deactivate bridge
  connect -->> connect : 接続元の<br>マイク使用終了
  deactivate connect
  term ->> term : ssh 切断
  deactivate term
  term -->> connect : 自動で終了
  connect -->> bridge : 
  deactivate bridge
  deactivate connect
```

:::

:::message
**マイクを使っているアプリは区別しません**

micmux bridge は「仮想マイクから録音しているアプリがあるかどうか」だけ見て、**それが何かは分かりません**。

接続先で想定外のプロセスが仮想マイクを開いても、手元のマイクが有効になります。そういう使い方をしたいならむしろ便利ですが、気をつけておきたいところです。

:::
> 自分しか使わない信頼できるホストなら、常に armed にしておいて構いません。
> 共有のサーバーなど、接続先で何が動くか分からない場合は使うときだけ `micmux arm` や `micmux toggle` で有効にするのが安全です。

### そこまでするなら OS 標準の音声入力でも...
手元の OS 標準の音声入力機能などでテキストを送る方が簡単です。
Claude Code 標準の音声認識はコーディング向けに語彙が調整されているそうで、その恩恵を得るためちょっと頑張ってみました。


## おわりに

- 目標通りにリモート開発環境の Claude Code に、必要なタイミングのみ手元のマイクを有効化して音声入力できました！
- 仕組みとしては特定のアプリに依存しないので、他のツールでも試してみたいです
- 自作 CLI の bellmux と同じく ssh 越しの環境でも使える小さな道具の 1 つとして、まずまずの構成にできたと思います
- 同じような思想で、ssh 越しの Claude Code 使用で kitty プロトコルで画像表示する、claude-inline-images も開発しています

@[card](https://github.com/Daiius/bellmux#readme)

@[card](https://github.com/Daiius/claude-inline-images#readme)


## 先行例

- [omcnoe/claude-voice-tunnel](https://github.com/omcnoe/claude-voice-tunnel): 独自 TCP を `ssh -L` で転送。接続先は PipeWire の null sink
- [MatteoSid/Claude-SSH-Voice-Tunnel](https://github.com/MatteoSid/Claude-SSH-Voice-Tunnel)（PyPI の `claude-ssh-voice`）: `ssh -R` で転送。接続先に偽の `arecord` / `rec` を置く
- [slevin-7/mic-serve](https://github.com/slevin-7/mic-serve): `ssh` + `nc` で Mac につなぐ。接続先に `arecord` のスタブを置く
- [eight8 さんの記事](https://zenn.dev/eight8/articles/0714b324a05726): `ncat --ssl` で常時送信。接続先は PulseAudio の null-sink
- [claude-fleet PR #447](https://github.com/martin-janci/claude-fleet/pull/447): デスクトップアプリから websocket で中継。接続先に `arecord` のスタブ
- [rayfish/manymux #19](https://github.com/rayfish/manymux/issues/19): ssh の通り道でマイクを転送したいという要望（実装はまだ）

