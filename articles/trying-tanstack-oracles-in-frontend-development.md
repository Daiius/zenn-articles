---
title: "TanStack Oracles をフロントエンド開発で試した話"
emoji: "🏛️"
type: "tech" # tech: 技術記事 / idea: アイデア
topics: ["tanstack", "tanstackoracles", "typescript", "test", "frontend"]
published: false
publication_name: "chot"
---

## TanStack Oracles って何？
@[card](https://tanstack.com/oracles/latest)

「こう振る舞うべき」という約束（law）を人間が決め、それを元に正しい答えを計算する小さなプログラム（model）を主に AI が作成し、検査対象のコードが law を守っているかを確かめるテストの道具です。

不具合を見つけることに加えて、**コーディングエージェントに難しい変更を任せやすくする**ことも、公式が挙げる目的の 1 つです[^purpose]。たとえば TanStack DB の開発者は、守るべき振る舞いを model で確かめながら、エージェントが複雑な内部の仕組みを差し替えられる、と書いています[^motive]。決めた振る舞いは law や model として残るので、次に作業するエージェントにも引き継がれます[^memory]。

### どんな仕組みか？

Law はたとえば「容量 n のキャッシュは、最近使われた n 個のキーを保つ」[^law-example]のような、人が読める短い文で書かれた「検査対象に守らせたい性質」です。

検査対象のコードが law を守っているかは、先ず入力を自動で大量に作り → その 1 つ 1 つを model と検査対象のコードの両方に与えて → 結果が一致するかで確かめます[^compare]。この law・model・比較など、正しさの判定に使う部品の一式が oracle です[^oracle-term]。テストの結果が正しいかを判定する仕組みを指す、以前からある用語 "test oracle" に由来します[^test-oracle]。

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
  .box { background:var(--a1bg); flex-direction:row; justify-content:flex-start; gap:10px; text-align:left; }
  .card svg { height:44px; flex:none; }
  .box svg { height:40px; width:108px; }
  .box { padding-left:16px; }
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
  .b1, .b2 { z-index:1; margin-right:-10px; }
  .chip { z-index:1; align-self:center; margin:0 10px; padding:3px 6px; border-radius:6px; background:var(--bg); border:1px solid var(--mute);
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
  .gen > .tech i { padding:0 4px; }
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
  .box { background:var(--a1bg); flex-direction:row; justify-content:flex-start; gap:10px; text-align:left; }
  .card svg { height:44px; flex:none; }
  .box svg { height:40px; width:108px; }
  .box { padding-left:16px; }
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
  .res::before { content:""; position:absolute; left:50%; top:40px; bottom:72px; width:2px; margin-left:-1px; background:var(--mute); opacity:.5; }
  .b1, .b2 { z-index:1; margin-right:-10px; }
  .chip { z-index:1; align-self:center; margin:0 10px; padding:3px 6px; border-radius:6px; background:var(--bg); border:1px solid var(--mute);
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

Law を決めるのは人で、検査を組み立てるのはコーディングエージェント、という分担が想定されています[^roles]。

### 導入すると、どこに何が入る？

公式が案内している始め方は、コーディングエージェントにプロンプトを 1 つ貼ることです[^try]。エージェントがスキルの手順に沿って、足りないパッケージの導入 → 対象の調査 → law の提案 → 検査の作成までを進めます。

```html-embed
<div class="slide">
  <h2>導入すると、どこに何が入るか</h2>
  <section class="try">
    <h3>まず試すとき</h3>
    <div class="box">
      <p><code>node_modules/<wbr>@tanstack/oracles/</code><small>npm パッケージ</small></p>
      <ul>
      <li><div><code>skills/</code><small>エージェントの手順書</small></div><i></i><span>エージェントが読んで<wbr>作業を進める</span></li>
      <li><div><code>oracleProperty</code><small>検査を登録する関数</small></div><i></i><span>下のテストで使う</span></li>
      <li><div><code>oracle-gaps</code><small>コマンド</small></div><i></i><span>検査と gap check を<wbr>実行する</span></li>
      </ul>
    </div>
    <div class="box">
      <p><b>テストの置き場所</b></p>
      <ul>
      <li><div><code>*.oracle.test.ts</code><small>law・model・比較など</small></div><i></i><span>エージェントが書き、<wbr>Vitest の上で動く</span></li>
      </ul>
    </div>
  </section>
  <section class="keep">
    <h3><b>＋</b>続けて使うとき</h3>
    <div class="box">
      <ul>
      <li><div><code>AGENTS.md</code><small>oracle の扱い方</small></div><i></i><span>次に作業する<wbr>エージェントが読む</span></li>
      <li><div><b>ESLint の設定</b><small>oracle 用の規則</small></div><i></i><span>oracle の書き方の<wbr>誤りを見つける</span></li>
      </ul>
    </div>
  </section>
</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --base:#e4eaf1; --a:#1d5fc4; --abg:#eef4fd; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --base:#1b2530; --a:#8ec0ff; --abg:#15263b; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide h3, .slide p, .slide ul, .slide li { margin:0; padding:0; list-style:none; }
  h2 { font-size:20px; letter-spacing:.02em; }
  section { border-radius:12px; padding:8px 10px 10px; display:flex; flex-direction:column; gap:8px; }
  .try { background:var(--abg); } .keep { background:var(--base); }
  .slide h3 { font-size:15px; text-align:center; color:var(--a); }
  .slide .keep h3 { color:var(--text); }
  .keep h3 b { font-weight:400; margin-right:2px; }
  .box { background:var(--bg); border:1px solid var(--line); border-radius:10px; padding:6px 12px; font-size:13px; }
  .box p { padding-bottom:4px; display:flex; flex-wrap:wrap; align-items:baseline; gap:0 10px; }
  .slide code { padding:0; background:none; color:inherit; font:700 13px ui-monospace,SFMono-Regular,Menlo,Consolas,"Noto Sans JP",monospace; }
  .box small { font-size:12px; color:var(--mute); }
  .box li { display:grid; grid-template-columns:1fr 34px 1fr; align-items:center; padding:5px 0; }
  .box li { padding-left:14px; }
  .box p + ul li { border-top:1px solid var(--line); }
  .box ul li + li { border-top:1px solid var(--line); }
  .box li div { display:grid; grid-template-columns:142px 1fr; align-items:baseline; }
  .box li i { display:flex; align-items:center; padding-right:10px; color:var(--mute); }
  .box li i::before { content:""; flex:1; height:2px; background:currentColor; }
  .box li i::after { content:""; border-left:7px solid currentColor; border-top:5px solid transparent; border-bottom:5px solid transparent; }
  .box li span { word-break:keep-all; overflow-wrap:anywhere; }
  .box small { word-break:keep-all; overflow-wrap:anywhere; }
  @media (max-width:640px) {
    .slide { padding:8px; gap:6px; }
    h2 { font-size:16px; }
    section { padding:6px; gap:6px; }
    .slide h3 { font-size:14px; }
    .box { padding:4px 8px; font-size:12px; }
    .slide code { font-size:12px; }
    .box li { grid-template-columns:1.1fr 22px 1fr; padding:4px 0; }
    .box li { padding-left:6px; }
    .box li div { grid-template-columns:1fr; }
    .box li i { padding-right:5px; }
  }
</style>
```

スキル（`SKILL.md`）は、対象を探す、検査を設計する、レビューする、といった作業ごとの手順書です。npm パッケージに同梱されています。検査の実行には Vitest と fast-check も使うので、無ければ一緒に入ります[^install]。

試した結果を残して使い続けると決めたら、`oracles-setup` というスキルで残りの設定をします[^setup]。`AGENTS.md`（または `CLAUDE.md`）に oracle の扱い方が追記され、次に作業するエージェントも同じ進め方に沿えるようになります。

### Oracle ファイルはどんな構成？

検査は `*.oracle.test.ts` に書かれます。中身は `oracleProperty` に law・入力の生成・model・driver・check を別々の部品として渡す形です[^parts]。

後半で紹介する 1 つ目の題材のファイルから、骨組みだけを抜き出したものを折り畳みの中に示します。
Law や model の定義 + fast-check の入力自動生成の仕組み + vitest テストケース自動生成関数、といったところです。

:::details 生成される *.oracle.test.ts の概要
```ts
import fc from 'fast-check'
import { differs, oracleProperty, pass, type Observation } from '@tanstack/oracles'
import { resolveInitialHistory } from '../initialHistory' // 検査対象のコード

// 入力の生成: 起動時の状態（記録と URL のシード値）と、その後の操作の列
const historyArb = fc.record({ /* 略 */ })

// Model: 入力だけから、表示するシード値を予想する。検査対象のコードは呼ばない
const model = (plan: Plan): Expected => { /* 略: 実例は後半の題材の節に載せます */ }

// Driver: 検査対象のコードを実際に呼び、結果を記録する
const driver = (plan: Plan, observe: (checkpoint: string, value: unknown) => void) => {
  const state = resolveInitialHistory(/* 略 */)
  observe('step 0', /* 略: 表示するシード値 */)
  // 略: 操作を 1 つずつ適用し、そのたびに記録する
}

// Check: 記録と model の予想を比べる。Law 違反を報告できるのはここだけ
const check = (plan: Plan, observations: ReadonlyArray<Observation>, expected: Expected) => {
  // 略: 食い違いがあれば differs(...) の結果を返す
  return pass
}

// Vitest のテストを自動で登録する（describe や test は自分で書かない）。
// 各テストが入力を生成し、1 件ごとに driver → model → check を呼ぶ
oracleProperty({
  id: 'history-one-content',
  // この oracle が受け持つコード。Gap check はここを壊して試す
  owns: ['src/lib/initialHistory.ts#resolveInitialHistory'],
  law: {
    statement: 'どの起動時の状態と操作の列についても、表示するシード値は model の予想する整数に一致する。',
    authority: '2026-12-09 の決定: 空の記録は記録が無いのと同じに扱い、表示するコンテンツを必ず 1 つに決める',
    limits: 'localStorage・URL・React との接続は見ない。',
  },
  histories: {
    arbitrary: historyArb,
    runs: 100, // 生成する入力の数
    fixedSeeds: [20261209], // 毎回同じ入力を再現するための乱数の種
    constructed: [/* 略: 必ず試す入力 */],
    states: [/* 略: 入力が到達すべき状態 */],
  },
  model,
  driver,
  check,
  // 略: resolve、reached、calibrations
})
```
:::

`law` には約束の文（`statement`）に加えて、その約束の出どころ（`authority`）と、この検査では確かめていないこと（`limits`）も書きます。普通の Vitest のテストファイルなので、`vitest` でそのまま実行できます。Model の例は後半の題材ごとに載せます。

> 引用の原文は、TanStack DB の開発者のブログ記事[^motive]を除いて、すべて `@tanstack/oracles` 0.0.7（2026-12-11 公開）の同梱文書からです。日本語は私の要約です。

## TanStack Oracles、どこにどう使えるの？

Law、model、oracle といった概念を押さえても、**「じゃあフロントエンド開発ではどこに使えるの？」と言われるとピンと来づらい印象です。**

そこで公式ドキュメントやスキルの記述を確認しつつ、個人開発の Web アプリケーションを題材に適用してみて、どんな対象に向いていると感じたかを書いてみます。

## 公式ドキュメント・スキルの記述

エージェントが検査の対象を選ぶときの手順を見てみます。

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
      <b>順序や<wbr>タイミングに<wbr>規則がある</b>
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
  .card b { font-size:14px; word-break:keep-all; overflow-wrap:anywhere; }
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

基準は 1 文にまとめられています[^look-around]。壊れやすく、コードが込み入っており、それでも何が正しい答えかは簡単に言える振る舞いを探す、というものです[^criterion]。

より具体的な 3 パターンも紹介されています[^shape]。

- 変換して戻したりコピーしたりしても、元と同じ内容になる（パースとシリアライズ、エンコードとデコード、コピーと比較）
- 何度も呼び出すうちに、状態が変わっていく（キャッシュ、キューなど）
- 順序、タイミング、正規化に規則がある

この記事の後半ではこのうち 2 つについて実際に当ててみた例を書きます。

- **何度も呼び出すうちに、状態が変わっていく**
  - 将棋の盤編集・棋譜再生を兼ねた画面で、指した手順を進めたり戻したりする部分（2 つ目の題材）
- **順序、タイミング、正規化に規則がある**
  - 保存した履歴を読み直して、起動時に表示するコンテンツを決める部分（1 つ目の題材）

対象の性質とは別に、oracle を用意しておくと進めやすくなる作業も 1 つ書かれています。実装の差し替えです。Oracle があれば、law を守っているか検査しながら、コードの中身を差し替えられます（より速いアルゴリズムや、別のデータ構造にするなど）[^replace]。

## 適用しやすく感じた箇所

ここから先の 3 つは個人開発の Web アプリに適用して感じたことです。公式の基準と重なる部分が多いですが、より具体的に表現してみます。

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
    .cols { gap:6px; padding:0; }
    .panel { padding:8px 6px; gap:6px; }
    h3 { font-size:13px; gap:5px; word-break:keep-all; overflow-wrap:anywhere; }
    .no { width:18px; height:18px; font-size:12px; line-height:18px; }
    .art { padding:8px 0; }
    .gap { flex-direction:column; gap:4px; }
    .vs { transform:rotate(90deg); line-height:1; }
    .side svg { height:32px; max-width:100%; }
    .side br { display:none; }
    .causes li { min-height:0; gap:4px; align-items:flex-start; }
    .causes svg { width:16px; height:16px; }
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

公式の基準にあった「何が正しい答えかは簡単に言える」の、簡単に言えるものが law です。Law は本番のコードを読まなくても結果を予想できるように書いた約束の文です[^law]。

Model は law から作ります。Law の 1 文が model の規則 1 つに対応します[^rule]。Law を短い文で言えれば、model も単純になります。

経験的に向いていそうと思ったのは、law には現れない要求（速さ、保存先、フレームワークとの接続など）に応えるために、コードが複雑になっているものです。Model はそうした要求を無視できるので、単純に書けます。

具体的な例を折り畳みの中で挙げてみています。

:::details コードが複雑になる具体的な原因の例...
#### ・パフォーマンスのため工夫をしている（公式の例）

公式の文書が挙げている例です。優先度の高い未完了のタスクを 10 件、常に最新に保つ機能に対して、model はタスクを素の `Map` に持ち、絞り込み、並べ替えて、先頭の 10 件を取るだけです[^map]。

本番は更新のたびに全件を並べ直さずに済ませる工夫で込み入りやすい部分と言えそうです。Model は速さを気にしなくてよいので、毎回全件を見る素直な書き方で済みます。

---

#### ・フレームワークやデータ保存先の作法に合わせている
実装がフレームワークやデータ保存先の都合に沿って書かれているものです。この記事の 1 つ目の題材では、React のフックの中で localStorage と URL から現在の状態を組み立てる際に考慮漏れがあり、本番で不具合が起きていました。

Model はフックも localStorage も URL も持たず、素のデータだけで書けます。そのためにはまず規則をフックの外へ出す必要がありました。

---

#### ・1 つの画面に複数機能の状態が同居している

1 つの振る舞いが別の状態と絡みながら実装されているものです。2 つ目の題材の将棋の盤では、指した手順が駒の選択や読み筋の再生と一緒に動いていました。

Model はその振る舞いに関わる状態だけを持てば済みます。

公式の文書にも、これに当たる注意があります。Model は本番と同じくらい信頼しにくいものになりうるので、2 つ目の実装になるまで状態を足し続けてはいけない、という内容です[^second-impl]。

対処として挙げられているのは、law ごとに model を分けることです。1 つの law に、それを予想するのに要る最小の状態だけを持たせます[^node]。

ただし、小さければ正しいとは書いていません。小さい model は点検しやすいだけです[^small]。
:::

### 取りうる状態や出力のパターンが多く、人がテストケースを網羅しきれない箇所

公式の文書は、例を書くテストが見逃す不具合を見つけられる理由として、誰も書き出さなかった組み合わせを生成器が試すことを挙げています[^combos]。

先に挙げた公式のパターンでは、「何度も呼び出すうちに、状態が変わっていく」が近い項目です[^sequence]。

経験的に当てはまりそうな気がするのはこの例です：

- 端末とサーバの記録と同期。別の端末・タブが異なるデータを先に同期したら？ 同じ id の記録が両方にあったら？ 日時が分からなかったら？といった個別パターン + その組み合わせ全パターン
  - Model には場合ごとの答えを短く書けます。一方、実装がすべての場合で正しく振る舞うかは、読んでも把握しきれないかもしれません

## 実際にフロントエンド開発で当ててみた例

個人開発の Web アプリ 2 つから、1 つずつ取り上げます。TanStack Oracles を下記の部分に導入することで、**見落としていたバグと不要な処理が見つかりました**。

### 1 つ目の題材: 起動時のランダムコンテンツの決定

表示に使う状態が localStorage、URL、React の state に分かれているアプリで、特定の条件で無限ループが発生する状況でした。
それぞれのデータが欠けていたり、食い違ったりしたときにどうするかのパターンを網羅できていませんでした。

```html-embed
<div class="slide">
  <h2>題材 1: 起動時のコンテンツの決定</h2>
  <div class="cols">
    <section class="panel p1">
      <h3>こんな機能</h3>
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
      <h3>見つかったバグ</h3>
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
  .state { gap:6px; white-space:nowrap; }
  .state small { margin-right:4px; }
  .slide code { display:inline-block; white-space:nowrap; padding:2px 6px; border-radius:5px; border:1.5px solid var(--c); background:none; color:var(--c);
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

対象の Web アプリはシード値からランダムなコンテンツを生成して画面に 1 つずつ表示するものです。同じシード値からはいつも同じコンテンツができます。これまでに表示したシード値は localStorage に記録し、現在のシード値は URL にも入れています。

起動時はこの 2 つから表示するシード値を決めます。記録が空で URL にもシード値が無いと、表示するシード値が `undefined` になり、それを受け取った生成処理が無限ループになっていました。単純なテストケースの漏れですが、機能追加の際にこの組み合わせが起こりうる状況となってから、約 10 か月気づかないままでした。

修正前のコードから該当する部分を抜き出すと次のとおりです。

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

TypeScript は配列の範囲外を読む場合も、既定では要素の型（ここでは `number`）とみなします。`tsconfig.json` で `noUncheckedIndexedAccess` を有効にすれば、型が `number | undefined` になり、型チェックでも気づけます。

この設定は `strict` には含まれないので、別に指定が必要です。このアプリは Vite の `react-ts` の雛形から始めましたが、雛形には入っておらず、気づかないままでした（2026 年 12 月時点の雛形にも入っていません）。TypeScript 5.9 の `tsc --init` で作る `tsconfig.json` では、有効になっています。
:::

仮に型チェックで気づけたとしても、分かるのは `undefined` になりうることまでです。そのとき何を表示すべきかは、law として決める必要がありました。

直した後に、「表示するコンテンツは必ず 1 つに決まる」を law にして、起動時の状態と操作の列を生成する検査を用意しました。

```html-embed
<div class="slide">
  <h2>題材 1 で見つかったこと</h2>
  <table>
    <thead><tr><th>見つかったこと</th><th>決めた law</th><th>コード</th></tr></thead>
    <tbody>
      <tr><td>表示する<wbr>コンテンツが<wbr>決まらず、<wbr>画面が固まる</td><td>どの状態から<wbr>始めても、<wbr>表示する<wbr>コンテンツは<wbr>必ず <wbr>1&nbsp;つに<wbr>決まる</td><td><span class="tag">修正</span></td></tr>
      <tr class="plus"><th colspan="3"><b>＋</b>Gap check で発見した<wbr>不要な処理</th></tr>
      <tr class="gap"><td>現在の位置より<wbr>新しい記録を<wbr>切り捨てる処理</td><td>追加は<wbr>いつも最新の<wbr>位置なので、<wbr>切り捨てる<wbr>記録が無い</td><td><span class="tag">削除</span></td></tr>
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
  .slide .plus th { border-top:1px solid var(--line); color:var(--a); font-size:15px; font-weight:700; text-align:center; padding:4px 8px; }
  .plus b { display:block; color:var(--text); font-size:16px; font-weight:400; line-height:1.2; }
  .slide .gap td { color:var(--a); }
  .slide .gap td:nth-child(2) { font-weight:400; }
  .slide .gap td:nth-child(2) { font-weight:400; }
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

Model のうち、起動時に表示するシード値を予想する部分は次のとおりです。

:::details 題材 1 の model 定義
```ts
// step(記録, 記録の中の位置, シェアされたシード値, 新しく生成したか, 当てはまった規則の名前)
const initial = (plan: Plan): Step => {
  const { kind, value } = plan.stored
  const has = kind === 'ok' && value.seeds.length > 0 // 読めて、空でない記録がある

  // URL のシード値が記録の中にある → 記録の位置のまま表示する
  if (has && plan.urlSeed !== null && value.seeds.includes(plan.urlSeed))
    return step(value.seeds, value.currentIndex, null, false, 'url-in-history')
  // URL のシード値が記録に無い → シェアされたコンテンツとして表示し、記録は変えない
  if (has && plan.urlSeed !== null)
    return step(value.seeds, value.currentIndex, plan.urlSeed, false, 'opened-shared')
  // URL にシード値が無い → 記録の位置のコンテンツを表示する
  if (has) return step(value.seeds, value.currentIndex, null, false, 'opened-history')

  // ここから下は、記録が無い・読めない・空の場合
  if (plan.urlSeed !== null) return step([], -1, plan.urlSeed, false, 'opened-shared-no-history')
  // 記録も URL のシード値も無い → 新しく引いたシード値 1 件で始める
  return step([plan.initialDraw], 0, null, false, 'opened-fresh')
}
```
:::

Model は特別な仕組みではなく、law を場合分けとして素直に書いた普通の関数です。検査対象のコードは呼ばず、入力だけから答えを出します。見落としていたのは、最後の行の場合（記録も URL のシード値も無い）です。

なお、この部分に限ると、直した後の本番の関数も同じ 5 つの場合分けで、model とほぼ同じ形です。Model がいつも本番よりずっと短くなるわけではありません。その場合でも、law から別々に書いた 2 つを大量の入力で突き合わせることに意味があります。

そのうえで、起動時の修正だけを元に戻して試した結果が次のとおりです。

- **ランダムに生成した入力だけの場合**: 100 件ずつの検査を、乱数を変えて 40 回走らせると、13 回で law 違反を検出しました。1 回あたり約 3 割なので、10 回走らせれば、一度も検出できない確率は約 2% まで下がる計算です
- **この組み合わせを、必ず試す入力として登録した場合**: 毎回検出できます。再発を防ぐため、今はこちらも入れています

人が「記録が空で、URL にもシード値が無い場合」を思い付いていなくても、law と生成の範囲を決めておけば、検査を繰り返すうちに見つけられる、という例です。

### 2 つ目の題材: 将棋の盤で駒を自由に動かす操作

```html-embed
<div class="slide">
  <h2>題材 2: 将棋の盤で駒を自由に動かす操作</h2>
  <div class="cols">
    <section class="panel p1">
      <h3>こんな機能</h3>
      <div class="box play"><b>自分の番に<wbr>自分の駒を動かす</b><div class="move"><svg class="bd" viewBox="0 0 62 62" aria-hidden="true"><path d="M1 1h60v60H1zM21 1v60M41 1v60M1 21h60M1 41h60"/><g transform="translate(31 11) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">玉</text></g><g transform="translate(51 51)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">金</text></g></svg><i>→</i><svg class="bd" viewBox="0 0 62 62" aria-hidden="true"><path d="M1 1h60v60H1zM21 1v60M41 1v60M1 21h60M1 41h60"/><g transform="translate(31 11) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">玉</text></g><g transform="translate(51 31)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">金</text></g></svg></div><strong>自分の指し手として採点</strong></div>
      <div class="box play"><b>自分の番に<wbr>相手の駒を動かす</b><div class="move"><svg class="bd" viewBox="0 0 62 62" aria-hidden="true"><path d="M1 1h60v60H1zM21 1v60M41 1v60M1 21h60M1 41h60"/><g transform="translate(31 11) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">玉</text></g><g transform="translate(11 31) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">歩</text></g><g transform="translate(51 51)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">金</text></g></svg><i>→</i><svg class="bd" viewBox="0 0 62 62" aria-hidden="true"><path d="M1 1h60v60H1zM21 1v60M41 1v60M1 21h60M1 41h60"/><g transform="translate(31 11) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">玉</text></g><g transform="translate(11 51) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">歩</text></g><g transform="translate(51 51)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">金</text></g></svg></div><strong>盤面編集として扱う</strong></div>
    </section>
    <section class="panel p2">
      <h3>見つかったバグ</h3>
      <div class="box play bad"><b>自分の番に<wbr>自分の駒を動かす</b><div class="move"><svg class="bd" viewBox="0 0 62 62" aria-hidden="true"><path d="M1 1h60v60H1zM21 1v60M41 1v60M1 21h60M1 41h60"/><g transform="translate(31 11) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">玉</text></g><g transform="translate(31 31)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">金</text></g></svg><i>→</i><svg class="bd" viewBox="0 0 62 62" aria-hidden="true"><path d="M1 1h60v60H1zM21 1v60M41 1v60M1 21h60M1 41h60"/><g transform="translate(31 11)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">金</text></g></svg></div><strong>厳密には無効な、玉を取る<wbr>手を指せてしまう※</strong></div>
      <div class="box play bad"><b>自分の番に<wbr>相手の駒を動かす</b><div class="move"><svg class="bd" viewBox="0 0 62 62" aria-hidden="true"><path d="M1 1h60v60H1zM21 1v60M41 1v60M1 21h60M1 41h60"/><g transform="translate(31 11) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">玉</text></g><g transform="translate(11 31) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">歩</text></g><g transform="translate(51 51)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">金</text></g></svg><i>→</i><svg class="bd" viewBox="0 0 62 62" aria-hidden="true"><path d="M1 1h60v60H1zM21 1v60M41 1v60M1 21h60M1 41h60"/><g transform="translate(31 11) rotate(180)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">玉</text></g><g transform="translate(11 51)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text transform="translate(0 3) rotate(180)" y="5.9">歩</text></g><text class="q" x="28" y="56.5">?</text><g transform="translate(51 51)"><path class="koma" d="M0-9.4 6.9-7.2 8.8 9.2H-8.8L-6.9-7.2z"/><text y="5.9">金</text></g></svg></div><strong>自分の指し手と誤認</strong></div>
    </section>
  </div>
  <p class="note">※ 玉が取られるしかない状況（詰み）になった時点で、<wbr>勝敗がついたとみなされるため</p>
</div>
<style>
  html { --bg:#fff; --text:#1c2733; --mute:#5b6b7b; --line:#d5dfe8; --a:#1d5fc4; --abg:#eef4fd; --w:#b4530a; --wbg:#fdf3e7; }
  html[data-theme="dark"] { --bg:#10161d; --text:#e6edf3; --mute:#9fb0c0; --line:#34424f; --a:#8ec0ff; --abg:#15263b; --w:#ffbf80; --wbg:#33230f; }
  body { margin:0; background:var(--bg); }
  .slide { padding:14px; color:var(--text); line-height:1.4; display:flex; flex-direction:column; gap:10px;
           font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif; }
  .slide h2, .slide h3, .slide p, .slide table { margin:0; padding:0; }
  h2 { font-size:20px; letter-spacing:.02em; }
  .cols { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
  .panel { --c:var(--a); min-width:0; background:var(--abg); border-radius:12px; padding:10px; display:flex; flex-direction:column; gap:6px; text-align:center; }
  .p2 { --c:var(--w); background:var(--wbg); }
  h3 { font-size:15px; color:var(--c); }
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
  .note { font-size:12px; color:var(--mute); word-break:keep-all; overflow-wrap:anywhere; }
  .play b, .play strong { display:block; word-break:keep-all; }
  .play strong { color:var(--c); }
  .play.bad { border:2px solid var(--c); }
  .move { display:flex; align-items:center; justify-content:center; gap:10px; margin:4px 0; }
  .move i { font-style:normal; font-weight:700; font-size:18px; color:var(--c); }
  .slide svg.bd { width:92px; height:92px; flex:none; }
  .slide svg.bd path { fill:none; stroke:var(--mute); stroke-width:1; }
  .slide svg.bd .koma { fill:var(--bg); stroke:var(--text); stroke-width:1; }
  .slide svg.bd text { font-size:12px; font-weight:700; text-anchor:middle; }
  .slide svg.bd .q { fill:var(--w); font-size:16px; }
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
    .panel { padding:8px 4px; gap:5px; }
    h3 { font-size:14px; }
    .from { grid-template-columns:1fr; gap:4px; }
    .play b { min-height:34px; display:flex; flex-wrap:wrap; align-content:center; justify-content:center; }
    .play:first-of-type strong { min-height:34px; display:flex; flex-wrap:wrap; align-content:center; justify-content:center; }
    .move { gap:2px; margin:3px 0; }
    .move i { font-size:13px; }
    .slide svg.bd { width:63px; height:63px; }
    .box { font-size:12px; padding:3px 2px; }
    .pic { margin:3px auto 1px; height:22px; }
    .state, .out { flex-direction:column; gap:2px; }
    .state small { display:block; margin:0; }
    .slide code { padding:1px 4px; font-size:12px; }
    .screen { width:72px; height:42px; }
    .out b, .wide { display:none; }
  }
</style>
```

1 つの盤で、2 通りの動かし方ができます。自分の番に自分の駒を動かすと、自分の指し手になり、最善の手と比べて採点できます。自分の番に相手の駒を動かすと、局面を作るための盤面編集になります。好きな局面を作れるように、将棋のルールに合わない動かし方もできるようにしていました。

操作の列を生成して試すと、不具合が 2 つ見つかりました。

- **玉のいるマスへ駒を動かすと、玉が消える**: 実際の対局では、玉が取られる前に勝負が付きます。玉を駒台へ移すと消えてしまうことには気づいて防いでいたのに、玉を取る動かし方は残っていました
- **自分の番に相手の駒を動かすと、自分の指し手として採点される**: 実際の対局では、自分の番に相手の駒を動かすことはありません。この場合は盤面編集だと分かるのに、採点の処理がそれを見分けていませんでした

どちらも実際の対局では起こらない動かし方です。ルールに合わない動かし方もできるように作ったのに、その先で何が起こるかは思い浮かびませんでした。単にテストケースを書き落としただけでなく、将棋を知っているからこそ、意識から外れていたのかもしれません。生成器は操作として可能であれば、こうした動かし方も試します。

どう振る舞うべきかを law として決めてから、コードを直しました。

```html-embed
<div class="slide">
  <h2>題材 2 で見つかったこと</h2>
  <table>
    <thead><tr><th>見つかったこと</th><th>決めた law</th><th>コード</th></tr></thead>
    <tbody>
      <tr><td>玉のマスに<wbr>駒を動かすと、<wbr>玉が消える</td><td>玉のいるマスへは<wbr>動かせない</td><td><span class="tag">修正</span></td></tr>
      <tr><td>自分の番に<wbr>相手の駒を<wbr>動かすと、<wbr>自分の指し手として<wbr>採点される</td><td>手番でない側の<wbr>駒を動かす際は、<wbr>盤面編集として<wbr>扱う</td><td><span class="tag">修正</span></td></tr>
      <tr class="plus"><th colspan="3"><b>＋</b>Gap check で発見した<wbr>不要な処理</th></tr>
      <tr class="gap"><td>駒の無いマスを<wbr>選んでいた<wbr>場合の処理</td><td>駒の無いマスは<wbr>選べないので、<wbr>出番が無い</td><td><span class="tag">削除</span></td></tr>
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
  .slide .plus th { border-top:1px solid var(--line); color:var(--a); font-size:15px; font-weight:700; text-align:center; padding:4px 8px; }
  .plus b { display:block; color:var(--text); font-size:16px; font-weight:400; line-height:1.2; }
  .slide .gap td { color:var(--a); }
  .slide .gap td:nth-child(2) { font-weight:400; }
  .slide .gap td:nth-child(2) { font-weight:400; }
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

Model では、law の 1 文が規則 1 つになります。盤のマスを選んだときの model から、好きに動かせるモードの部分を抜き出すと次のとおりです。

:::details 題材 2 の model 定義
```ts
const tapSquare = (m: MSession, q: SquareRef): MSession => {
  const s = cur(m); // 今の局面
  const sel = m.sel; // 選んでいる駒

  // 何も選んでいない → 駒のあるマスなら、その駒を選ぶ
  if (sel === null) return pieceAt(s, q) ? { ...m, sel: { kind: 'square', square: q } } : m;
  // 選んでいる駒のマスをもう一度選んだ → 選択を解く
  if (sel.kind === 'square' && same(sel.square, q)) return { ...m, sel: null };
  // Law「玉のいるマスへは動かせない」: 局面は変えずに、選択だけを解く
  if (m.mode === 'free' && isKingAt(s, q)) return { ...m, sel: null };

  // 略: 選んでいる駒をそのマスへ動かした局面を、手順に積む
};
```
:::

Model が持つのは、モード、局面の手順、その中の位置、選んでいる駒などです。画面の描画や読み筋の再生、評価の表示といった同じ画面の別の機能は出てきません。

## まとめ

TanStack Oracles を適用しやすい箇所を自分なりに解釈してみました：

- **素朴な短い実装と比べて、コードが複雑になっている箇所**:
  複数の場所に分かれた状態から、表示する内容を決める処理など
- **取りうる状態や操作のパターンが多く、人がテストケースを網羅しきれない箇所**:
  いろいろな順番で操作できる、複数モードや機能が同居する UI など

個人開発でフロントエンドに実際に適用してみたケースを 2 つ紹介しました：

- **起動時のランダムコンテンツの決定**
- **将棋の盤で駒を自由に動かす操作**

そこで気付いた利点は 3 つあります：

- **テストケースの考慮漏れを減らせる**:
  題材 1 はパターンの考慮漏れ、題材 2 は将棋を知っているからこそ意識から外れていた操作でした。確率的に稀なパターンだと 1 回の検査で必ず見つかるとは限りませんが、コードを読むだけでは AI も見落とすような場合に気付きやすそうです
- **仕様の曖昧な部分に気付ける**:
  Law を書くには、「この場合はどう振る舞うべきか」を決める必要があります。検査を組み立てるのはコーディングエージェントに任せられても、ここは人が決めるところでした
- **不要なコードが見つかる**:
  Gap check のおかげで、起こらない場合に備えた冗長なコードを消せました

「この部分は全てのケースを考慮できていますか？」と聞かれて自信が無い方は、ぜひ試してみてはいかがでしょうか？

[^purpose]: "Use it with a coding agent to find bugs, tackle difficult changes and build more ambitious software." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L3-L5)
[^motive]: "They make ambitious changes practical: an agent can replace complicated machinery while an independent model verifies the behavior it must preserve." — [TanStack DB 1.0 RC1: Going All In on Oracles](https://tanstack.com/blog/tanstack-db-1.0-rc1-going-all-in-on-oracles)
[^memory]: "The decisions you capture become executable memory for the next agent." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L10-L11)
[^compare]: "The oracle gives the same generated changes to the model and to the real code, and compares what a user would see after each one." — [docs/intro.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/intro.md?plain=1#L27-L29)
[^faults]: "Independent models judge the behavior, and deliberately introduced faults test whether the checks notice failures." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L9-L10)
[^roles]: "You decide the rules; the agent builds checks that explore generated inputs and sequences of operations." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L8-L9)
[^oracle-term]: "The parts that judge production behavior: law, histories, model, driver, and check." — [docs/glossary.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/glossary.md?plain=1#L25)
[^test-oracle]: "A test oracle supplies a judgment about correct behavior." — [docs/concepts/understanding-oracles.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/concepts/understanding-oracles.md?plain=1#L30)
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
[^shape]: "a round trip (parse and serialize, encode and decode, copy and compare) … a cache, a queue, or other state that changes over a sequence of calls … an ordering, timing, or normalization rule" — [skills/oracles-explore/SKILL.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-explore/SKILL.md?plain=1#L274-L276)
[^replace]: "With an oracle in place, an agent can replace the machinery behind a promise (a faster algorithm, less code, a different data structure) while the oracle checks that the promise still holds." — [docs/intro.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/intro.md?plain=1#L42-L44)
[^law-example]: "A cache of capacity `n` keeps the `n` most recently used keys." — [docs/model-styles.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/model-styles.md?plain=1#L45)
[^look-around]: [skills/oracles-explore/SKILL.md の「2. Look around」](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-explore/SKILL.md?plain=1#L247)
[^parts]: "`oracleProperty` takes these as separate parts: `law`, `histories`, `model`, `driver`, and `check`. Only the check can report a violation." — [docs/oracle-checklist.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/oracle-checklist.md?plain=1#L95-L97)
[^try]: "Open a coding agent in a project you know well and paste this prompt:" — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L19-L27)
[^install]: "the minimal installs that an oracle needs to run: `@tanstack/oracles`, `fast-check`, and `vitest` when `package.json` does not list them" — [oracles-explore/SKILL.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-explore/SKILL.md?plain=1#L173-L174)
[^setup]: "Install the latest releases, add the lint preset and the Vitest config, write the agent instructions, make the oracle skills findable by coding agents, and run the oracle through the gap check." — [oracles-setup/SKILL.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/skills/oracles-setup/SKILL.md?plain=1#L3)

<!-- generated: src/articles/trying-tanstack-oracles-in-frontend-development.md sha256:0113708e36cae84ecc475d22cbad38817bcbca04f71483f76fc123d3cd9b9a1e（直接編集しない） -->
