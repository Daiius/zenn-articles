---
title: "TanStack Oracles の検査を Rust にも当ててみた（mutant schemata で）"
emoji: "🔮"
type: "tech" # tech: 技術記事 / idea: アイデア
topics: ["rust", "typescript", "testing", "tanstack", "sqlite"]
published: false
---

:::message
**下書き: 章立て案**（本文を書く前の骨子です。決まったら消します）

方針: Rust に当てる話を中心にする。TypeScript だけで使った話（個人開発のアプリの同期を直した話）は別の記事
（`trying-tanstack-oracles-in-frontend-development.md`）に分け、ここでは 2 章で短く触れてリンクする。アプリの名前は出さない。

1. この記事でやったこと（3 行で）
2. TanStack Oracles をざっくり（TS の記事へのリンク）
3. Rust に当てると何が困るか: gap check は TypeScript のコードしか壊せない
4. 構成: law・model は TypeScript に 1 つ、Rust は harness として JSON 1 行で呼ぶ
5. Rust のコードを壊す: mutant schemata（全部の改変を 1 回のビルドに埋め込む）
6. 速さ: 改変ごとにビルド → schemata → 常駐
7. OSS に当てる 1: Toasty の on_delete
8. OSS に当てる 2: drizzle-rs の push・migrate・クエリ（不具合 6 件）
9. 既存のテストと比べる: どちらにしか見つからないもの
10. 黙って「捕まえた」が「死角」に変わる落とし穴（いちばん書きたい章）
11. 資源の事故: OOM・8.5 GB のビルド・fsync
12. 既にある道具と比べる（Orckales・cargo-schemata）
13. 向いている対象・向いていない対象
14. まとめと残っている課題

公開の前に決めること:
- [ ] 見つけた不具合を上流（Toasty・drizzle-rs）に報告するか。記事に書く前に報告する方が筋がよい。とくに Toasty の panic は上流の main にもある
- [ ] fork の枝（drizzle-rs の oracles/try、toasty の sekirei/oracle-on-delete）をリンクするか
- [ ] 7・8 章はどちらか一方を主にするか（分量）
- [ ] 先行例（12 章）の版と数字を、公開の直前に確かめ直す（どれも更新が早い）。turtles は README を読んだだけで、動かしていない
- [ ] 12 章は短くし、Orckales の紹介と cargo-schemata の改良は別の記事（`orckales-rust-oracle-testing.md`）へリンクする
- [ ] 版を 0.0.7 に合わせる（0.0.1 のときと、テストも gap check も同じ結果）

図の案:
- 4〜5 章: TypeScript のときの gap check と、Rust のときの仕組みを**切り替えて見比べる**図（html-embed。CSS のトグル、mermaid 版を details に）
- 5 章: 改変 1 つが「到達 → 感染 → 観測」の階段のどこで止まったか（html-embed のステップ）
- 6 章: 所要時間の横棒（190 / 36.8 / 15.7 秒、drizzle-rs の 11 分 → 2 分）
- 8 章: 直し漏れの連鎖（Bug 4 → 5 → 6）を、文法を広げた時点と並べた図
- 12 章: 同じ oracle での所要時間の横棒（5.3 / 4.9 / 57〜59 秒）
- 9 章: 2×3 の表（上流のテストが kill したか × oracle の結果）
- 10 章: 「捕まえた」が「死角」になる経路の図

図は micmux の記事と同じく `figures/oracles-rust/` の Python スクリプトから生成し、`--write` / `--check` で記事に差し込む（html-embed は 1 つ 50KB まで・高さ 500px まで）。

材料: 手元の作業ノート（リポジトリの外）、drizzle-rs の `oracles/RESULTS.md`・`oracles/ADOPTING.md`、toasty の `oracles/README.md`
:::

## この記事でやったこと

- TanStack Oracles（法則とモデルで設計を確かめるテストの仕組み。TypeScript 向け）の oracle を、Rust のコードに当てた
- Rust のコードを壊して検査の死角を探す仕組み（mutant schemata）を自作した。後から見つけた既存の道具とも、同じ条件で比べた
- それを 2 つの Rust の OSS（Toasty・drizzle-rs）に当て、不具合をいくつか見つけた。測る仕組みそのものの落とし穴も多かった

## TanStack Oracles をざっくり

- law: 「どんな …… についても、…… になる」という約束。根拠（文書・決定）を添える
- model: 約束だけで書いた素朴な実装。本番のコードとは独立
- histories: 生成した入力（fast-check）と、名前を付けて必ず回す入力（constructed）、届くべき状態（states）
- gap check: 本番のコードをわざと 1 か所ずつ壊し（改変）、oracle が気づくかを試す。気づかなければ gap（検査の死角）

