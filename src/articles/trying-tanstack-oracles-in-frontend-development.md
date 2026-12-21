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

TanStack Oracles は、「こう振る舞うべき」という約束（law）を人間が決め、それを元に正しい答えを計算する小さなプログラム（model）を主に AI が作成し、検査対象のコードが law を守っているかを確かめるテストの道具です。

実装の不具合を見つけることに加えて、**コーディングエージェントに難しい変更を任せやすくする**ことも、TanStack Oracles の目的の 1 つです[^purpose]。TanStack DB の開発で導入されており、守るべき振る舞いを model で確かめながら、エージェントが複雑な内部の仕組みを差し替えられる、と紹介されています[^motive]。決めた振る舞いは law や model として残るので、次に作業するエージェントにも引き継がれます[^memory]。

> 引用の原文は、TanStack DB の開発者のブログ記事[^motive]を除いて、すべて `@tanstack/oracles` 0.0.7（2026-12-11 公開）の同梱文書からです。日本語は私の要約です。

### どんな仕組みか？

Law は例えば「容量 n のキャッシュは、最近使われた n 個のキーを保つ」[^law-example]のような、人が読める短い文で書かれた「検査対象に守らせたい性質」です。個別にテストケースを書く感覚と異なり少し抽象化を意識して、「全てのテストケースをカバーできる性質」を書いているイメージをしています。

検査対象のコードが law を守っているかは、先ず入力を自動で大量に作り → その 1 つ 1 つを model と検査対象のコードの両方に与えて → 結果が一致するかで確かめます[^compare]。この law・model・比較など、正しさの判定に使う部品の一式が oracle です[^oracle-term]。テストの結果が正しいかを判定する仕組みを指す、以前からある用語 "test oracle" に由来します[^test-oracle]。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/flow.html)

検査対象のコードをわざと壊し、テストがそれに気づくかを確かめる仕組み（gap check）も備えています[^faults]。いわばテストのテストです。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/gapcheck.html)

ここまでの流れで law を決めるのは人で、検査を組み立てるのはコーディングエージェント、という分担が想定されています[^roles]。

### 導入すると、どこに何が入る？

インストールはコーディングエージェントが主導で行います。公式は手順としてプロンプトを 1 つ案内しています[^try]。貼ると、エージェントが必要なパッケージを入れ、検査を作るところまで進めます。このとき入るものを図にまとめました。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/install.html)

スキル（`SKILL.md`）は、対象を探す、検査を設計する、レビューする、といった作業ごとの手順書で、npm パッケージに同梱されています。検査の実行には Vitest と fast-check も使うので、無ければ一緒に入ります[^install]。その後 lint の設定と、`AGENTS.md`（または `CLAUDE.md`）への oracle の扱い方が記述されます[^setup]。

### Oracle ファイルはどんな構成？

検査は `*.oracle.test.ts` に書かれます。中身は `oracleProperty` に law・入力の生成・model・driver・check を別々の部品として渡す形です[^parts]。

後半で紹介する 1 つ目の題材のファイルから、骨組みだけを抜き出したものを折り畳みの中に示します。Law や model の定義 + fast-check の入力自動生成の仕組み + vitest テストケース自動生成関数、といったところです。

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

## TanStack Oracles、どこにどう使えるの？

Law、model、oracle といった概念を押さえても、**「じゃあフロントエンド開発ではどこに使えるの？」と言われるとピンと来づらい印象です。**

そこで公式ドキュメントやスキルの記述を確認しつつ、個人開発の Web アプリケーションを題材に適用してみて、どんな対象に向いていると感じたかを書いてみます。

## 公式ドキュメント・スキルの記述

エージェントが検査の対象を選ぶときの手順を見てみます。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/official.html)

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

前提として、ロジックが純粋関数に分かれているなど、単体テストしやすい構成になっているコードであることが望ましそうです。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/overview.html)



### ◎ 素朴な短い実装と比べ、様々な要求のためコードが複雑になっている箇所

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

### ◎ 取りうる状態や出力のパターンが多く、人がテストケースを網羅しきれない箇所

公式の文書は、例を書くテストが見逃す不具合を見つけられる理由として、誰も書き出さなかった組み合わせを生成器が試すことを挙げています[^combos]。

先に挙げた公式のパターンでは、「何度も呼び出すうちに、状態が変わっていく」が近い項目です[^sequence]。

経験的に当てはまりそうな気がするのはこの例です：

