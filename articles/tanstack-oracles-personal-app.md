---
title: "TanStack Oracles を Web アプリで試してみた話"
emoji: "🏛️"
type: "tech" # tech: 技術記事 / idea: アイデア
topics: ["typescript", "testing", "tanstack", "fastcheck", "react"]
published: false
---

## TanStack Oracles って何？
@[card](https://tanstack.com/oracles/latest)

「こう振る舞うべき」という約束（law）を決め、それを元に正しい答えを計算する小さなプログラム（model）を作成し、検査対象のコードが law を守っているかを確かめるテストの道具です。

不具合を見つけることに加えて、**コーディングエージェントに難しい変更を任せやすくする**ことも、公式が挙げる目的の 1 つです[^purpose]。たとえば TanStack DB の開発者は、守るべき振る舞いを model で確かめながら、エージェントが複雑な内部の仕組みを差し替えられる、と書いています[^motive]。決めた振る舞いは law や model として残るので、次に作業するエージェントにも引き継がれます[^memory]。

### どんな仕組みか？

Law は、たとえば「容量 n のキャッシュは、最近使われた n 個のキーを保つ」[^law-example]のような、人が読める短い文で書かれた「検査対象に守らせたい性質」です。

検査対象のコードが law を守っているかは、先ず入力を自動で大量に作り → その 1 つ 1 つを model と検査対象のコードの両方に与えて → 結果が一致するかで確かめます[^compare]。この law・model・比較など、正しさの判定に使う部品の一式を、公式は oracle と呼んでいます[^oracle-term]。

図の「手法」は、公式が組み合わせていると説明している 4 つのテスト手法[^combine]を、私が部品ごとに対応づけたものです。

```html-embed
<div class="slide">
  <div class="head"><h2>TanStack Oracles の検査</h2><p class="key"><i>手法</i>組み合わせている既存のテスト手法</p></div>
  <div class="flow">
    <div class="res"></div>
    <div class="card gen">
      <svg viewBox="0 0 60 52" aria-hidden="true"><defs><pattern id="g" x="6" y="2" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="6" cy="6" r="3.5"/></pattern></defs><rect x="6" y="2" width="48" height="48" fill="url(#g)"/></svg>
      <div><b>入力を大量に生成</b><small>生成器が自動で作る</small></div>
      <div class="tech"><i>Property-based testing</i><i>Fuzzing</i></div>
    </div>
    <div class="arr a1"></div>
    <div class="arr a2"></div>
    <div class="card box impl">
      <svg viewBox="0 0 186 52" aria-hidden="true"><path d="M2 26h12M172 26h12"/><rect class="acc" x="14" y="2" width="158" height="48" rx="7"/><path class="in" d="M14 26h11M161 26h11"/><g class="in" transform="translate(21 3)"><ellipse cx="13" cy="15" rx="9" ry="3"/><path d="M4 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M22 23h10M52 23h8M80 23h8M108 23h14"/><rect x="32" y="15" width="20" height="16" rx="3"/><path d="m60 23 10-9 10 9-10 9z"/><rect x="88" y="15" width="20" height="16" rx="3"/><ellipse cx="131" cy="15" rx="9" ry="3"/><path d="M122 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M98 15V6H42v9M70 32v8h61v-8"/></g></svg>
      <div><b>検査対象のコード</b><small>実際の実装</small></div>
    </div>
    <div class="card box model">
      <svg viewBox="0 0 60 52" aria-hidden="true"><path d="M4 26h14M42 26h14"/><rect class="acc" x="18" y="17" width="24" height="18" rx="4"/></svg>
      <div><b>Model</b><small>law から答えを計算<span class="pc"><br>する小さなプログラム</span></small></div>
      <div class="tech"><i>Model-based testing</i></div>
    </div>
    <div class="arr b1"></div>
    <div class="arr b2"></div>
    <span class="chip c1">コードの答え</span>
    <div class="judge j1"><p><i class="ok">✓</i>一致: 合格</p><p><i class="ng">✗</i>不一致: 反例を報告</p></div>
    <span class="chip c2">Model の答え</span>
  </div>
  <div class="next"><i class="ok">✓</i><b>一致</b><span>検査対象のコードは、生成した入力の範囲で law を守っている</span><i class="ng">✗</i><b>不一致</b><span>コードか、検査の側（law・model・比較）のどれかが誤っている</span></div>
</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --base:#e4eaf1;
         --a1:#1d5fc4; --a1bg:#eef4fd; --a2:#b4530a; --a2bg:#fdf3e7; --ok:#15803d; --ng:#b91c1c; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --base:#1b2530;
         --a1:#8ec0ff; --a1bg:#15263b; --a2:#ffbf80; --a2bg:#33230f; --ok:#6ee7a0; --ng:#ff9b9b; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide p { margin:0; padding:0; }
  h2 { font-size:20px; letter-spacing:.02em; word-break:keep-all; overflow-wrap:anywhere; }
  svg { fill:none; stroke:var(--text); stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
  .flow { display:grid; gap:8px 0; align-items:stretch;
          grid-template-columns:150px 34px 1fr 34px 178px;
          grid-template-areas:"gen a1 model b1 c2" "gen a2 top b2 c1"; }
  .gen { grid-area:gen; background:var(--a2bg); }
  .impl, .mut { grid-area:top; } .model { grid-area:model; }
  .a1 { grid-area:a1; } .a2 { grid-area:a2; } .b1 { grid-area:b1; } .b2 { grid-area:b2; }
  .arr { display:flex; align-items:center; padding:0 3px; color:var(--mute); font-size:18px; }
  .arr::before { content:""; flex:1; height:2px; background:currentColor; }
  .arr::after { content:""; border-left:7px solid currentColor; border-top:5px solid transparent; border-bottom:5px solid transparent; }
  .card { border:1px solid var(--line); border-radius:12px; padding:10px; display:flex; flex-direction:column;
          align-items:center; justify-content:center; gap:6px; text-align:center; }
  .box { background:var(--a1bg); flex-direction:row; justify-content:flex-start; gap:12px; text-align:left; }
  .card svg { height:44px; flex:none; }
  .box svg { height:40px; width:124px; }
  .card b { display:block; font-size:14px; }
  .card small { display:block; font-size:12px; color:var(--mute); }
  .acc { fill:var(--a1); stroke:var(--a1); }
  .in { stroke:var(--bg); }
  .gen svg rect { stroke:none; }
  .gen svg circle { fill:var(--a2); stroke:none; opacity:.6; }
  .card.mut { flex-direction:column; justify-content:center; gap:6px; text-align:center; border:2px dashed var(--mute); }
  .mut svg { width:100%; max-width:262px; height:auto; }
  .mb { stroke:var(--a1bg); stroke-width:2; }
  .m0 { fill:var(--a1); } .m1 { fill:color-mix(in srgb, var(--a1) 72%, var(--a1bg)); } .m2 { fill:color-mix(in srgb, var(--a1) 48%, var(--a1bg)); }
  .crk0 { stroke-width:8; fill:none; }
  .crk0.m0 { stroke:var(--a1); } .crk0.m1 { stroke:color-mix(in srgb, var(--a1) 72%, var(--a1bg)); } .crk0.m2 { stroke:color-mix(in srgb, var(--a1) 48%, var(--a1bg)); }
  .crk { stroke:var(--bg); stroke-width:3.5; }
  .res { grid-row:1 / 3; grid-column:5; background:var(--base); border:1px solid var(--line); border-radius:12px; position:relative; }
  .res::before { content:""; position:absolute; left:50%; top:40px; bottom:40px; width:2px; margin-left:-1px; background:var(--mute); opacity:.5; }
  .chip { z-index:1; align-self:center; margin:0 10px 0 0; padding:3px 6px; border-radius:6px; background:var(--bg); border:1px solid var(--mute);
          font-size:12px; font-weight:700; text-align:center; }
  .c1 { grid-area:c1; } .c2 { grid-area:c2; } .c1.dash { border:2px dashed var(--mute); }
  .judge { z-index:1; grid-column:5; align-self:center; justify-self:center; padding:3px 6px; background:var(--base);
           display:flex; flex-direction:column; align-items:flex-start; gap:1px; }
  .j1 { grid-row:1 / 3; }
  .slide .judge p { font-size:12px; }
  .judge b { align-self:center; margin-bottom:2px; padding:1px 10px; border-radius:10px; background:var(--text); color:var(--bg); font-size:12px; }
  .judge i { font-style:normal; font-weight:700; margin-right:4px; }
  .ok { color:var(--ok); } .ng { color:var(--ng); }
  .next { background:var(--base); border-radius:10px; padding:8px 12px; display:grid; grid-template-columns:auto auto 1fr; gap:4px 8px; font-size:13px; align-items:baseline; }
  .next i { font-style:normal; font-weight:700; }
  .next b { white-space:nowrap; }
  .tech { display:flex; flex-wrap:wrap; justify-content:center; gap:3px 4px; }
  .tech i, .key i { padding:0 7px; border-radius:10px; border:1px solid color-mix(in srgb, var(--mute) 40%, transparent); color:var(--mute); font-size:12px; font-style:normal; line-height:17px; white-space:nowrap; }
  .model { flex-wrap:wrap; row-gap:6px; }
  .card > .tech { flex-basis:100%; }
  .gen > .tech { flex-basis:auto; }
  .head { display:flex; justify-content:space-between; align-items:center; gap:2px 12px; flex-wrap:wrap; margin-bottom:4px; }
  .slide .key { margin-left:auto; font-size:12px; color:var(--mute); }
  .key i { margin-right:5px; }
  @media (max-width:640px) {
    .slide { padding:8px; gap:6px; }
    h2 { font-size:16px; }
    .flow { gap:3px 6px; grid-template-columns:5fr 0.6fr 4.4fr;
            grid-template-areas:"gen gen gen" "a1 a1 a1" "model top top" "c2 c1 c1"; }
    .res, .a2, .b1, .b2 { display:none; }
    .arr { justify-content:center; }
    .arr::before { content:"↓"; flex:none; height:auto; background:none; }
    .arr::after { display:none; }
    .card { padding:8px; }
    .next { padding:6px 10px; gap:3px 6px; font-size:12px; }
    .gen { flex-direction:row; gap:12px; text-align:left; }
    .box { flex-direction:column; justify-content:center; gap:4px; text-align:center; }
    .card svg { height:36px; }
    .box svg { height:36px; width:auto; max-width:100%; }
    .pc { display:none; }
    .model { flex-wrap:nowrap; }
    .model > .tech { flex-basis:auto; }
    .gen > .tech { flex-basis:100%; }
    .card.gen { flex-wrap:wrap; justify-content:center; gap:4px 12px; }
    .chip { margin:0 14px; }
    .c1::before, .c2::before { content:"↓ "; color:var(--mute); font-weight:400; }
    .judge { grid-column:auto; grid-row:auto; background:none; flex-direction:row; flex-wrap:wrap; justify-content:center; align-items:center; gap:0 12px; padding:2px 0; }
    .j1 { display:none; }
    .g .flow { grid-template-columns:4.4fr 0.6fr 5fr; }
    .judge b { margin:0; }
  }
</style>
```

検査対象のコードをわざと壊し、テストがそれに気づくかを確かめる仕組み（gap check）も備えています[^faults]。いわばテストのテストです。

```html-embed
<div class="slide g">
  <div class="head"><h2>Gap check: わざと壊して、テストをテスト</h2><p class="key"><i>手法</i>組み合わせている既存のテスト手法</p></div>
  <div class="flow">
    <div class="res"></div>
    <div class="card gen">
      <svg viewBox="0 0 60 52" aria-hidden="true"><defs><pattern id="g" x="6" y="2" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="6" cy="6" r="3.5"/></pattern></defs><rect x="6" y="2" width="48" height="48" fill="url(#g)"/></svg>
      <div><b>入力を大量に生成</b><small>生成器が自動で作る</small></div>
    </div>
    <div class="arr a1"></div>
    <div class="arr a2"></div>
    <div class="card box mut">
      <svg viewBox="0 -14 326 66" aria-hidden="true"><path d="M2 26h12M312 14h12"/><g transform="translate(140 -12)"><rect class="mb m2" x="14" y="2" width="158" height="48" rx="7"/><path class="in" d="M14 26h11M161 26h11"/><g class="in" transform="translate(21 3)"><ellipse cx="13" cy="15" rx="9" ry="3"/><path d="M4 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M22 23h10M52 23h8M80 23h8M108 23h14"/><rect x="32" y="15" width="20" height="16" rx="3"/><path d="m60 23 10-9 10 9-10 9z"/><rect x="88" y="15" width="20" height="16" rx="3"/><ellipse cx="131" cy="15" rx="9" ry="3"/><path d="M122 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M98 15V6H42v9M70 32v8h61v-8"/></g><path class="crk0 m2" d="m150 0-12 22 11 8-7 22"/><path class="crk" d="m150 0-12 22 11 8-7 22"/></g><g transform="translate(70 -6)"><rect class="mb m1" x="14" y="2" width="158" height="48" rx="7"/><path class="in" d="M14 26h11M161 26h11"/><g class="in" transform="translate(21 3)"><ellipse cx="13" cy="15" rx="9" ry="3"/><path d="M4 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M22 23h10M52 23h8M80 23h8M108 23h14"/><rect x="32" y="15" width="20" height="16" rx="3"/><path d="m60 23 10-9 10 9-10 9z"/><rect x="88" y="15" width="20" height="16" rx="3"/><ellipse cx="131" cy="15" rx="9" ry="3"/><path d="M122 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M98 15V6H42v9M70 32v8h61v-8"/></g><path class="crk0 m1" d="m126 0 9 17-13 12 10 23"/><path class="crk" d="m126 0 9 17-13 12 10 23"/></g><g transform="translate(0 0)"><rect class="mb m0" x="14" y="2" width="158" height="48" rx="7"/><path class="in" d="M14 26h11M161 26h11"/><g class="in" transform="translate(21 3)"><ellipse cx="13" cy="15" rx="9" ry="3"/><path d="M4 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M22 23h10M52 23h8M80 23h8M108 23h14"/><rect x="32" y="15" width="20" height="16" rx="3"/><path d="m60 23 10-9 10 9-10 9z"/><rect x="88" y="15" width="20" height="16" rx="3"/><ellipse cx="131" cy="15" rx="9" ry="3"/><path d="M122 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M98 15V6H42v9M70 32v8h61v-8"/></g><path class="crk0 m0" d="m62 0-10 19 13 10-10 23"/><path class="crk" d="m62 0-10 19 13 10-10 23"/></g></svg>
      <div><b>わざと壊したコード</b><small>壊し方を変えて、何通りも</small></div>
      <div class="tech"><i>Mutation testing</i></div>
    </div>
    <div class="card box model">
      <svg viewBox="0 0 60 52" aria-hidden="true"><path d="M4 26h14M42 26h14"/><rect class="acc" x="18" y="17" width="24" height="18" rx="4"/></svg>
      <div><b>Model</b><small>law から答えを計算<span class="pc"><br>する小さなプログラム</span></small></div>
    </div>
    <div class="arr b1"></div>
    <div class="arr b2"></div>
    <span class="chip c1 dash">壊したコードの答え</span>
    <div class="judge j1"><p><i class="ok">✓</i>不一致: 気づけた</p><p><i class="ng">✗</i>一致: 見逃し（gap）</p></div>
    <span class="chip c2">Model の答え</span>
  </div>
  <div class="next"><i class="ok">✓</i><b>不一致</b><span>検査は、その壊れ方に気づける</span><i class="ng">✗</i><b>一致</b><span>検査の穴（gap）。その振る舞いを、どの law も判定していない<em>→ 本物のコードが同じように壊れても、検査は通ってしまう</em></span><div class="why"><u>検査</u><span><s>入力が壊した箇所に届かない</s><s>壊れた結果を記録していない</s><s>違いを違反と見なさない</s></span><u>約束</u><span><s>その振る舞いが決まっていない</s></span><u>コード</u><span><s>不要なコード（壊しても何も変わらない）</s></span><u>道具</u><span><s>道具の不具合</s></span></div></div>
</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --base:#e4eaf1;
         --a1:#1d5fc4; --a1bg:#eef4fd; --a2:#b4530a; --a2bg:#fdf3e7; --ok:#15803d; --ng:#b91c1c; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --base:#1b2530;
         --a1:#8ec0ff; --a1bg:#15263b; --a2:#ffbf80; --a2bg:#33230f; --ok:#6ee7a0; --ng:#ff9b9b; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide p { margin:0; padding:0; }
  h2 { font-size:20px; letter-spacing:.02em; }
  svg { fill:none; stroke:var(--text); stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
  .flow { display:grid; gap:8px 0; align-items:stretch;
          grid-template-columns:150px 34px 1fr 34px 178px;
          grid-template-areas:"gen a1 model b1 c2" "gen a2 top b2 c1"; }
  .gen { grid-area:gen; background:var(--a2bg); }
  .impl, .mut { grid-area:top; } .model { grid-area:model; }
  .a1 { grid-area:a1; } .a2 { grid-area:a2; } .b1 { grid-area:b1; } .b2 { grid-area:b2; }
  .arr { display:flex; align-items:center; padding:0 3px; color:var(--mute); font-size:18px; }
  .arr::before { content:""; flex:1; height:2px; background:currentColor; }
  .arr::after { content:""; border-left:7px solid currentColor; border-top:5px solid transparent; border-bottom:5px solid transparent; }
  .card { border:1px solid var(--line); border-radius:12px; padding:10px; display:flex; flex-direction:column;
          align-items:center; justify-content:center; gap:6px; text-align:center; }
  .box { background:var(--a1bg); flex-direction:row; justify-content:flex-start; gap:12px; text-align:left; }
  .card svg { height:44px; flex:none; }
  .box svg { height:40px; width:124px; }
  .card b { display:block; font-size:14px; }
  .card small { display:block; font-size:12px; color:var(--mute); }
  .acc { fill:var(--a1); stroke:var(--a1); }
  .in { stroke:var(--bg); }
  .gen svg rect { stroke:none; }
  .gen svg circle { fill:var(--a2); stroke:none; opacity:.6; }
  .card.mut { flex-direction:column; justify-content:center; gap:6px; text-align:center; border:2px dashed var(--mute); }
  .mut svg { width:100%; max-width:262px; height:auto; }
  .mb { stroke:var(--a1bg); stroke-width:2; }
  .m0 { fill:var(--a1); } .m1 { fill:color-mix(in srgb, var(--a1) 72%, var(--a1bg)); } .m2 { fill:color-mix(in srgb, var(--a1) 48%, var(--a1bg)); }
  .crk0 { stroke-width:8; fill:none; }
  .crk0.m0 { stroke:var(--a1); } .crk0.m1 { stroke:color-mix(in srgb, var(--a1) 72%, var(--a1bg)); } .crk0.m2 { stroke:color-mix(in srgb, var(--a1) 48%, var(--a1bg)); }
  .crk { stroke:var(--bg); stroke-width:3.5; }
  .res { grid-row:1 / 3; grid-column:5; background:var(--base); border:1px solid var(--line); border-radius:12px; position:relative; }
  .res::before { content:""; position:absolute; left:50%; top:40px; bottom:40px; width:2px; margin-left:-1px; background:var(--mute); opacity:.5; }
  .chip { z-index:1; align-self:center; margin:0 10px 0 0; padding:3px 6px; border-radius:6px; background:var(--bg); border:1px solid var(--mute);
          font-size:12px; font-weight:700; text-align:center; }
  .c1 { grid-area:c1; } .c2 { grid-area:c2; } .c1.dash { border:2px dashed var(--mute); }
  .judge { z-index:1; grid-column:5; align-self:center; justify-self:center; padding:3px 6px; background:var(--base);
           display:flex; flex-direction:column; align-items:flex-start; gap:1px; }
  .j1 { grid-row:1 / 3; }
  .slide .judge p { font-size:12px; }
  .judge b { align-self:center; margin-bottom:2px; padding:1px 10px; border-radius:10px; background:var(--text); color:var(--bg); font-size:12px; }
  .judge i { font-style:normal; font-weight:700; margin-right:4px; }
  .ok { color:var(--ok); } .ng { color:var(--ng); }
  .next { background:var(--base); border-radius:10px; padding:8px 12px; display:grid; grid-template-columns:auto auto 1fr; gap:4px 8px; font-size:13px; align-items:baseline; }
  .next i { font-style:normal; font-weight:700; }
  .next b { white-space:nowrap; }
  .next em { display:block; font-style:normal; font-weight:700; }
  .why { grid-column:3; display:grid; grid-template-columns:auto 1fr; gap:4px 8px; align-items:baseline; font-size:12px; }
  .why u { text-decoration:none; text-align:center; padding:0 8px; border-radius:10px; background:var(--mute); color:var(--bg); font-weight:700; white-space:nowrap; }
  .why span { display:flex; flex-wrap:wrap; gap:3px 6px; }
  .why s { text-decoration:none; padding:0 8px; border-radius:10px; background:var(--bg); border:1px solid var(--line); }
  .tech { display:flex; flex-wrap:wrap; justify-content:center; gap:3px 4px; }
  .tech i, .key i { padding:0 7px; border-radius:10px; border:1px solid color-mix(in srgb, var(--mute) 40%, transparent); color:var(--mute); font-size:12px; font-style:normal; line-height:17px; white-space:nowrap; }
  .head { display:flex; justify-content:space-between; align-items:center; gap:2px 12px; flex-wrap:wrap; margin-bottom:4px; }
  .slide .key { margin-left:auto; font-size:12px; color:var(--mute); }
  .key i { margin-right:5px; }
  @media (max-width:640px) {
    .slide { padding:8px; gap:6px; }
    h2 { font-size:16px; }
    .flow { gap:3px 6px; grid-template-columns:5fr 0.6fr 4.4fr;
            grid-template-areas:"gen gen gen" "a1 a1 a1" "model top top" "c2 c1 c1"; }
    .res, .a2, .b1, .b2 { display:none; }
    .arr { justify-content:center; }
    .arr::before { content:"↓"; flex:none; height:auto; background:none; }
    .arr::after { display:none; }
    .card { padding:8px; }
    .next { padding:6px 10px; gap:3px 6px; font-size:12px; }
    .why { grid-column:1 / -1; gap:3px 6px; }
    .why u { padding:0 6px; }
    .why s { padding:0 6px; }
    .gen { flex-direction:row; gap:12px; text-align:left; }
    .box { flex-direction:column; justify-content:center; gap:4px; text-align:center; }
    .card svg { height:36px; }
    .box svg { height:36px; width:auto; max-width:100%; }
    .pc { display:none; }
    .head { margin:0; }
    .key { display:none; }
    .card.mut { gap:4px; }
    .tech i::before { content:"手法: "; }
    .card.gen { padding:4px 8px; }
    .card.gen svg { height:30px; }
    .card.gen small { display:none; }
    .arr { font-size:14px; }
    .chip { margin:0 14px; }
    .c1::before, .c2::before { content:"↓ "; color:var(--mute); font-weight:400; }
    .judge { grid-column:auto; grid-row:auto; background:none; flex-direction:row; flex-wrap:wrap; justify-content:center; align-items:center; gap:0 12px; padding:2px 0; }
    .j1 { display:none; }
    .g .flow { grid-template-columns:4.4fr 0.6fr 5fr; }
    .judge b { margin:0; }
  }
</style>
```

Law を決めるのは人で、検査を組み立てるのはコーディングエージェント、という分担が想定されています[^roles]。npm パッケージには、エージェント向けの手順書（スキル、`SKILL.md`）が同梱されています。対象を探す、検査を設計する、レビューする、といった作業ごとに、エージェントの進め方が書かれたものです。

> 引用の原文は、TanStack DB の開発者のブログ記事[^motive]を除いて、すべて `@tanstack/oracles` 0.0.7（2026-12-11 公開）の同梱文書からです。日本語は私の要約です。

## TanStack Oracles、どこにどう使えるの？

Law、Model といった概念を押さえても、**「じゃあ例えばフロントエンド開発ではどこに使えるの？」と言われるとピンと来づらい印象です。**

そこで公式ドキュメントやスキルの記述を確認しつつ、実際に個人開発で色々溜め込んでいた題材に適用してみて、どんな対象に向いていると感じたかを書いてみます。

:::message
**とりあえず導入してから coding agent に任せる手段もあります**

公式が案内している始め方は、よく知っているプロジェクトで coding agent を開き、スキルを読ませるプロンプトを 1 つ貼る、というものです[^try]。パッケージの導入もスキルが行います。

> この記事の存在意義が半分無くなりそうですが、具体例の紹介も兼ねて引き続き書いてみます...
:::

## 公式ドキュメント・スキルの記述

エージェントが検査の対象を選ぶときの手順を見てみます（`oracles-explore` というスキルの文書の「2. Look around」の節[^look-around]）。書かれているのは、作業の種類ではなく、対象のコードや振る舞いの性質です。

```html-embed
<div class="slide">
  <h2>公式が挙げる、<wbr>TanStack Oracles に<wbr>向いている箇所の傾向</h2>
  <div class="where">
  <p class="crit"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/></svg><span>壊れやすいが、正しい答えは簡単に言える箇所</span></p>
  <div class="cards">
    <section class="card">
      <svg viewBox="0 0 120 52" aria-hidden="true"><rect class="acc" x="8" y="14" width="26" height="24" rx="5"/><rect class="hol" x="86" y="14" width="26" height="24" rx="5"/><path d="M42 20h34m-6-6 6 6-6 6M78 34H44m6-6-6 6 6 6"/></svg>
      <b>変換しても元に戻せる</b>
      <small>パースとシリアライズ、<br>エンコードとデコード</small>
    </section>
    <section class="card">
      <svg viewBox="0 0 120 52" aria-hidden="true"><path d="M4 26h12m-5-5 5 5-5 5M104 26h12m-5-5 5 5-5 5"/><rect class="acc" x="22" y="16" width="16" height="20" rx="3"/><rect class="acc" x="42" y="16" width="16" height="20" rx="3"/><rect class="acc" x="62" y="16" width="16" height="20" rx="3"/><rect class="hol" x="82" y="16" width="16" height="20" rx="3"/></svg>
      <b>呼び出すたびに状態が変わる</b>
      <small>キャッシュ、キューなど</small>
    </section>
    <section class="card">
      <svg viewBox="0 0 120 52" aria-hidden="true"><path class="bar" d="M10 12h30M10 26h12M10 40h21"/><path d="M50 26h18m-6-6 6 6-6 6"/><path class="bar on" d="M80 12h12M80 26h21M80 40h30"/></svg>
      <b>順序やタイミングに規則がある</b>
      <small>正規化の規則も含む</small>
    </section>
  </div>
  </div>
  <div class="swap">
    <p><b>Oracle があると</b>law を守っているか検査しながら、コードの中身を差し替えられる</p>
    <div class="pair">
      <div><svg viewBox="0 0 186 52" aria-hidden="true"><path d="M2 26h12M172 26h12"/><rect class="acc" x="14" y="2" width="158" height="48" rx="7"/><path class="in" d="M14 26h11M161 26h11"/><g class="in" transform="translate(21 3)"><rect x="4" y="15" width="26" height="16" rx="3"/><path d="M30 23h30M84 23h30"/><ellipse cx="72" cy="13" rx="12" ry="3.5"/><path d="M60 13v20c0 2 5 3.5 12 3.5s12-1.500 12-3.500V13"/><rect x="114" y="15" width="26" height="16" rx="3"/></g></svg><small>今の実装</small></div>
      <svg class="to" viewBox="0 0 34 24" aria-hidden="true"><path d="M3 12h27m-8-8 8 8-8 8"/></svg>
      <div><svg viewBox="0 0 186 52" aria-hidden="true"><path d="M2 26h12M172 26h12"/><rect class="acc" x="14" y="2" width="158" height="48" rx="7"/><path class="in" d="M14 26h11M161 26h11"/><g class="in" transform="translate(21 3)"><ellipse cx="13" cy="15" rx="9" ry="3"/><path d="M4 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M22 23h10M52 23h8M80 23h8M108 23h14"/><rect x="32" y="15" width="20" height="16" rx="3"/><path d="m60 23 10-9 10 9-10 9z"/><rect x="88" y="15" width="20" height="16" rx="3"/><ellipse cx="131" cy="15" rx="9" ry="3"/><path d="M122 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M98 15V6H42v9M70 32v8h61v-8"/></g></svg><small>差し替えた実装</small></div>
      <div class="same">どちらも同じ law で検査</div>
    </div>
  </div>
</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --base:#e4eaf1; --a:#1d5fc4; --abg:#eef4fd; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --base:#1b2530; --a:#8ec0ff; --abg:#15263b; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide p { margin:0; padding:0; }
  h2 { font-size:20px; letter-spacing:.02em; word-break:keep-all; overflow-wrap:anywhere; }
  svg { fill:none; stroke:var(--text); stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
  .cards { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; }
  .card { border:1px solid var(--line); border-radius:12px; padding:10px 8px; display:flex; flex-direction:column;
          align-items:center; gap:3px; text-align:center; background:var(--abg); }
  .card svg { height:48px; margin-bottom:4px; }
  .card b { font-size:14px; }
  .card small { font-size:12px; color:var(--mute); flex:1; }
  .acc { fill:var(--a); stroke:var(--a); }
  .hol { stroke:var(--a); }
  .bar { stroke:var(--mute); stroke-width:6; }
  .bar.on { stroke:var(--a); }
  .where, .swap { background:var(--base); border-radius:12px; padding:10px 12px 12px; font-size:13px; }
  .slide .crit { display:flex; align-items:center; gap:8px; margin-bottom:8px; font-size:14px; font-weight:700; }
  .crit svg { flex:none; width:22px; height:22px; }
  .swap b { margin-right:8px; padding:1px 8px; border-radius:10px; background:var(--text); color:var(--bg); font-size:12px; white-space:nowrap; }
  .pair { display:grid; grid-template-columns:1fr 34px 1fr; gap:0 8px; align-items:center; max-width:480px; margin:10px auto 0; text-align:center; }
  .pair svg { display:block; width:100%; height:48px; }
  .pair .to { height:24px; margin-bottom:18px; }
  .pair small { font-size:12px; font-weight:700; }
  .in { stroke:var(--bg); }
  .same { grid-column:1 / -1; margin-top:6px; padding:3px 10px; border:1px solid var(--line); border-radius:8px; background:var(--bg); font-size:12px; font-weight:700; }
  @media (max-width:640px) {
    .where, .swap { padding:8px; }
    .slide .crit { margin-bottom:6px; font-size:13px; }
    .pair { grid-template-columns:1fr 20px 1fr; gap:0 6px; margin-top:6px; }
    .pair svg { height:36px; }
    .slide { padding:8px; gap:6px; }
    h2 { font-size:16px; }
    .cards { grid-template-columns:1fr; gap:6px; }
    .card { display:grid; grid-template-columns:84px 1fr; grid-template-areas:"art name" "art sub"; text-align:left; justify-items:start;
            padding:6px 10px; gap:0 10px; align-items:center; }
    .card svg { grid-area:art; height:auto; width:84px; margin:0; }
    .card b { grid-area:name; } .card small { grid-area:sub; }
  }
</style>
```

基準は 1 文にまとめられています。壊れやすく、しかも、答えを出すコードは込み入っていても、何が正しい答えかは簡単に言える振る舞いを探す、というものです[^criterion]。

向いている箇所の傾向（原文では "Good signs"）も、いくつか挙げられています。振る舞いの形についてのものは、次の 3 つです[^shape]。分類ではないので、1 つの箇所に複数当てはまることもあります。

- 変換して戻したりコピーしたりしても、元と同じ内容になる（パースとシリアライズ、エンコードとデコード、コピーと比較）
- 何度も呼び出すうちに、状態が変わっていく（キャッシュ、キューなど）
- 順序、タイミング、正規化に規則がある

残りは、不具合が起きたときの影響が大きい所を優先する、という趣旨のものなので省きます[^impact]。

この記事の後半では、このうち 2 つについて、実際に当ててみた例を書きます。1 つ目の傾向については、たまたま手元にちょうどよい題材がありませんでした。

- **何度も呼び出すうちに、状態が変わっていく**
  - 将棋の盤編集・棋譜再生を兼ねた画面で、指した手順を進めたり戻したりする部分（2 つ目の題材）
- **順序、タイミング、正規化に規則がある**
  - 端末とサーバの記録の同期と、保存した履歴の読み直し（1 つ目の題材）

対象の性質とは別に、oracle を用意しておくと進めやすくなる作業も 1 つ書かれています。実装の差し替えです。Oracle があれば、law を守っているか検査しながら、コードの中身を差し替えられます（より速いアルゴリズムや、別のデータ構造にするなど）[^replace]。

## 実際に適応し易いと感じた箇所

ここから先の 3 つは、この一覧を写したものではなく、個人開発の Web アプリに当ててみて感じたことです。公式の基準と重なる部分が多いですが、より具体的に表現してみます。

```html-embed
<div class="slide">
  <h2>TanStack Oracles を当てやすかった箇所</h2>
  <div class="stack">
  <div class="cols">
    <section class="panel p1">
      <h3><span class="no">1</span>様々な要求のため、<wbr>コードが複雑</h3>
      <div class="art gap">
        <div class="side">
          <svg viewBox="0 0 60 52" aria-hidden="true"><path d="M4 26h14M42 26h14"/><rect class="acc" x="18" y="17" width="24" height="18" rx="4"/></svg>
          <span>正しい答えは<br>短く言える</span>
        </div>
        <div class="vs">⇔</div>
        <div class="side">
          <svg viewBox="0 0 186 52" aria-hidden="true"><path d="M2 26h12M172 26h12"/><rect class="acc" x="14" y="2" width="158" height="48" rx="7"/><path class="in" d="M14 26h11M161 26h11"/><g class="in" transform="translate(21 3)"><ellipse cx="13" cy="15" rx="9" ry="3"/><path d="M4 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M22 23h10M52 23h8M80 23h8M108 23h14"/><rect x="32" y="15" width="20" height="16" rx="3"/><path d="m60 23 10-9 10 9-10 9z"/><rect x="88" y="15" width="20" height="16" rx="3"/><ellipse cx="131" cy="15" rx="9" ry="3"/><path d="M122 15v14c0 1.7 4 3 9 3s9-1.3 9-3V15"/><path d="M98 15V6H42v9M70 32v8h61v-8"/></g></svg>
          <span>実装は<br>込み入っている</span>
        </div>
      </div>
      <p class="lead">複雑になる理由</p>
      <ul class="causes">
        <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg><div><b>パフォーマンスの工夫</b><small>上位 10 件のタスク（公式の例）</small></div></li>
        <li><svg viewBox="0 0 24 24" aria-hidden="true"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg><div><b>フレームワークや<wbr>保存先の作法</b><small>履歴の読み直し</small></div></li>
        <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 9 5-9 5-9-5zM3 13l9 5 9-5"/></svg><div><b>複数機能の<wbr>状態が同居</b><small>将棋の盤で手順を<wbr>進める・戻す</small></div></li>
      </ul>
    </section>
    <section class="panel p2">
      <h3><span class="no">2</span>パターンが多く、<wbr>網羅しきれない</h3>
      <div class="art gap">
        <div class="side">
          <svg viewBox="0 -4 60 52" aria-hidden="true"><circle class="mine" cx="10.7" cy="5.5" r="4.5"/><circle class="mine" cx="40.7" cy="16.5" r="4.5"/><circle class="mine" cx="23.6" cy="27.5" r="4.5"/><circle class="mine" cx="53.6" cy="38.5" r="4.5"/></svg>
          <span>人が書く<br>テストケース</span>
        </div>
        <div class="vs">⇔</div>
        <div class="side">
          <svg viewBox="0 -4 154 52" aria-hidden="true"><defs><pattern id="d" width="11" height="11" patternUnits="userSpaceOnUse"><circle class="rest" cx="5.5" cy="5.5" r="3.5"/></pattern></defs><rect width="154" height="44" fill="url(#d)" stroke="none"/><circle class="mine on" cx="27.5" cy="5.5" r="4"/><circle class="mine on" cx="104.5" cy="16.5" r="4"/><circle class="mine on" cx="60.5" cy="27.5" r="4"/><circle class="mine on" cx="137.5" cy="38.5" r="4"/></svg>
          <span>生成器が試す<br>組み合わせ</span>
        </div>
      </div>
      <p class="lead">パターンが増える理由<span class="eg">（例: 端末とサーバの同期）</span></p>
      <ul class="causes one">
        <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 20V4M4 8l4-4 4 4M16 4v16M12 16l4 4 4-4"/></svg><div><b>順序の入れ替わり</b><small>別の端末やタブが<wbr>先に同期していた</small></div></li>
        <li><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/></svg><div><b>データの重複</b><small>同じ名前の記録が<wbr>両方にあった</small></div></li>
        <li><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="3" stroke-dasharray="4 4"/></svg><div><b>値の欠け</b><small>記録の日時が<wbr>分からなかった</small></div></li>
      </ul>
    </section>
  </div>
  <p class="base"><small>前提</small>単体テストしやすい構成になっている</p>
  </div>
</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --base:#cbd6e1;
         --a1:#1d5fc4; --a1bg:#eef4fd; --a2:#b4530a; --a2bg:#fdf3e7; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --base:#2c3b49;
         --a1:#8ec0ff; --a1bg:#15263b; --a2:#ffbf80; --a2bg:#33230f; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide h3, .slide p, .slide ul { margin:0; padding:0; }
  h2 { font-size:20px; letter-spacing:.02em; }
  .cols { display:grid; grid-template-columns:1fr 1fr; gap:14px; padding:0 14px; }
  .panel { border-radius:12px; padding:12px; display:flex; flex-direction:column; gap:8px; border:1px solid var(--line); }
  .stack .panel { border-radius:12px 12px 0 0; border-bottom:0; }
  .p1 { --a:var(--a1); background:var(--a1bg); }
  .p2 { --a:var(--a2); background:var(--a2bg); }
  h3 { font-size:15px; display:flex; gap:8px; align-items:flex-start; }
  .no { flex:none; width:22px; height:22px; border-radius:50%; background:var(--a); color:var(--bg);
        font-size:13px; text-align:center; line-height:22px; }
  svg { fill:none; stroke:var(--text); stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
  .art { background:var(--bg); border-radius:8px; padding:8px; }
  .gap { display:flex; align-items:center; justify-content:center; gap:8px; }
  .side { display:flex; flex-direction:column; align-items:center; font-size:12px; text-align:center; color:var(--mute); }
  .side svg { height:44px; }
  .side .acc { fill:var(--a); stroke:var(--a); }
  .side .in { stroke:var(--bg); }
  .vs { color:var(--mute); font-size:16px; }
  .side .rest { fill:var(--a); stroke:none; opacity:.6; }
  .side .mine { fill:var(--text); stroke:none; }
  .side .on { stroke:var(--bg); stroke-width:1.5; }
  .lead { font-size:12px; color:var(--mute); }
  .causes { list-style:none; display:flex; flex-direction:column; gap:6px; }
  .causes li { display:flex; align-items:center; gap:8px; min-height:36px; }
  .causes svg { flex:none; width:22px; height:22px; stroke:var(--a); }
  .causes b { display:block; font-size:13px; }
  .causes small { display:block; font-size:12px; color:var(--mute); }
  .slide .base { background:var(--base); border-radius:4px 4px 10px 10px; padding:10px 12px; font-size:15px; font-weight:700; text-align:center; }
  .base small { margin-right:10px; font-size:12px; font-weight:400; }
  @media (max-width:640px) {
    .eg { display:none; }
    .slide { padding:8px; gap:6px; }
    h2 { font-size:16px; }
    .cols { gap:6px; padding:0 6px; }
    .panel { padding:8px 6px; gap:6px; }
    h3 { font-size:13px; gap:5px; word-break:keep-all; overflow-wrap:anywhere; }
    .no { width:18px; height:18px; font-size:12px; line-height:18px; }
    .art { padding:8px 4px; }
    .gap { flex-direction:column; gap:4px; }
    .vs { transform:rotate(90deg); line-height:1; }
    .side svg { height:32px; max-width:100%; }
    .side br { display:none; }
    .causes li { min-height:0; gap:5px; align-items:flex-start; }
    .causes svg { width:18px; height:18px; }
    .causes b { font-size:12px; }
    .causes b, .causes small { word-break:keep-all; overflow-wrap:anywhere; }
    .slide .base { padding:8px 6px; font-size:13px; }
  }
</style>
```

### （前提）単体テストしやすい箇所

ロジックが純粋関数に分かれているなど、単体テストしやすい構成になっているコードには当てやすかったです。

これは公式の文書にある条件ではありません。公式が書いているのは、TanStack Oracles が既存のテスト手法の組み合わせだという点までです[^combine]。

### 素朴な短い実装と比べ、様々な要求のためコードが複雑になっている箇所

公式の基準にあった「何が正しい答えかは簡単に言える」の、簡単に言えるものが law です。Law は、本番のコードを読まなくても結果を予想できるように書いた、約束の文です[^law]。

Model は law から作ります。Law の 1 文が、model の規則 1 つに対応します[^rule]。Law を短い文で言えれば、model も単純になります。

経験的に向いていそうと思ったのは、law には現れない要求（速さ、保存先、フレームワークとの接続など）に応えるために、コードが複雑になっているものです。Model はそうした要求を無視できるので、単純に書けます。

複雑さの元によって、次のような形に分かれます。

#### パフォーマンスのため工夫をしている（公式の例）

公式の文書が挙げている例です。優先度の高い未完了のタスクを 10 件、常に最新に保つ機能に対して、model はタスクを素の `Map` に持ち、絞り込み、並べ替えて、先頭の 10 件を取るだけです[^map]。

本番は、更新のたびに全件を並べ直さずに済ませる工夫で込み入りやすい部分と言えそうです。Model は速さを気にしなくてよいので、毎回全件を見る素直な書き方で済みます。

#### フレームワークやデータ保存先の作法に合わせている
実装がフレームワークやデータ保存先の都合に沿って書かれているものです。この記事の 1 つ目の題材では、React のフックの中で localStorage と URL から現在の状態を組み立てる際に考慮漏れがあり、本番で不具合が起きていました。

Model はフックも localStorage も URL も持たず、素のデータだけで書けます。そのためにはまず規則をフックの外へ出す必要がありました。その経緯は「まず fast-check で」の章に書きます。

#### 1 つの画面に複数機能の状態が同居している

1 つの振る舞いが、別の状態と絡みながら実装されているものです。2 つ目の題材の将棋の盤では、指した手順が、駒の選択や読み筋の再生と一緒に動いていました。

Model は、その振る舞いに関わる状態だけを持てば済みます。どこで分けたかは「2 つ目の題材」の章に書きます。

公式の文書にも、これに当たる注意があります。Model は本番と同じくらい信頼しにくいものになりうるので、2 つ目の実装になるまで状態を足し続けてはいけない、という内容です[^second-impl]。

対処として挙げられているのは、law ごとに model を分けることです。1 つの law に、それを予想するのに要る最小の状態だけを持たせます[^node]。

ただし、小さければ正しいとは書いていません。小さい model は点検しやすいだけです[^small]。

### 取りうる状態や出力のパターンが多く、人がテストケースを網羅しきれない箇所

公式の文書は、例を書くテストが見逃す不具合を見つけられる理由として、誰も書き出さなかった組み合わせを生成器が試すことを挙げています[^combos]。

先に挙げた公式の特徴では、「何度も呼び出すうちに変わっていく状態」が近い項目です[^sequence]。

経験的には、「この場合はどうなる？」が多すぎるものがこれに当たります。一つひとつの場合の答えは簡単に言えるのに、場合の数が多くて、人が全部を思い浮かべきれないものです。

- 例: 端末とサーバの記録と同期。別の端末・タブが異なるデータを先に同期したら？ 同じ名前の記録が両方にあったら？ 日時が分からなかったら？といった個別パターン + その組み合わせ
- Model には、場合ごとの答えを短く書けます。一方、実装がすべての場合で正しく振る舞うかは、読んでも把握しきれていませんでした

## 当ててみて見つかったこと

ここからは、個人開発の Web アプリ 2 つに当ててみた例です。

### 1 つ目の題材: 複数の場所に分かれた状態

表示に使う状態が、localStorage、URL、React の state、サーバの DB に分かれているアプリで、特定の条件で無限ループが発生する状況でした。
それぞれのデータが欠けていたり、食い違ったりしたときにどうするかが、決まりきっていませんでした。

#### 起動時に表示するコンテンツを決める

```html-embed
<div class="slide">
  <h2>題材 1-1: 起動時のコンテンツの決定</h2>
  <div class="cols">
    <section class="panel p1">
      <h3>本来の動作</h3>
      <p class="lead">シード値から、ランダム<wbr>コンテンツが 1&nbsp;つ決まる</p>
      <div class="from">
        <div class="box"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg>localStorage</b><svg class="pic" viewBox="0 0 100 24" aria-hidden="true"><rect x="2" y="2" width="28" height="20" rx="4"/><rect x="36" y="2" width="28" height="20" rx="4"/><rect class="now" x="70" y="2" width="28" height="20" rx="4"/><text x="16" y="16.5">12</text><text x="50" y="16.5">31</text><text class="on" x="84" y="16.5">48</text></svg><small>シード値の記録</small></div>
        <div class="box"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1.5 1.5M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1.5-1.5"/></svg>URL</b><svg class="pic" viewBox="0 0 100 24" aria-hidden="true"><rect x="1" y="1" width="98" height="22" rx="11"/><path class="soft" d="M12 12h34M51 16l4-8"/><rect class="now" x="61" y="4" width="28" height="16" rx="3"/><text class="on" x="75" y="16.5">48</text></svg><small>現在のシード値</small></div>
      </div>
      <p class="arrow"><i>↓</i>シード値を決める</p>
      <div class="box state"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><circle class="dot" cx="12" cy="12" r="1.8"/><ellipse cx="12" cy="12" rx="10.5" ry="4"/><ellipse cx="12" cy="12" rx="10.5" ry="4" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="10.5" ry="4" transform="rotate(120 12 12)"/></svg>React の state</b><span><small>シード値</small><code>48</code></span></div>
      <p class="arrow"><i>↓</i>コンテンツを生成</p>
      <div class="box out"><svg class="screen" viewBox="0 0 90 52" aria-hidden="true"><rect x="2" y="2" width="86" height="48" rx="6"/><path class="soft" d="M2 12h86M8 7h.01M14 7h.01M20 7h.01"/><rect class="now" x="30" y="18" width="30" height="26" rx="5"/><text class="on big" x="45" y="36.5">48</text></svg><span><b>画面</b><strong>コンテンツを表示</strong></span></div>
    </section>
    <div class="change"><b>シェア機能の<wbr>変更</b><i>→</i><span>空の記録が<wbr>残る場合が<wbr>生じた</span></div>
    <section class="panel p2">
      <h3>問題が起きたとき</h3>
      <p class="lead">シード値がどこにも無く、<wbr>コンテンツが決まらない</p>
      <div class="from">
        <div class="box"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg>localStorage</b><svg class="pic" viewBox="0 0 100 24" aria-hidden="true"><g class="none"><rect x="2" y="2" width="28" height="20" rx="4"/><rect x="36" y="2" width="28" height="20" rx="4"/><rect x="70" y="2" width="28" height="20" rx="4"/></g></svg><small>記録が空</small></div>
        <div class="box"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1.5 1.5M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1.5-1.5"/></svg>URL</b><svg class="pic" viewBox="0 0 100 24" aria-hidden="true"><rect x="1" y="1" width="98" height="22" rx="11"/><path class="soft" d="M12 12h34M51 16l4-8"/><rect class="none" x="61" y="5" width="28" height="14" rx="3"/></svg><small>シード値が無い</small></div>
      </div>
      <p class="arrow"><svg class="ng" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="m8 8 8 8M16 8l-8 8"/></svg>シード値が決まらない</p>
      <div class="box state"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><circle class="dot" cx="12" cy="12" r="1.8"/><ellipse cx="12" cy="12" rx="10.5" ry="4"/><ellipse cx="12" cy="12" rx="10.5" ry="4" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="10.5" ry="4" transform="rotate(120 12 12)"/></svg>React の state</b><span><small>シード値</small><code>undefined</code></span></div>
      <p class="arrow"><i>↓</i>型チェックをすり抜け<span class="wide">、生成へ</span></p>
      <div class="box out"><svg class="screen" viewBox="0 0 90 52" aria-hidden="true"><rect x="2" y="2" width="86" height="48" rx="6"/><path class="soft" d="M2 12h86M8 7h.01M14 7h.01M20 7h.01"/><g class="loop"><path d="M35 31a10 10 0 0 1 17.5-6.6M55 31a10 10 0 0 1-17.5 6.6"/><path d="M53.5 18.5v6.5h-6.5M36.5 43.5v-6.5h6.5"/></g></svg><span><b>画面</b><strong>無限ループで固まる</strong></span></div>
    </section>
  </div>
</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --a:#1d5fc4; --abg:#eef4fd; --w:#b4530a; --wbg:#fdf3e7; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --a:#8ec0ff; --abg:#15263b; --w:#ffbf80; --wbg:#33230f; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide h3, .slide p, .slide table { margin:0; padding:0; }
  h2 { font-size:20px; letter-spacing:.02em; }
  .cols { display:grid; grid-template-columns:1fr 76px 1fr; gap:8px; }
  .change { align-self:center; text-align:center; font-size:12px; word-break:keep-all; overflow-wrap:anywhere; }
  .change b, .change i, .change span { display:block; }
  .change i { font-style:normal; font-size:30px; line-height:1.1; color:var(--w); }
  .panel { --c:var(--a); min-width:0; background:var(--abg); border-radius:12px; padding:10px; display:flex; flex-direction:column; gap:6px; text-align:center; }
  .p2 { --c:var(--w); background:var(--wbg); }
  h3 { font-size:15px; color:var(--c); }
  .slide .lead { font-size:13px; font-weight:700; word-break:keep-all; overflow-wrap:anywhere; }
  .from { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
  .box { background:var(--bg); border:1px solid var(--line); border-radius:8px; padding:7px 6px; font-size:13px; min-width:0; }
  small { font-size:12px; color:var(--mute); }
  .slide svg { fill:none; stroke:var(--a); stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
  .ic { width:18px; height:18px; vertical-align:-4px; margin-right:4px; }
  .ic .dot { fill:var(--a); stroke:none; }
  .pic { display:block; width:108px; height:26px; margin:5px auto 2px; max-width:100%; }
  .slide svg .none { stroke:var(--mute); stroke-width:1.5; stroke-dasharray:3 3; }
  .slide svg .soft { stroke:var(--mute); }
  .slide svg .now { fill:var(--a); }
  .slide svg text { fill:var(--text); stroke:none; font-size:13px; font-weight:700; text-anchor:middle; }
  .slide svg .on { fill:var(--bg); }
  .slide svg .big { font-size:16px; }
  .slide .arrow { height:22px; white-space:nowrap; font-size:12px; font-weight:700; color:var(--c); line-height:1.2; }
  .arrow i { font-style:normal; font-size:18px; margin-right:4px; vertical-align:-1px; }
  .slide .ng { width:18px; height:18px; margin-right:5px; vertical-align:-4px; fill:var(--w); stroke:var(--w); }
  .slide .ng path { stroke:var(--bg); stroke-width:2.5; }
  .state, .out { display:flex; align-items:center; justify-content:center; gap:10px; }
  .state small { margin-right:6px; }
  .slide code { display:inline-block; white-space:nowrap; padding:2px 8px; border-radius:5px; border:1.5px solid var(--c); background:none; color:var(--c);
                font:700 13px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace; }
  .p2 code { border-style:dashed; }
  .screen { flex:none; width:90px; height:52px; }
  .p2 .out { border:2px solid var(--w); }
  .slide .p2 .screen, .slide .p2 .loop { stroke:var(--w); }
  .out b, .out strong { display:block; }
  .out strong { color:var(--c); }
  @media (max-width:640px) {
    .slide { padding:8px; gap:8px; }
    h2 { font-size:16px; }
    .cols { grid-template-columns:1fr 1fr; gap:6px 8px; }
    .change { grid-column:1 / -1; order:-1; border:1px solid var(--line); border-radius:6px; padding:2px 4px; }
    .change b, .change i, .change span { display:inline; }
    .change i { font-size:14px; margin:0 5px; }
    .panel { padding:8px 6px; gap:4px; }
    h3 { font-size:14px; }
    .slide .lead { font-size:12px; min-height:34px; }
    .from { grid-template-columns:1fr; gap:4px; }
    .box { font-size:12px; padding:3px 4px; }
    .pic { margin:3px auto 1px; height:22px; }
    .state, .out { flex-direction:column; gap:2px; }
    .state small { display:block; margin:0; }
    .slide code { padding:1px 4px; font-size:12px; }
    .screen { width:72px; height:42px; }
    .out b, .wide { display:none; }
  }
</style>
```

シード値からランダムなコンテンツを生成して、画面に 1 つずつ表示するアプリです。同じシード値からは、いつも同じコンテンツができます。これまでに表示したシード値は localStorage に記録し、現在のシード値は URL にも入れています。

起動時は、この 2 つから表示するシード値を決めます。記録が空で URL にもシード値が無いと、表示するシード値が `undefined` になり、それを受け取った生成処理が無限ループになっていました。単純なテストケースの漏れですが、当時はこの組み合わせを思い付けていませんでした。この組み合わせは最初からあったのではなく、シェア機能を変えたときに生まれ、約 10 か月気づかないままでした。

修正前のコードから、該当する部分を抜き出すと次のとおりです。

```ts
// これまでに表示したシード値の記録。空のときは { seeds: [], currentIndex: -1 }
const [historyData, setHistoryData] = useState<{ seeds: number[]; currentIndex: number }>(/* 略 */)
// シェアされた URL のシード値。無いときは null
const [sharedSeed, setSharedSeed] = useState<number | null>(/* 略 */)

// 表示するシード値。型は number だが、記録が空で URL にも無いと undefined になる
const currentSeed = sharedSeed ?? historyData.seeds[historyData.currentIndex]
```

`currentSeed` は型の上では `number` なので、型チェックでは見つかりませんでした。

:::message
**型チェックをすり抜けた理由**

TypeScript は、配列の範囲外を読む場合も、既定では要素の型（ここでは `number`）とみなします。`tsconfig.json` で `noUncheckedIndexedAccess` を有効にすれば、型が `number | undefined` になり、型チェックでも気づけます。

この設定は `strict` には含まれないので、別に指定が必要です。このアプリは Vite の `react-ts` の雛形から始めましたが、雛形には入っておらず、気づかないままでした（2026 年 12 月時点の雛形にも入っていません）。TypeScript 5.9 の `tsc --init` で作る `tsconfig.json` では、有効になっています。
:::

仮に型チェックで気づけたとしても、分かるのは `undefined` になりうることまでです。そのとき何を表示すべきかは、law として決める必要がありました。

直した後に、「表示するコンテンツは必ず 1 つに決まる」を law にして、起動時の状態と操作の列を生成する検査を用意しました。

```html-embed
<div class="slide">
  <h2>題材 1-1 で見つかったこと</h2>
  <table>
    <thead><tr><th>見つかったこと</th><th>決めた law</th><th>コード</th></tr></thead>
    <tbody>
      <tr><td>表示する<wbr>コンテンツが<wbr>決まらず、<wbr>画面が固まる</td><td>どの状態から<wbr>始めても、<wbr>表示する<wbr>コンテンツは<wbr>必ず <wbr>1&nbsp;つに<wbr>決まる</td><td><span class="tag">修正</span></td></tr>
      <tr><td>どの操作からも<wbr>届かない<wbr>処理がある</td><td class="none">（gap check で発見）</td><td><span class="tag">削除</span></td></tr>
    </tbody>
  </table>

</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --a:#1d5fc4; --abg:#eef4fd; --w:#b4530a; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --a:#8ec0ff; --abg:#15263b; --w:#ffbf80; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide h3, .slide p, .slide table { margin:0; padding:0; }
  h2 { font-size:20px; letter-spacing:.02em; }
  .slide table { display:table; width:100%; border-collapse:collapse; font-size:13px; }
  .slide th { font-size:12px; font-weight:400; color:var(--mute); text-align:left; padding:0 8px 4px; border:0; background:none; }
  .slide td { border:0; border-top:1px solid var(--line); padding:8px; vertical-align:middle; background:none; }
  .slide td:nth-child(2) { font-weight:700; }
  .slide td:last-child, .slide th:last-child { white-space:nowrap; text-align:center; }
  .tag { display:inline-block; min-width:56px; padding:2px 6px; border-radius:6px; background:var(--abg); color:var(--a); font-size:12px; font-weight:700; }
  .keep { background:none; border:1px solid var(--line); color:var(--mute); }
  .slide td, .slide th { word-break:keep-all; overflow-wrap:anywhere; }
  .slide td.none { font-weight:400; color:var(--mute); }
  @media (max-width:640px) {
    .slide { padding:8px; gap:8px; }
    h2 { font-size:16px; }
    .slide table { font-size:12px; }
    .slide td { padding:6px 4px; }
    .slide th { padding:0 4px 4px; }
    .tag { min-width:48px; padding:2px 3px; }
  }
</style>
```

そのうえで、起動時の修正だけを元に戻して試した結果が次のとおりです。

- **ランダムに生成した入力だけの場合**: 100 件ずつの検査を、乱数を変えて 40 回走らせると、13 回で law 違反を検出しました。1 回あたり約 3 割なので、10 回走らせれば、一度も検出できない確率は約 2% まで下がる計算です
- **この組み合わせを、必ず試す入力として登録した場合**: 毎回検出できます。再発を防ぐため、今はこちらも入れています

人が「記録が空で、URL にもシード値が無い場合」を思い付いていなくても、law と生成の範囲を決めておけば、検査を繰り返すうちに見つけられる、という例です。

Gap check では、どの操作からも届かない処理も見つかり、消しました。

#### コンテンツの発見記録を同期する

```html-embed
<div class="slide">
  <h2>題材 1-2: コンテンツの発見記録の同期</h2>
  <p class="note">同じ名前のランダムコンテンツを 2 台で発見した場合。数字はシード値、日時不明は記録機能ができる前の発見</p>
  <div class="cols">
    <section class="panel p1">
      <h3>本来の動作</h3>
      <p class="lead">日時不明の記録が、<wbr>同期の順によらず残る</p>
      <div class="from">
        <div class="box"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="2" width="12" height="20" rx="3"/><path d="M11 18.5h2"/></svg>端末 A</b><span class="seed old">12</span><small>日時不明</small><em>② 後で同期</em></div>
        <div class="box"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="2" width="12" height="20" rx="3"/><path d="M11 18.5h2"/></svg>端末 B</b><span class="seed">48</span><small>2 月に発見</small><em>① 先に同期</em></div>
      </div>
      <p class="arrow"><i>↓</i>日時不明の方を残す</p>
      <div class="box state"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg>サーバ</b><span><small>残る発見記録</small><span class="seed old">12</span></span></div>
      <p class="arrow"><i>↓</i>端末へ反映</p>
      <div class="box out"><svg class="screen" viewBox="0 0 90 52" aria-hidden="true"><rect x="28" y="2" width="34" height="48" rx="6"/><path class="soft" d="M42 45h6"/><rect class="now" x="33" y="11" width="24" height="24" rx="5"/><text class="on" x="45" y="27.5">12</text></svg><span><b>端末 A</b><strong>12 の発見記録が残る</strong></span></div>
    </section>
    <div class="change"><b>決まりの<wbr>抜け</b><i>→</i><span>日時不明の<wbr>記録の扱いが<wbr>未定だった</span></div>
    <section class="panel p2">
      <h3>問題が起きたとき</h3>
      <p class="lead">日時不明の記録が、<wbr>後から同期すると消える</p>
      <div class="from">
        <div class="box"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="2" width="12" height="20" rx="3"/><path d="M11 18.5h2"/></svg>端末 A</b><span class="seed old">12</span><small>日時不明</small><em>② 後で同期</em></div>
        <div class="box"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="2" width="12" height="20" rx="3"/><path d="M11 18.5h2"/></svg>端末 B</b><span class="seed">48</span><small>2 月に発見</small><em>① 先に同期</em></div>
      </div>
      <p class="arrow"><svg class="ng" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="m8 8 8 8M16 8l-8 8"/></svg>先に届いた方を残す</p>
      <div class="box state"><b><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg>サーバ</b><span><small>残る発見記録</small><span class="seed">48</span></span></div>
      <p class="arrow"><i>↓</i>端末へ反映</p>
      <div class="box out"><svg class="screen" viewBox="0 0 90 52" aria-hidden="true"><rect x="28" y="2" width="34" height="48" rx="6"/><path class="soft" d="M42 45h6"/><rect class="new" x="33" y="11" width="24" height="24" rx="5"/><text class="" x="45" y="27.5">48</text></svg><span><b>端末 A</b><strong>12 の発見記録が消える</strong></span></div>
    </section>
  </div>
</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --a:#1d5fc4; --abg:#eef4fd; --w:#b4530a; --wbg:#fdf3e7; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --a:#8ec0ff; --abg:#15263b; --w:#ffbf80; --wbg:#33230f; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide h3, .slide p, .slide table { margin:0; padding:0; }
  h2 { font-size:20px; letter-spacing:.02em; }
  .cols { display:grid; grid-template-columns:1fr 76px 1fr; gap:8px; }
  .change { align-self:center; text-align:center; font-size:12px; word-break:keep-all; overflow-wrap:anywhere; }
  .change b, .change i, .change span { display:block; }
  .change i { font-style:normal; font-size:30px; line-height:1.1; color:var(--w); }
  .panel { --c:var(--a); min-width:0; background:var(--abg); border-radius:12px; padding:10px; display:flex; flex-direction:column; gap:6px; text-align:center; }
  .p2 { --c:var(--w); background:var(--wbg); }
  h3 { font-size:15px; color:var(--c); }
  .slide .lead { font-size:13px; font-weight:700; word-break:keep-all; overflow-wrap:anywhere; }
  .from { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
  .box { background:var(--bg); border:1px solid var(--line); border-radius:8px; padding:7px 6px; font-size:13px; min-width:0; }
  small { font-size:12px; color:var(--mute); }
  .slide svg { fill:none; stroke:var(--a); stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
  .ic { width:18px; height:18px; vertical-align:-4px; margin-right:4px; }
  .ic .dot { fill:var(--a); stroke:none; }
  .pic { display:block; width:108px; height:26px; margin:5px auto 2px; max-width:100%; }
  .slide svg .none { stroke:var(--mute); stroke-width:1.5; stroke-dasharray:3 3; }
  .slide svg .soft { stroke:var(--mute); }
  .slide svg .now { fill:var(--a); }
  .slide svg text { fill:var(--text); stroke:none; font-size:13px; font-weight:700; text-anchor:middle; }
  .slide svg .on { fill:var(--bg); }
  .slide svg .big { font-size:16px; }
  .slide .arrow { height:22px; white-space:nowrap; font-size:12px; font-weight:700; color:var(--c); line-height:1.2; }
  .arrow i { font-style:normal; font-size:18px; margin-right:4px; vertical-align:-1px; }
  .slide .ng { width:18px; height:18px; margin-right:5px; vertical-align:-4px; fill:var(--w); stroke:var(--w); }
  .slide .ng path { stroke:var(--bg); stroke-width:2.5; }
  .note { font-size:12px; color:var(--mute); }
  .seed { display:block; width:40px; margin:4px auto 2px; border:2px solid var(--a); border-radius:6px; font-size:14px; font-weight:700; line-height:22px; }
  .state .seed { display:inline-block; margin:0; }
  .state b { white-space:nowrap; }
  .old { background:var(--a); color:var(--bg); }
  .box small { display:block; }
  .state small { display:inline; }
  em { display:block; font-size:12px; font-style:normal; font-weight:700; color:var(--c); }
  .slide svg .new { fill:none; stroke:var(--a); }
  .state, .out { display:flex; align-items:center; justify-content:center; gap:10px; }
  .state small { margin-right:6px; }
  .slide code { display:inline-block; white-space:nowrap; padding:2px 8px; border-radius:5px; border:1.5px solid var(--c); background:none; color:var(--c);
                font:700 13px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace; }
  .p2 code { border-style:dashed; }
  .screen { flex:none; width:90px; height:52px; }
  .p2 .out { border:2px solid var(--w); }
  .slide .p2 .screen, .slide .p2 .loop { stroke:var(--w); }
  .out b, .out strong { display:block; }
  .out strong { color:var(--c); }
  @media (max-width:640px) {
    .slide { padding:8px; gap:8px; }
    h2 { font-size:16px; }
    .cols { grid-template-columns:1fr 1fr; gap:6px 8px; }
    .change { grid-column:1 / -1; order:-1; border:1px solid var(--line); border-radius:6px; padding:2px 4px; }
    .change b, .change i, .change span { display:inline; }
    .change i { font-size:14px; margin:0 5px; }
    .panel { padding:8px 6px; gap:4px; }
    h3 { font-size:14px; }
    .slide .lead { font-size:12px; min-height:34px; }
    .from { gap:4px; }
    .box { font-size:12px; padding:5px 2px; }
    .pic { margin:3px auto 1px; height:22px; }
    .out { flex-direction:column; gap:2px; }
    .state { gap:6px; }
    .state small { margin-right:3px; }
    .seed { width:32px; }
    .ic { width:15px; height:15px; margin-right:2px; }
    .slide code { padding:1px 4px; font-size:12px; }
    .screen { width:72px; height:42px; }
    .out b, .wide { display:none; }
  }
</style>
```

題材 1-1 と同じアプリです。ランダムコンテンツには名前が付いていて、どの名前をいつ見つけたかを、発見記録として残しています。1 件の発見記録は、名前、初めて見つけたときのシード値、日時の 3 つです。ログインすると、発見記録を端末とサーバの間で同期します。

Law を書こうとして、「同じ名前の発見記録が両方にあるとき、どちらを残すか」をどこにも決めていなかったことに気づきました。

```html-embed
<div class="slide">
  <h2>題材 1-2: 発見記録の残し方</h2>
  <table>
    <thead><tr><th>決まって<wbr>いなかったこと</th><th>決めた law</th><th>コード</th></tr></thead>
    <tbody>
      <tr><td>片方の日時が<wbr>分からないとき、<wbr>どちらを残すか</td><td>日時が分からない<wbr>記録を、いちばん<wbr>古いとみなして<wbr>残す</td><td><span class="tag">修正</span></td></tr>
      <tr><td>両方に<wbr>日時があるとき、<wbr>どちらを残すか</td><td>先に同期した<wbr>記録を残す</td><td><span class="tag keep">そのまま</span></td></tr>
    </tbody>
  </table>

</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --a:#1d5fc4; --abg:#eef4fd; --w:#b4530a; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --a:#8ec0ff; --abg:#15263b; --w:#ffbf80; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide h3, .slide p, .slide table { margin:0; padding:0; }
  h2 { font-size:20px; letter-spacing:.02em; }
  .slide table { display:table; width:100%; border-collapse:collapse; font-size:13px; }
  .slide th { font-size:12px; font-weight:400; color:var(--mute); text-align:left; padding:0 8px 4px; border:0; background:none; }
  .slide td { border:0; border-top:1px solid var(--line); padding:8px; vertical-align:middle; background:none; }
  .slide td:nth-child(2) { font-weight:700; }
  .slide td:last-child, .slide th:last-child { white-space:nowrap; text-align:center; }
  .tag { display:inline-block; min-width:56px; padding:2px 6px; border-radius:6px; background:var(--abg); color:var(--a); font-size:12px; font-weight:700; }
  .keep { background:none; border:1px solid var(--line); color:var(--mute); }
  .slide td, .slide th { word-break:keep-all; overflow-wrap:anywhere; }
  .slide td.none { font-weight:400; color:var(--mute); }
  @media (max-width:640px) {
    .slide { padding:8px; gap:8px; }
    h2 { font-size:16px; }
    .slide table { font-size:12px; }
    .slide td { padding:6px 4px; }
    .slide th { padding:0 4px 4px; }
    .tag { min-width:48px; padding:2px 3px; }
  }
</style>
```

- **両方に日時があるとき**: 「先に同期した記録を残す」と決めました。これまでの動きを、law として明記した形です。先に見つけた記録を残すのが理想ですが、そこまでは実装しないことにしました
- **片方の日時が分からないとき**: 日時が分からない記録を残すと決め、コードを直しました。日時が分からないのは、記録の機能を作る前の履歴から復元したものなので、いちばん古いとみなせるためです

### 2 つ目の題材: 将棋の盤の操作

```html-embed
<div class="slide">
  <h2>題材 2: 将棋の盤で駒を自由に動かす操作</h2>
  <div class="scene">
    <p class="lead">玉のいるマスに駒を動かすと、<wbr>玉が盤から消えていた</p>
    <div class="flow">
      <div class="state"><svg viewBox="0 0 94 94" aria-hidden="true"><rect x="2" y="2" width="90" height="90"/><rect class="hi" x="32" y="32" width="30" height="30"/><path d="M2 2v90M2 2h90"/><path d="M32 2v90M2 32h90"/><path d="M62 2v90M2 62h90"/><path d="M92 2v90M2 92h90"/><text x="47" y="24" transform="rotate(180 47 17)">玉</text><text x="47" y="54">金</text></svg><small>動かす前</small></div>
      <div class="arrow"><i>→</i>金を玉の<br>マスへ</div>
      <div class="state"><svg viewBox="0 0 94 94" aria-hidden="true"><rect x="2" y="2" width="90" height="90"/><rect class="hi" x="32" y="2" width="30" height="30"/><path d="M2 2v90M2 2h90"/><path d="M32 2v90M2 32h90"/><path d="M62 2v90M2 62h90"/><path d="M92 2v90M2 92h90"/><text x="47" y="24">金</text></svg><small>動かした後</small></div>
      <div class="box bad"><strong>玉が盤にも<br>持ち駒にもない</strong></div>
    </div>
  </div>
  <table>
    <thead><tr><th>見つかったこと</th><th>決めた law</th><th>コード</th></tr></thead>
    <tbody>
      <tr><td>玉のマスに<wbr>駒を動かすと、<wbr>玉が消える</td><td>玉のいるマスへは<wbr>動かせない</td><td><span class="tag">修正</span></td></tr>
      <tr><td>手番でない側の<wbr>駒を動かしても、<wbr>指し手として<wbr>採点される</td><td>採点するのは、<wbr>手番側の<wbr>ルールどおりの<wbr>手だけ</td><td><span class="tag">修正</span></td></tr>
      <tr><td>どの操作からも<wbr>届かない<wbr>条件分岐がある</td><td class="none">（gap check で発見）</td><td><span class="tag">削除</span></td></tr>
    </tbody>
  </table>
</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --a:#1d5fc4; --abg:#eef4fd; --w:#b4530a; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --a:#8ec0ff; --abg:#15263b; --w:#ffbf80; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide p, .slide table { margin:0; }
  h2 { font-size:20px; letter-spacing:.02em; }
  .scene { background:var(--abg); border-radius:12px; padding:12px; display:flex; flex-direction:column; gap:10px; }
  .lead { font-size:14px; font-weight:700; text-align:center; }
  .lead, .flow, .slide td, .slide th { word-break:keep-all; overflow-wrap:anywhere; }
  .flow { display:flex; align-items:center; justify-content:center; gap:10px; text-align:center; font-size:13px; }
  .box { background:var(--bg); border:1px solid var(--line); border-radius:8px; padding:8px 12px; }
  .box b, .box small { display:block; }
  small { font-size:12px; color:var(--mute); }
  .arrow { font-size:12px; color:var(--a); font-weight:700; }
  .arrow i { display:block; font-style:normal; font-size:22px; line-height:1; }
  .bad { border:2px solid var(--w); }
  .bad strong { color:var(--w); }
  .slide table { display:table; width:100%; border-collapse:collapse; font-size:13px; }
  .slide th { font-size:12px; font-weight:400; color:var(--mute); text-align:left; padding:0 8px 4px; border:0; background:none; }
  .slide td { border:0; border-top:1px solid var(--line); padding:8px; vertical-align:middle; background:none; }
  .slide td:nth-child(2) { font-weight:700; }
  .slide td:last-child, .slide th:last-child { white-space:nowrap; text-align:center; }
  .tag { display:inline-block; min-width:56px; padding:2px 6px; border-radius:6px; background:var(--abg); color:var(--a); font-size:12px; font-weight:700; }
  .keep { background:none; border:1px solid var(--line); color:var(--mute); }
  .state small { display:block; }
  .state svg { width:96px; height:96px; display:block; }
  svg path { stroke:var(--mute); stroke-width:1; fill:none; }
  svg rect { fill:var(--bg); }
  svg .hi { fill:var(--a); opacity:.22; }
  svg text { fill:var(--text); font-size:20px; text-anchor:middle; }
  .slide td.none { font-weight:400; color:var(--mute); }
  @media (max-width:640px) {
    .slide { padding:8px; gap:8px; }
    h2 { font-size:16px; }
    .scene { padding:8px 6px; gap:8px; }
    .lead { font-size:13px; }
    .flow { gap:5px; font-size:12px; }
    .box { padding:6px; }
    .slide table { font-size:12px; }
    .slide td { padding:6px 4px; }
    .slide th { padding:0 4px 4px; }
    .tag { min-width:48px; padding:2px 3px; }
    .state svg { width:72px; height:72px; }
  }
</style>
```

駒を自由に動かして局面を検討できる盤です。操作の列を生成して試すと、不具合が 2 つ見つかりました。どちらも、どう振る舞うべきかを law として決めてから直しています。

Gap check では、どの操作からも届かない条件分岐が見つかりました。不要なコードだったので消しました。

[^purpose]: "Use it with a coding agent to find bugs, tackle difficult changes and build more ambitious software." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L3-L5)
[^motive]: "They make ambitious changes practical: an agent can replace complicated machinery while an independent model verifies the behavior it must preserve." — [TanStack DB 1.0 RC1: Going All In on Oracles](https://tanstack.com/blog/tanstack-db-1.0-rc1-going-all-in-on-oracles)
[^memory]: "The decisions you capture become executable memory for the next agent." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L10-L11)
[^compare]: "The oracle gives the same generated changes to the model and to the real code, and compares what a user would see after each one." — [docs/intro.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/intro.md?plain=1#L27-L29)
[^faults]: "Independent models judge the behavior, and deliberately introduced faults test whether the checks notice failures." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L9-L10)
[^roles]: "You decide the rules; the agent builds checks that explore generated inputs and sequences of operations." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L8-L9)
[^oracle-term]: "The parts that judge production behavior: law, histories, model, driver, and check." — [docs/glossary.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/glossary.md?plain=1#L25)
[^combine]: "It combines property-based testing, model-based testing, fuzzing and mutation testing." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L7-L8)
[^criterion]: "Look for behavior that is easy to break, and whose right answer is simpler to state than the code that produces it." — [skills/oracles-explore/SKILL.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-explore/SKILL.md?plain=1#L261-L262)
[^law]: "law: A promised behavior, stated so that a reader could predict an observation without reading production." — [docs/glossary.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/glossary.md?plain=1#L11)
[^rule]: "Each model rule is one sentence of the law." — [docs/model-styles.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/model-styles.md?plain=1#L9)
[^map]: "For a live query that keeps the ten highest-priority open tasks up to date, the model keeps the tasks in a plain `Map`, filters, sorts, and takes ten." — [docs/intro.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/intro.md?plain=1#L25-L27)
[^second-impl]: "A model can become as hard to trust as production. Do not keep adding state until it is a second implementation." — [docs/guide.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/guide.md?plain=1#L30-L31)
[^node]: "A node owns one rule and the least state needed to predict it." — [docs/guide.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/guide.md?plain=1#L35)
[^small]: "A small model is easier to inspect. It is not correct because it is small." — [docs/guide.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/guide.md?plain=1#L25-L26)
[^combos]: "Oracles can find bugs that example tests miss, because the generator tries the combinations nobody wrote down." — [docs/intro.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/intro.md?plain=1#L36-L37)
[^sequence]: "a cache, a queue, or other state that changes over a sequence of calls" — [skills/oracles-explore/SKILL.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-explore/SKILL.md?plain=1#L275)
[^impact]: "the most important API … code the README's examples and getting-started section show … behavior users see directly, and depend on … a promise stated strongly … a rare edge case that would bring a user's system down when it hits … code that git history shows was fixed more than once" — [skills/oracles-explore/SKILL.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-explore/SKILL.md?plain=1#L265-L273)
[^shape]: "a round trip (parse and serialize, encode and decode, copy and compare) … a cache, a queue, or other state that changes over a sequence of calls … an ordering, timing, or normalization rule" — [skills/oracles-explore/SKILL.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-explore/SKILL.md?plain=1#L274-L276)
[^replace]: "With an oracle in place, an agent can replace the machinery behind a promise (a faster algorithm, less code, a different data structure) while the oracle checks that the promise still holds." — [docs/intro.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/intro.md?plain=1#L42-L44)
[^law-example]: "A cache of capacity `n` keeps the `n` most recently used keys." — [docs/model-styles.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/model-styles.md?plain=1#L45)
[^look-around]: [skills/oracles-explore/SKILL.md の「2. Look around」](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-explore/SKILL.md?plain=1#L247)
[^try]: "Open a coding agent in a project you know well and paste this prompt:" — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L19-L27)
[^suggest]: "Pick a part to investigate, or ask the agent to suggest one." — [docs/try-oracles.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/try-oracles.md?plain=1#L12)
[^spots]: "Present two or three spots, a short paragraph each: what the code seems to promise, where that is stated, why a bug there would matter, and why it would make a good oracle. Recommend one, and stop for their choice." — [skills/oracles-explore/SKILL.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-explore/SKILL.md?plain=1#L285-L287)

:::message
**下書き: 章立て案**（本文を書く前の骨子です。決まったら消します）

方針: TypeScript だけで TanStack Oracles を使った話。題材は個人開発の Web アプリだが、**アプリの名前は出さない**。
Rust に当てた話は別の記事（`tanstack-oracles-rust-mutant-schemata.md`）で、最後にリンクする。

1. はじめに: 小さなアプリの「端末が固まる」不具合から
2. 不具合の中身: 4 つの条件が重なった無限ループ
3. まず fast-check で: 規則をフックから純関数に出す
4. TanStack Oracles を試す: law・model・gap check
5. 見つかったもの 1: 届かないコード
6. 見つかったもの 2: 同期で発見の半分近くが消えていた → 約束を決め直す
7. gap check は 1 パッケージしか壊せない → 規則を 1 か所に寄せる
8. 使ってみて困ったこと（0.0.1・preview）
9. 性質テストと oracle の違い（使い分け）
10. まとめ

公開の前に決めること:
- [ ] アプリをどこまで説明するか（「生成した〇〇を集めて、ログインすると端末間で同期する」程度に留めるか）。機能の固有名詞（コレクションの呼び名など）は出さない
- [ ] 0.0.1 で困ったことは、Oracles 側に報告済みの内容と合わせるか（手元のフィードバックのメモは未送信）
- [ ] 本番の動きを変えた（6 章）ことを、利用者への影響としてどう書くか
- [ ] 2 つ目の題材（将棋の棋譜解析アプリ）のアプリ名・リポジトリを出すか（公開リポジトリなのでリンクできる）。この記事に入れるか、別記事に分けるか
- [ ] 0.0.7 の振る舞い（所有を呼び出しから辿る・crashed）の説明が公式の文書と合っているか

図の案:
- 2 章: 4 つの条件が重なって `while (!result)` に落ちるまでの流れ（mermaid の flowchart）
- 6 章: 2 台の端末とサーバの同期で、早い発見が消える順序（シーケンス図）
- 7 章: 規則がクライアントとサーバに 2 つあった形 → 共有のパッケージに 1 つの形（前後の図）
- 9 章: 性質テストと oracle の比較表
:::

## はじめに

- 個人開発の小さな Web アプリ（ブラウザで遊ぶもの。ログインすると、集めた記録を端末間で同期する）
- 「iOS の Chrome で、長く放置したタブから再ログインすると、読み込みが終わらず端末が熱くなる」という不具合から始まった
- 直した後、「同じ種類の不具合をどう防ぐか」を考えて、fast-check → TanStack Oracles と進んだ。その途中で、**同期の約束そのものが決まっていなかった**ことに気づいた

## 不具合の中身: 4 つの条件が重なった無限ループ

- 本番のログ: ログインの callback の後に `GET /` が来たきり、API への呼び出しが無い → JS が最初の描画の中で固まっている
- 重なった 4 つ
  1. 長く放置したタブでは localStorage が消えていた（WebKit は操作の無いサイトのデータを消す。推定）
  2. 復元したタブの URL に seed が残り、「履歴が無い端末でシェアの URL を開いた」扱い → 空の履歴が保存される
  3. ログインの戻り先が seed の無い `/` → 表示する seed が `seeds[-1]`、つまり `undefined`
  4. `undefined` から生成すると乱数が NaN になり、生成が毎回失敗 → `while (!result)` が終わらない
- 直したこと: 空の履歴は「履歴が無い」と同じに扱う / 整数でない seed は `RangeError` で拒む（固まって発熱するより、例外で止まる方がよい）/ ログイン後は今の URL に戻す

## まず fast-check で

- 原因は「表示するものは必ず 1 つに決まる」という不変条件を守る場所が無かったこと。規則が React のフックの中にあると、React を動かさずには確かめられない
- 遷移の規則（もどる・つぎ・読み直し）を `transition(state, event)` の純関数に出し、乱数はイベントに入れて外から渡す
- 性質を 6 つ: 起動時の状態（localStorage の中身と URL を本物の初期化関数に通したもの）と操作の列を生成する
- **教訓: 修正を戻しても、最初は通ってしまった**
  - 空の履歴が生成されるのは数 %。「空の履歴 + URL に seed なし」を 100 回で引けなかった
  - 生成器に境目の状態の重みを付けたら、5 回続けて落ちた
  - 性質を足すときは、修正を戻して**何回か続けて**落ちることを確かめる

## TanStack Oracles を試す

- 性質テストで不安だったのは「その性質の根拠がコメント頼み」なこと
- Oracles で書くと:
  - law: 約束の文と、その根拠（設計文書の節・所有者の決定）
  - model: 約束だけで書いた素朴な実装と比べる
  - histories: 生成した履歴に加えて、名前を付けた履歴（constructed）と、届くべき状態（states）
  - gap check（`oracle-gaps`）: 本番のコードを 1 か所ずつ壊し、どの law も気づかない改変を gap として報告

<!-- TODO: 最小の oracleProperty の例を、同期の oracle から短く抜く（law の statement・authority が見える形で） -->

## 見つかったもの 1: 届かないコード

- 履歴の「つぎ」に、どの経路からも届かない `slice` が残っていた。gap check で、それを壊しても誰も気づかないことから分かった
- 消した（振る舞いは同じ）

## 見つかったもの 2: 同期で発見の半分近くが消えていた

- 題材: 端末とサーバの記録の同期。同じ名前の記録が両方にあるとき、どちらを残すか
- law を書こうとして、「どちらを残すべきか」が文書に無いと気づいた
- probe（2 台・名前 6 個・同期の順をランダムに 10,000 回）: 両方にある名前 14,891 件のうち **6,962 件（47%）で、早い方の発見が残らない**
- 所有者（自分）として決め直した
  - 同じ名前が両方にあるときは「先に同期した方を残す」（今までどおりの動きを、約束として明記）
  - 日時不明の記録は、どの日付の記録より古いとみなす（**本番の動きを変えた**）
- 日時不明の law は、直す前のコードで落ちる（RED）ことを確かめてから直した
- gap check: 154 改変、147 killed、0 gaps（7 件は law の範囲外の小さなガード関数）

<!-- TODO: 「早い方が残る」を選ばなかった理由。端末の時計を信じるかどうか、の話を 1 段落 -->

## gap check は 1 パッケージしか壊せない

- 規則がクライアント（Vite の SPA）とサーバ（DB の層）に、同じものが別々に書かれていた
- `oracle-gaps` は 1 つのパッケージの中しか壊せない（0.0.1 の仕様）。別パッケージのサーバ側の関数は、呼べるが壊せない
  - `--source ../database/merge.ts` は「outside the package」で拒まれる
  - リポジトリのルートを package にすると、pnpm がルートに vitest を置かないので見つからない
- 規則を共有のパッケージに 1 つだけ置き、両方がそれを使う形にした → 共有のパッケージでも gap check（12 改変、12 killed）
- テストのための構成変更だが、「同じ規則が 2 か所にある」こと自体が不具合の種だったので、結果としてよかった

## 使ってみて困ったこと（0.0.1・preview）

- 動く最小の oracle file の例が文書に無い（型定義を読むことになる）
- 自分で書く改変（`--mutants`）のファイル形式が、スクリプトの冒頭コメントにしか無い
- `owns` を定数にまとめて共有すると、gap check が「literal list でない」と拒む。lint では捕まらず、gap check を回すまで気づけない
- 組み込みの bounded work（止まらない改変を止める law）が、動きの変わらない改変まで kill と数えることがあった。0 gaps の中に bounded work だけの kill が混ざっていた（別の記事の題材で、Rust に移して測り直したときに分かった）

## 2 つ目の題材: 将棋の棋譜解析アプリの盤（0.0.1 → 0.0.7）

<!-- 章立て案（2026-12-12）。上の同期の話の後に「もっと状態の多い UI に当てたら」として続ける。分量が多ければ別記事に分ける -->

### どんな盤か
- 棋譜を解析して見るアプリの盤。1 つの盤のロジック（検討セッション）を、3 つの画面が別々の作法で使う
  - 棋譜の詳細: 自由に駒を動かせる検討盤（手順・戻す / 進める・読み筋の再生）
  - 出題（次の一手・詰将棋）の解く前: 指せる手だけを受け付け、指したらサーバに判定を頼む
  - 出題の解いた後: 検討盤に戻る
- 状態が多い: 選択（盤の駒・持ち駒）、成 / 不成の選択待ち、読み筋の再生中、判定待ち、エンジンの準備待ち、2 段の「答えを見る」

### 1 段目: 盤のロジック 1 ファイルに law 7 つ
- law: 駒は失われない / 採点はルールどおりの手だけ / 手順は一本道 / 効かない操作は何も積まない / ルールのモード / 成り方 / 選択は 2 段
- 履歴は「操作の文法」（手番側の n 番目の駒・選択の n 番目の行き先・玉のマス）で書き、resolve でマスに落とす → 生成した操作の多くが意味のある操作になる
- 見つかったもの: 自由編集で玉の上に駒を動かせた（玉が消える）/ 手番でない側の駒を動かした「調整」が採点されていた → どちらも所有者が決めて直した（law の authority に決定として残る）
- 届かない守りを gap check で見つけて消した

### 2 段目: 画面ごとの棚卸しで、決まっていないことが見つかった
- 画面ごとに盤の振る舞いを表にしたら、ボタンとキーで手送りの行き先が違う・解析の更新で検討が黙って捨てられる、などが出てきた
- 4 つを決めて直した。1 つは実機で触って取り消した（◀ ▶ は本筋を送る。分岐の中はキーと読み筋のボタン）
  - → oracle は「決めたことを守らせる」道具で、決めること自体は人がする。実機の感触は oracle では分からない
- 手送りの振り分けを純関数に出して law 2 つ

### 3 段目: 画面ごとの状態機械を「殻」と「持ち主」に分ける
- 画面ごとに React のコンポーネントの中に散らばっていた状態遷移を、共通の盤の殻（手順・再生・手送り）と、画面ごとの持ち主（出題の流れ: 判定・記録・答えを見る）に分けた
- 殻の oracle が、出題の画面で検討中扱いになって盤が作り直されないずれを見つけた
- 出題の流れの oracle: 記録は 1 問 1 回 / 盤は判定に従う / 答えを見るは 2 段
- gap check で「画面が出さない操作への守り」が届かないと分かり、守りを外して前提を JSDoc に書いた（届かないコードを消すか、前提として書くか）

### 4 段目: 0.0.7 に上げたら、model の作り方の誤りが見えた
- 公式の記事・チェックリストを読み直す: model は本番の機構を import しない（ORC-002）
- 上の層の model が、下の層の本番（盤のロジック・殻）を「検査済みの部品」として呼んでいた。0.0.7 の gap check は所有を呼び出しから辿るので、下の層を壊すと上の層の model ごと落ち、「crashed」の gap として出た
- 直し方
  - 殻: 盤の規則を差し込む形（`BoardRules<S>`）にし、oracle にはテスト用のおもちゃの盤を渡す → 殻の組み立てだけを見る
  - 出題の流れ: 履歴を「どの手を指すか」の粒度にして、盤のタップへの変換は driver に任せる。model は共有パッケージ（将棋の規則）だけで組める
  - 画面がつなぐ規則の表（`STUDY_RULES`）は、盤のロジックの oracle の driver が使う形で検査する
- 結果: crashed は 0、gap は盤のロジックの防御的な守り 4 つだけ（23 → 4）
- 教訓: 「本番を部品として使う model」は、楽をしたくて選んでいた。書き直してみると、履歴の粒度を上げれば model は小さく済んだ

<!-- TODO: 数字の表（ファイルごとの mutant / killed / gap。0.0.1 と 0.0.7） -->
<!-- TODO: おもちゃの盤の BoardRules を短く抜く -->

### どんな対象が向いていたか
- 向いていた
  - 状態が多く、操作の順番で結果が変わるもの（盤の選択・成りの選択待ち・再生・判定待ちの組み合わせ）。手で例を書くと組み合わせを取りこぼす
  - 約束が「決め事」のもの（記録は 1 問 1 回・答えを見るは 2 段）。authority に設計文書の節や決定を書く場所がある
  - 純関数（`step(state, event)`）に出せるもの。出せないなら、まず出す（それ自体が設計の改善になった）
  - 期待値を別の素朴な形で書けるもの（手順を「確定した手 + 確定前の 1 手」で持つ、など）
- 向いていなかった / 注意
  - 見た目・実機の感触（◀ ▶ の行き先の好みは触るまで分からなかった）
  - 規則そのものが複雑で、model が本番と同じ量になるもの（盤のロジックの model は 400 行ほど）。土台（共有パッケージの将棋の規則）を信頼する範囲を決めて、そこから上だけを書く
  - 層を重ねるとき、上の model が下の本番を呼ぶと独立でなくなる → 差し込める形にするか、履歴の粒度を上げる

## 性質テストと oracle の使い分け

| | fast-check の性質テスト | TanStack Oracles |
|---|---|---|
| 約束の書き方 | テストのコード（根拠はコメント） | law の文 + 根拠（文書・決定） |
| 正しさの基準 | 性質（不変条件） | 独立した model との比較 |
| 必ず回す入力 | 自分で例を書く | constructed と、届くべき状態の宣言 |
| 検査の死角 | 修正を戻して手で確かめる | gap check が自動で報告 |

- 小さな純関数の不変条件なら性質テストで十分。約束が「決め事」（どちらを残すか）なら、根拠を書く場所がある oracle の方が向く
- 向いていない: 入力が有限で出力が表として決まる処理（seed からの生成など）→ ゴールデンテスト

## まとめ

- 不具合を直すだけで終わらせず、「同じ種類をどう防ぐか」から始めると、約束が決まっていない所が見つかる
- oracle を書こうとすると、law の根拠が要る。根拠が無いところが、決め直すべきところだった
- 次: 同じ oracle を Rust に移したコードにも当てた話（別の記事へのリンク）

<!-- generated: src/articles/tanstack-oracles-personal-app.md sha256:537b70d71d26c9830110746855a9cacb7aad38a566588671ea19c8abf171d0ac（直接編集しない） -->