<!-- TODO: TypeScript だけで使った記事へのリンク。最小の oracleProperty の例はそちらに置き、ここでは引用だけ -->

## Rust に当てると何が困るか

- `oracle-gaps` は TypeScript のソースを書き換えて壊す。本番のコードが Rust だと壊せない
- cargo-mutants などは改変ごとにビルドし直すので遅い（数百件 × ビルド）
- 「law と model は TypeScript で書いたものをそのまま使いたい」

## 構成: law は TypeScript に 1 つ、Rust は harness

```mermaid
flowchart LR
  subgraph ts["TypeScript（vitest）"]
    law["law・model・histories"] --> driver["driver"]
  end
  driver -->|"1 行 1 JSON（常駐）"| harness["Rust の harness"]
  harness --> target["確かめる Rust のコード"]
  harness -->|"結果を JSON で"| driver
```

- 窓口は「JSON を 1 つ渡して 1 つ受け取る」だけ。oracle の driver は Promise を返してよいので、別プロセスでも問題ない
- 最初の試作は、自作アプリの規則を TS から Rust に移し、同じ oracle を TS 版・WASM 版・native 版に当てた
  - 副産物: TS 版と Rust 版を 200 万 seed で突き合わせたら、TS 版にだけ終わらない seed があった（2^53 付近の丸め）
- OSS では harness がスキーマを持ち、DB を作り、変更を当て、DB の中身を読み返して返す

## Rust のコードを壊す: mutant schemata

```mermaid
flowchart TD
  src["Rust のソース"] -->|"#[mutate] の proc macro"| sch["全部の改変を埋め込んだソース<br>site(id, 元の式, 改変した式)"]
  sch -->|"ビルドは 1 回"| bin["harness"]
  bin -->|"SCHEMATA_ACTIVE=id で 1 つ選ぶ"| run["同じ oracle を回す"]
  run --> rec["地点ごとの記録<br>到達した？ 値が変わった？"]
  run --> laws["law の失敗"]
  rec --> cls["分類: 到達しない / 感染しない / 気づかれない / killed"]
  laws --> cls
```

- Untch（1993）の mutant schemata。`#[cfg_attr(feature = "schemata", mutate("…"))]` を付けた関数だけが対象で、feature を切れば本番のコードは何も変わらない
- 改変の地点で元の値と改変した値の両方を計算する → 「通ったか」「値が変わったか」まで分かる（weak mutation）
- 止まらない改変への備え: 地点を通った回数の予算（改変なしの最大の 100 倍）
- 2 crate にまたがる改変: 番号は「キーのハッシュ << 16 | 連番」。キーに crate 名を入れて衝突を避ける

<!-- TODO: マクロの展開前・展開後の短い例 -->

## 速さ

| 方式 | 所要時間 | 検出 |
|---|---|---|
| 改変ごとにビルドし直す | 190.0 秒 | 119 / 144 |
| schemata（改変ごとに vitest を起動） | 36.8 秒 | 117 / 144 |
| schemata ＋ vitest を常駐 | 15.7 秒 | 119 / 144 |

（試作の題材、144 改変）

- 資源を食っていたのは Rust ではなく、vitest の起動だった
- drizzle-rs（改変 380 件前後）では 11 分 → 約 2 分
  - 常駐の vitest と、改変ごとに「その地点に届いたテストだけ」を流す絞り込み
  - SQLite の DB を `/dev/shm` に置いた（ディスク上の /tmp では fsync で遅かった）
- Rust で組み直すのは勧めない: 残る時間はテストを流す量で、vitest の費用ではない

## OSS に当てる 1: Toasty の on_delete

- 題材: 親を消したときの子の扱い（cascade・set_null・set_default・restrict ほか）。1 つの履歴を SQLite（エンジンが実行）と PostgreSQL（DB の外部キーが実行）の両方に流す
- law: 宣言どおりに消える / 2 つの DB で同じ / remove は必須なら削除・NULL 可能なら NULL
- 見つかったもの: remove の panic（上流の main にもある）。接続の worker ごと落ち、インメモリの SQLite は DB ごと消える。remove の履歴の 8%
- 「同じ約束の 2 実装」を突き合わせる law（2 つの DB で同じ）は、モデルを書かなくても強い
- 残る gap の多くは「誰が実行したか」。残る行しか見ない law には見えない

## OSS に当てる 2: drizzle-rs

