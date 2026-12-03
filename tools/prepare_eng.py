"""欧文フォントの前処理: 使われないグリフを取り除く

使い方: uv run tools/prepare_eng.py <family>

fonts/<family>/font.ini で ENG_SUBSET = yes のときだけ処理する。
fonts/<family>/source/ の欧文フォントから、cmap と GSUB のどこからも
到達できないグリフを削除して build/_prepared/<family>/ に書き出す。

Iosevka のようにグリフ数の多いフォントは、fontforge で書き出し直すと
GPOS の mark lookup が 16bit オフセットの上限を超えて壊れることがある
(fontforge は同じアンカーを共有せずに書き出すため)。
不要なグリフを先に削っておくとこれを避けられる。

ENG_SUBSET_EXCLUDE に書いた文字も取り除く (例: U+1ABB-1ABD U+1AC5)。
その文字だけを位置調整する巨大な lookup があるとき、文字ごと外すと
lookup も一緒に消える。
"""

import configparser
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

STYLES = ["Regular", "Bold", "Italic", "BoldItalic"]


def parse_unicodes(text: str) -> set[int]:
    """'U+1ABB-1ABD U+1AC5' のような指定をコードポイントの集合にする"""
    result = set()
    for item in text.replace(",", " ").split():
        item = item.upper().removeprefix("U+")
        start, _, end = item.partition("-")
        result.update(range(int(start, 16), int(end or start, 16) + 1))
    return result


def main():
    if len(sys.argv) != 2 or not Path(f"fonts/{sys.argv[1]}/font.ini").is_file():
        print(f"Usage: {sys.argv[0]} <family>  (family: fonts/ 以下のディレクトリ名)")
        sys.exit(1)
    family = sys.argv[1]

    settings = configparser.ConfigParser()
    settings.read(["build.ini", f"fonts/{family}/font.ini"], encoding="utf-8")
    if not settings.getboolean("DEFAULT", "ENG_SUBSET", fallback=False):
        return
    eng_font = settings.get("DEFAULT", "ENG_FONT")
    exclude = parse_unicodes(settings.get("DEFAULT", "ENG_SUBSET_EXCLUDE", fallback=""))
    out_dir = Path(settings.get("DEFAULT", "BUILD_FONTS_DIR")) / "_prepared" / family
    out_dir.mkdir(parents=True, exist_ok=True)

    for style in STYLES:
        name = eng_font.replace("{style}", style)
        src = Path(f"fonts/{family}/source/{name}")
        font = TTFont(src)
        before = len(font.getGlyphOrder())

        options = subset.Options()
        options.layout_features = ["*"]  # GSUB/GPOS の機能はすべて残す
        options.layout_scripts = ["*"]
        options.name_IDs = ["*"]
        options.name_languages = ["*"]
        options.name_legacy = True
        options.glyph_names = True
        options.notdef_glyph = True
        options.notdef_outline = True
        options.recommended_glyphs = True
        options.hinting = True
        options.legacy_kern = True
        options.drop_tables = []
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=set(font.getBestCmap()) - exclude)
        subsetter.subset(font)

        font.save(out_dir / name)
        print(f"{src} -> {out_dir / name}: {before} -> {len(font.getGlyphOrder())} glyphs")


if __name__ == "__main__":
    main()