- 端末とサーバの記録と同期。別の端末・タブが異なるデータを先に同期したら？ 同じ id の記録が両方にあったら？ 日時が分からなかったら？といった個別パターン + その組み合わせ全パターン
  - Model には場合ごとの答えを短く書けます。一方、実装がすべての場合で正しく振る舞うかは、読んでも把握しきれないかもしれません

## 実際にフロントエンド開発で当ててみた例

個人開発の Web アプリ 2 つから、1 つずつ取り上げます。TanStack Oracles を下記の部分に導入することで、**見落としていたバグと不要な処理が見つかりました**。

### 1 つ目の題材: 起動時のランダムコンテンツの決定

表示に使う状態が localStorage、URL、React の state に分かれているアプリで、特定の条件で無限ループが発生する状況でした。それぞれのデータが欠けていたり、食い違ったりしたときにどうするかのパターンを網羅できていませんでした。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/case-start.html)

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

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/case-start-law.html)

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

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/case-board.html)

1 つの盤で、2 通りの動かし方ができます。自分の番に自分の駒を動かすと、自分の指し手になり、最善の手と比べて採点できます。自分の番に相手の駒を動かすと、局面を作るための盤面編集になります。好きな局面を作れるように、将棋のルールに合わない動かし方もできるようにしていました。

操作の列を生成して試すと、不具合が 2 つ見つかりました。

- **玉のいるマスへ駒を動かすと、玉が消える**: 実際の対局では、玉が取られる前に勝負が付きます。玉を駒台へ移すと消えてしまうことには気づいて防いでいたのに、玉を取る動かし方は残っていました
- **自分の番に相手の駒を動かすと、自分の指し手として採点される**: 実際の対局では、自分の番に相手の駒を動かすことはありません。この場合は盤面編集だと分かるのに、採点の処理がそれを見分けていませんでした

どちらも実際の対局では起こらない動かし方です。ルールに合わない動かし方もできるように作ったのに、その先で何が起こるかは思い浮かびませんでした。単にテストケースを書き落としただけでなく、将棋を知っているからこそ、意識から外れていたのかもしれません。生成器は操作として可能であれば、こうした動かし方も試します。

どう振る舞うべきかを law として決めてから、コードを直しました。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/case-board-law.html)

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

一方で、気になった点は 2 つあります：

- **それなりに手間がかかる**:
  Law を決め、model や検査をエージェントと作り込む作業が要ります
- **通常の単体テストよりリソースを使う**:
  入力を大量に生成して検査するためです。コードをわざと壊しては検査を繰り返す gap check は、特に時間がかかりました

そのため、全てのテストを oracle にするのではなく、向いた箇所を選んで使うのが良さそうです。公式も、1 つの関数や機能から始めて、既存のテストと並べて使う形を案内しています[^alongside]。

「この部分は全てのケースを考慮できていますか？」と聞かれて自信が無い箇所に、ぜひ試してみてはいかがでしょうか？

[^purpose]: "Use it with a coding agent to find bugs, tackle difficult changes and build more ambitious software." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L3-L5)
[^motive]: "They make ambitious changes practical: an agent can replace complicated machinery while an independent model verifies the behavior it must preserve." — [TanStack DB 1.0 RC1: Going All In on Oracles](https://tanstack.com/blog/tanstack-db-1.0-rc1-going-all-in-on-oracles)
[^memory]: "The decisions you capture become executable memory for the next agent." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L10-L11)
[^compare]: "The oracle gives the same generated changes to the model and to the real code, and compares what a user would see after each one." — [docs/intro.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/intro.md?plain=1#L27-L29)
[^faults]: "Independent models judge the behavior, and deliberately introduced faults test whether the checks notice failures." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L9-L10)
[^roles]: "You decide the rules; the agent builds checks that explore generated inputs and sequences of operations." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L8-L9)
[^oracle-term]: "The parts that judge production behavior: law, histories, model, driver, and check." — [docs/glossary.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/glossary.md?plain=1#L25)
[^test-oracle]: "A test oracle supplies a judgment about correct behavior." — [docs/concepts/understanding-oracles.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/docs/concepts/understanding-oracles.md?plain=1#L30)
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
[^alongside]: "Start with one function, feature or troublesome interaction. Keep the oracle alongside your existing tests, or ask the agent to port the tests into your unit-test suite." — [README.md](https://github.com/TanStack/oracles/blob/8b8a3d1ee4dcfffcc331069c9d2026e39d054902/packages/oracles/README.md?plain=1#L13-L15)