- 対象: スキーマの push・migrate（SQLite・PostgreSQL）、クエリが行を読み返す処理
- 見つけた不具合（すべて fork の枝で修正済み）

| # | 中身 | 見つけた経路 |
|---|---|---|
| 1 | 表の改名と列の削除を同時にすると `no such table` | 生成した履歴（push の 10.9% が law を破る、の大半） |
| 2 | diff が読み飛ばした改名の答えでも、データの損失の判定に使う（値の入った列を黙って消す例あり） | 文法に「当てられない答え」を足した |
| 3 | ビューの上のビューがあると、表の作り直しが必ず失敗する | 文法にビューを足した |
| 4 | `returning(())` が `RETURNING *` を位置で読む。列を後から足すと値がずれる／壊れる | 外部からの報告を law にした |
| 5 | 別名・派生表を `select` に渡すと、表の名前を値として読む | クエリの文法に結合・別名・派生表を足した |
| 6 | 4・5 と同じものが PostgreSQL にも | oracle を PostgreSQL に移した |

- 直し漏れの連鎖: 4 を直すと、文法を広げた途端に 5 が出て、方言を足すと 6 が出た。直した人（自分）の想定の範囲だけを直していた。law は直した範囲より広い
- 原典（drizzle-kit）と比べる: 3 は原典の方が悪い（ビュー 1 段で失敗する）。原典の文を SQLite で再生して確かめた
- 所有者の決定を law の根拠として残す（「値がすべて NULL の列は消してよい」は原典に合わせて決め直した、など）

<!-- TODO: 1 つ選んで、law の文・根拠・反例の縮小結果をそのまま載せる（Bug 3 か 4） -->

## 既存のテストと比べる

- drizzle-rs 自身のテストに同じ改変を当てた（改変 364 件）

| | 上流のテストが kill | 上流のテストが kill しない |
|---|---|---|
| oracle が kill | 174 | 41 |
| oracle では gap | 24 | 28 |
| oracle が届かない・感染しない | 44 | 53 |

- 上流だけが kill した 68 件の分類: 生成器にある形なのに生き残った 14 / 生成器の外 51 / 観測しないと決めた 3
  - 14 件のうち 5 件は oracle の穴（別の変更が改変を覆い隠していた）。足すと kill
  - 生成器の外だった「結合・派生表をまたぐ SELECT * の展開」は、後でクエリの文法を広げて全部 kill（そのとき Bug 5 が出た）
- 観測しないと決めたもの（文の並び・warnings）は、gap ではなく law の範囲の決定として書く
- 等価な改変の見分け方（二重の検査・必ず同じ値になる分岐）

## 黙って「捕まえた」が「死角」に変わる落とし穴

数字が「よさそう」に見えるときほど疑う。どれも、測る仕組みが何も言わずに結果を変えていた。

1. **constructed の `enters` に、model が使わない状態名を書いた** → 改変なしで全 law が落ちる → 改変なしで落ちるテストは判定から外れる → 9 件が黙って gap のまま
2. **改変なしで落ちるテストは判定から外れる** → 既知の不具合の赤いテストが、それまでの kill を 5 件隠していた（不具合を直したら戻った）
3. **算術の改変が、有効でなくても panic する**（debug の桁あふれ検査）→ そのテストが「改変なしで落ちる」として外れ、14 件が「届いていない」に
4. **`#[mutate]` を外した関数の改変が表に残る** → 毎回「届いていない」に数えられる
5. **判定に使うテストを選ぶパターンが、新しい oracle の ID に合わない** → PostgreSQL の oracle は走るのに何も判定しない
6. **`--bail=1` で、失敗が報告に載らず success になることがある**（220 回中 3 回）
7. （TypeScript 側）組み込みの bounded work が、動きの変わらない改変まで kill と数えていた。Rust に移して測り直すと、本物の穴（生成器が作らない古い行）が 1 つ見えた

- 対策の型: 全件の結果と照合する・「何件判定したか」を出す・改変なしのビルドと突き合わせる・表とソースのキーを突き合わせる

## 資源の事故

- **OOM**: ループの条件を反転する改変で、上流のテストが `warnings` に文字列を積み続けた。oracle 側は予算で止まるが、上流のテストには時間の上限しか無い → ホストのメモリと swap を使い切り、別の作業まで落ちた
  - 対策: 改変を当てたプロセスを `systemd-run --user --scope -p MemoryMax=1024M -p MemorySwapMax=0` で囲み、超えたら「killed (memory)」と記録
