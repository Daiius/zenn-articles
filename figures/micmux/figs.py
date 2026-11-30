"""micmux の記事（articles/micmux-ssh-microphone-forwarding.md）の html-embed 図 2 つを生成する。

python3 figures/micmux/figs.py toggle    # 「おおよその仕組み」の図を標準出力へ
python3 figures/micmux/figs.py seq       # 「シーケンス図」の図を標準出力へ
python3 figures/micmux/figs.py --check   # 記事の図が生成結果と同じか確かめる（違えば終了コード 1）
python3 figures/micmux/figs.py --write   # 記事の図を生成結果に差し替える（図のブロック以外は触らない）

図を直すときは、記事ではなくここのスクリプトを直して --write する。

Zenn の html-embed は 1 つ 50KB まで、iframe の高さは 500px で頭打ち（はみ出しはスクロールもできない）。
幅 680px 未満では狭い版の SVG に切り替える。どちらの幅でも 500px に収めること。
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import seqfig
import toggle

ARTICLE = Path(__file__).resolve().parents[2] / "articles/micmux-ssh-microphone-forwarding.md"
FONT = 'system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif'
BP = 680  # これ未満の幅で狭い版にする
MAX_BYTES = 50 * 1024
BUTTON = ("display:flex;align-items:center;justify-content:center;min-height:42px;border:1.5px solid #cbd5e1;"
          "border-radius:10px;background:#fff;cursor:pointer;user-select:none;-webkit-tap-highlight-color:transparent")


def switch_css(p):
    return f""".{p} .wide{{display:block}}.{p} .narrow{{display:none}}
@media (max-width:{BP - 1}px){{.{p} .wide{{display:none}}.{p} .narrow{{display:block}}}}"""


# 名前 -> (図を差し込む節の見出し, 生成する関数)
FIGS = {
    "toggle": ("### おおよその仕組み", lambda: toggle.toggle(FONT, BUTTON, switch_css)),
    "seq": ("### シーケンス図", lambda: seqfig.seq(FONT, BUTTON, BP, switch_css)),
}


def block(name):
    body = FIGS[name][1]()
    if len(body.encode()) > MAX_BYTES:
        sys.exit(f"{name}: {MAX_BYTES} バイトを超えている")
    return f"```html-embed\n{body}\n```\n"


def locate(text, heading):
    """見出しの節にある html-embed ブロックの範囲を返す"""
    if text.count(f"\n{heading}\n") != 1:
        sys.exit(f"見出しが 1 つに決まらない: {heading}")
    h = text.index(f"\n{heading}\n") + 1
    end = text.find("\n## ", h)
    sub = text.find("\n### ", h)
    end = min((e for e in (end, sub) if e != -1), default=len(text))
    if text.count("\n```html-embed\n", h, end) != 1:
        sys.exit(f"html-embed のブロックが 1 つに決まらない: {heading}")
    a = text.index("\n```html-embed\n", h, end) + 1
    b = text.find("\n```\n", a, end + 1)
    if b == -1:
        sys.exit(f"html-embed のブロックが閉じていない: {heading}")
    return a, b + len("\n```\n")


def main(arg):
    if arg in FIGS:
        sys.stdout.write(block(arg))
        return 0
    if arg not in ("--check", "--write"):
        sys.exit(__doc__)
    text = new = ARTICLE.read_text(encoding="utf-8")
    stale = []
    for name, (heading, _) in FIGS.items():
        a, b = locate(new, heading)
        want = block(name)
        if new[a:b] != want:
            stale.append(name)
            new = new[:a] + want + new[b:]
    if arg == "--write" and new != text:
        ARTICLE.write_text(new, encoding="utf-8")
    print(f"{'差し替えた' if arg == '--write' else '生成結果と違う'}図: {', '.join(stale)}" if stale else "記事の図は生成結果と同じ")
    return 1 if stale and arg == "--check" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) == 2 else ""))
