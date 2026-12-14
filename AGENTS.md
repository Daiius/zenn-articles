# AGENTS.md

Zenn の記事のリポジトリです。Zenn が読むのは `articles/` と `books/` だけです。

## HTML の図を使う記事は `src/` で書く

Zenn の `html-embed`（コードブロックに書いた HTML と CSS を図として表示する機能、Beta）は、
1 つの図で数十行になります。記事の本文に直接書くと読み書きしにくいので、図を別ファイルに分けています。

| 置き場所 | 中身 |
|---|---|
| `src/articles/<slug>.md` | 編集する記事 |
| `src/figures/<slug>/<name>.html` | 図の HTML と `<style>` |
| `articles/<slug>.md` | 図を埋め込んだ生成物。Zenn が読むのはこちら |
| `scripts/embed-figures.mjs` | 書き出す道具 |

- **`src/articles/` に元がある記事は、`articles/` 側を編集しない。** 生成物の末尾に
  `<!-- generated: … -->` のコメントがあれば、その記事は生成物です。
- 図を置く所には、`src/` からの相対パスで次の 1 行を書く。

  ```markdown
  @[html-embed](figures/<slug>/<name>.html)
  ```

- 書き出しは `pnpm figures`。保存のたびに書き出すなら `pnpm figures:watch`。
  生成物が古くないかは `node scripts/embed-figures.mjs --check` で確かめる。
- **コミットには `src/` と `articles/` の両方を含める。** 生成物も Zenn が読むので、リポジトリに入れます。
- `articles/` 側を手で編集すると、道具は上書きせずに止まります。変更を `src/` 側へ移してから
  `--force` を付けて書き出します。
- HTML の図を使わない記事は、これまでどおり `articles/` に直接書きます。

### 図を書くときの制限

Zenn 側の仕様です（[お知らせ](https://info.zenn.dev/2026-11-11-html-embed)）。Beta なので変わる場合があります。

- 中身は HTML と `<style>` だけ。JavaScript、リンクでの移動、フォーム、外部の CSS やフォントは使えない
- 1 つの図は 50KB まで、高さは 500px まで（超えると図の中でスクロール）
- 幅は PC で約 700px、スマホで約 340px。両方で 500px に収まるかを確かめる
- ダークモードでは `<html>` に `data-theme="dark"` が付く。背景色を明示し、両方の色を用意する
- 文字は 12px 以上。色だけで区別せず、ラベルも付ける

## そのほか

- `figures/`（リポジトリ直下）には、別の記事の図を作る Python スクリプトがあります。`src/figures/` とは別物です。
- プレビューは `pnpm preview`（ポート 8601）。