- **ビルドが 8.5 GB**: `debug = true` のワークスペースで、テストのバイナリ 1 本 263 MB のうち約 200 MB がデバッグ情報。`CARGO_PROFILE_TEST_DEBUG=0`・`CARGO_INCREMENTAL=0` で 1.9 GB
- **/tmp が tmpfs** で probe のビルドが埋め、リンカが Bus error。/tmp をディスクに戻すと、今度は SQLite の fsync で gap check が 11 分に → DB は `/dev/shm` に

## 既にある道具と比べる

自作した後で調べると、近い道具がすでにあった（2026-12-12 時点）。

| 道具 | 何をするか | 改変の作り方 | 判定 |
|---|---|---|---|
| [Orckales](https://github.com/tunnckoCoreHQ/orckales) 0.1.1 | TanStack Oracles の Rust 版。law も model も Rust で書く | cargo-mutants（改変ごとにビルド） | law ごと |
| [cargo-schemata](https://github.com/t09tanaka/cargo-schemata) 0.8.0 | ソースの写しに全部の改変を埋め込む。`#[mutate]` は要らない | 1 回のビルド | `cargo test` の成否 |
| 自作の schemata | `#[mutate]` を付けた関数に改変を埋め込む | 1 回のビルド | TypeScript の law ごと |

### 同じ oracle・同じ関数で測る

drizzle-rs の「SELECT の列を展開する処理」（2 関数）の law を Orckales で書き、同じテストを 3 つに掛けた。

| 方式 | 改変 | 生き残り | 最初のビルドからの時間 |
|---|---|---|---|
| 自作の schemata | 24 | 6 | 5.3 秒 |
| cargo-schemata | 45 | 3 | 4.9 秒 |
| Orckales | 54（呼び出し先の 9 件を含む） | 4 | 57〜59 秒 |

（どれも 1 job。依存は取得済みで、2〜3 回測った値）

- 1 回のビルドで済む 2 つは、ほぼ同じ速さ。改変ごとにビルドすると約 11 倍
- cargo-schemata の 3 件は、Orckales の 4 件にすべて含まれる。残る 1 件は呼び出し先の関数で、cargo-schemata では対象にしていない
- 改変の種類は補い合う: cargo-schemata は match の腕の削除、自作版は条件を true・false に固定する改変を持つ。改変の件数が違うので、生き残りの数どうしは比べられない

### 「改変ごとのビルド」は遅いのか

組み立てるバイナリの重さで決まる。`core` の 1 行を変えた後の再ビルド（rustc 1.100.1）:

| 組み立てるもの | 再ビルド 1 回 | 382 件なら（ビルドだけ・計算値） |
|---|---|---|
| oracle 用の小さな harness | 1.3 秒 | 約 8 分 |
| drizzle の SQLite のテスト全体 | 12〜13 秒 | 約 80 分 |

- harness の 1.3 秒は、LLD を外すと 2.3 秒、差分コンパイルを切ると 3.2 秒。今の Rust の標準の設定がかなり効いている
- 「改変ごとのビルドは論外」と思っていたが、判定用のバイナリを小さく保てば、件数しだいで使える

### どれを選ぶか

- Rust だけで完結するなら: Orckales で law を書き、改変は cargo-schemata で回す（今回の 45 件はこの形で動いた）
- 1 つの law を TypeScript と Rust の両方に当てたい、「通ったが値が変わらない」改変を区別したいなら: 自作の形
- 測り方の注意: 最初に測った値は cargo-schemata が 18 秒、Orckales が 132 秒で、測り直すと 4.9 秒と 57〜59 秒だった。1 回だけの値で比べない

## 向いている対象・向いていない対象

- 向いている: 規則・状態の遷移、2 つの実装を突き合わせられるもの（2 つの DB、TS と Rust、方言）
- 向いていない: 入力が有限で出力が表として決まる関数 → 全件の差分とゴールデンテスト
- 漏れた改変に合わせて入力を探して足すのは本末転倒。改変は「範囲の中で意味のないコード」を見つける道具にする

## まとめと残っている課題

- law は TypeScript に 1 つ、確かめる相手は Rust、という形は成り立つ
- 実際の OSS でも、生成器を広げるたびに不具合が出た。直した範囲より law の方が広いから
- 測る仕組みは、黙って結果を変える。数字を出す前に「何件判定したか」を確かめる
- 既にある道具で足りる場面は多い。自作に残る理由は「law を TypeScript に 1 つ置ける」ことと「感染しない改変が分かる」こと
- 課題: 2 つの gap check を 1 つの報告にまとめる、MySQL、原典（drizzle-kit）を実際に動かして突き合わせる
