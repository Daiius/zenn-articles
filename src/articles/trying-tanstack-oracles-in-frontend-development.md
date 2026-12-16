---
title: "TanStack Oracles をフロントエンド開発で試した話"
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

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/flow.html)

検査対象のコードをわざと壊し、テストがそれに気づくかを確かめる仕組み（gap check）も備えています[^faults]。いわばテストのテストです。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/gapcheck.html)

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

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/official.html)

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
  - 保存した履歴を読み直して、起動時に表示するコンテンツを決める部分（1 つ目の題材）

対象の性質とは別に、oracle を用意しておくと進めやすくなる作業も 1 つ書かれています。実装の差し替えです。Oracle があれば、law を守っているか検査しながら、コードの中身を差し替えられます（より速いアルゴリズムや、別のデータ構造にするなど）[^replace]。

## 実際に適応し易いと感じた箇所

ここから先の 3 つは、この一覧を写したものではなく、個人開発の Web アプリに当ててみて感じたことです。公式の基準と重なる部分が多いですが、より具体的に表現してみます。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/overview.html)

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

Model は、その振る舞いに関わる状態だけを持てば済みます。

公式の文書にも、これに当たる注意があります。Model は本番と同じくらい信頼しにくいものになりうるので、2 つ目の実装になるまで状態を足し続けてはいけない、という内容です[^second-impl]。

対処として挙げられているのは、law ごとに model を分けることです。1 つの law に、それを予想するのに要る最小の状態だけを持たせます[^node]。

ただし、小さければ正しいとは書いていません。小さい model は点検しやすいだけです[^small]。

### 取りうる状態や出力のパターンが多く、人がテストケースを網羅しきれない箇所

公式の文書は、例を書くテストが見逃す不具合を見つけられる理由として、誰も書き出さなかった組み合わせを生成器が試すことを挙げています[^combos]。

先に挙げた公式の特徴では、「何度も呼び出すうちに変わっていく状態」が近い項目です[^sequence]。

経験的には、「この場合はどうなる？」が多すぎるものがこれに当たります。一つひとつの場合の答えは簡単に言えるのに、場合の数が多くて、人が全部を思い浮かべきれないものです。

- 例: 端末とサーバの記録と同期。別の端末・タブが異なるデータを先に同期したら？ 同じ名前の記録が両方にあったら？ 日時が分からなかったら？といった個別パターン + その組み合わせ
- Model には、場合ごとの答えを短く書けます。一方、実装がすべての場合で正しく振る舞うかは、読んでも把握しきれていませんでした

## 実際にフロントエンド開発で当ててみた例

個人開発の Web アプリ 2 つから、1 つずつ取り上げます。どちらでも、見落としていたバグと、不要な処理が見つかりました。

### 1 つ目の題材: 起動時のコンテンツの決定

表示に使う状態が、localStorage、URL、React の state に分かれているアプリで、特定の条件で無限ループが発生する状況でした。
それぞれのデータが欠けていたり、食い違ったりしたときにどうするかが、決まりきっていませんでした。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/case-start.html)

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

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/case-start-law.html)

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

どちらも、実際の対局では起こらない動かし方です。ルールに合わない動かし方もできるように作ったのに、その先で何が起こるかは思い浮かびませんでした。単にテストケースを書き落としただけでなく、将棋を知っているからこそ、意識から外れていたのかもしれません。生成器は、操作として可能であれば、こうした動かし方も試します。

どう振る舞うべきかを law として決めてから、コードを直しました。

@[html-embed](figures/trying-tanstack-oracles-in-frontend-development/case-board-law.html)

## まとめ

TanStack Oracles を適応しやすい箇所を、自分なりに表現してみました：

- **素朴な短い実装と比べて、コードが複雑になっている箇所**: 複数の場所に分かれた状態から、表示する内容を決める処理など
- **取りうる状態や操作のパターンが多く、人がテストケースを網羅しきれない箇所**: いろいろな順番で操作できる盤など

フロントエンド開発で当てはまるケースを 2 つ紹介しました。

- 起動時のコンテンツの決定
- 将棋の盤で駒を自由に動かす操作

そこで気付いた良かったことは 3 つあります。

- **テストケースの考慮漏れを減らせる**: 題材 1 は組み合わせの漏れ、題材 2 は将棋を知っているからこそ意識から外れていた操作でした。1 回の検査で必ず見つかるとは限りませんが、自分で例を思い付けなくても、繰り返すうちに見つけられます
- **仕様の曖昧な部分に気付ける**: law を書くには、「この場合はどう振る舞うべきか」を決める必要があります。検査を組み立てるのはコーディングエージェントに任せられても、ここは人が決めるところでした
- **不要なコードが見つかる**: gap check のおかげで、起こらない場合に備えたコードを消せました

まずは、「この場合はどうなる？」と聞かれてすぐに答えられない処理を 1 つ選び、law を 1 文で書いてみるのがよいと思います。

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
