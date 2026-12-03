#!/usr/bin/env python3

# fontforge_script.py が出力した (ファミリー毎の build/<family>/ にある) 欧文 / 和文 ファイルに
# ヒンティングを付け、1 つのフォントにマージしてテーブルを整える。
# UDEV Gothic (https://github.com/yuru7/udev-gothic) の fonttools_script.py を参考にしている。

import configparser
import copy
import glob
import os
import sys
from pathlib import Path

from fontTools import merge, ttLib
from ttfautohint import options, ttfautohint

# 第一引数: ファミリー名 (fonts/ 以下のディレクトリ名)
if len(sys.argv) < 2 or not os.path.isfile(f"fonts/{sys.argv[1]}/font.ini"):
    print(f"Usage: {sys.argv[0]} <family> [variant]  (family: fonts/ 以下のディレクトリ名)")
    sys.exit(1)
FAMILY = sys.argv[1]

settings = configparser.ConfigParser()
settings.read(["build.ini", f"fonts/{FAMILY}/font.ini"], encoding="utf-8")

FONT_NAME = settings.get("DEFAULT", "FONT_NAME")
FONTFORGE_PREFIX = settings.get("DEFAULT", "FONTFORGE_PREFIX")
BUILD_FONTS_DIR = f"{settings.get('DEFAULT', 'BUILD_FONTS_DIR')}/{FAMILY}"
HALF_WIDTH_12 = settings.getint("DEFAULT", "HALF_WIDTH_12")
FULL_WIDTH_35 = settings.getint("DEFAULT", "FULL_WIDTH_35")
WIDTH_35_STR = settings.get("DEFAULT", "WIDTH_35_STR")
UNDERLINE_POSITION = settings.getint("DEFAULT", "UNDERLINE_POSITION")
UNDERLINE_THICKNESS = settings.getint("DEFAULT", "UNDERLINE_THICKNESS")


def main():
    # 第二引数: 特定のバリエーション (例: "35", "HS") のみ処理する
    specific_variant = sys.argv[2] if len(sys.argv) > 2 else ""
    pattern = f"{BUILD_FONTS_DIR}/{FONTFORGE_PREFIX}{FONT_NAME}{specific_variant}-*-eng.ttf"
    paths = [Path(p) for p in glob.glob(pattern)]
    if not paths:
        print(f"Error: {pattern} not found")
        sys.exit(1)

    for eng_path in paths:
        # ファイル名: fontforge_<FONT_NAME><variant>-<style>-eng.ttf
        stem = eng_path.stem.removeprefix(f"{FONTFORGE_PREFIX}{FONT_NAME}")
        variant, style, _ = stem.rsplit("-", 2)
        jp_path = eng_path.with_name(eng_path.name.replace("-eng.ttf", "-jp.ttf"))
        hinted_path = eng_path.with_name(eng_path.name.replace("-eng.ttf", "-eng-hinted.ttf"))
        out_path = Path(BUILD_FONTS_DIR) / f"{FONT_NAME.replace(' ', '')}{variant}-{style}.ttf"

        print(f"edit {eng_path} -> {out_path}")
        add_hinting(eng_path, hinted_path)
        build(hinted_path, jp_path, out_path, style, flag_35=WIDTH_35_STR in variant)

        for p in (eng_path, jp_path, hinted_path):
            os.remove(p)


def add_hinting(input_path: Path, output_path: Path):
    """欧文側に ttfautohint でヒンティングを付ける"""
    args = [
        "-l", "6", "-r", "45", "-D", "latn", "-f", "none",
        "-S", "-W", "-X", "14-", "-x", "0", "-I",
        str(input_path), str(output_path),
    ]  # fmt: skip
    ttfautohint(**options.parse_args(args))


def build(eng_path: Path, jp_path: Path, out_path: Path, style: str, flag_35: bool):
    jp = ttLib.TTFont(jp_path)
    # 縦書きメトリクスは欧文側に無いためマージできない。削除する
    for tag in ("vhea", "vmtx"):
        if tag in jp:
            del jp[tag]
    # 異体字シーケンス (cmap format 14) はマージで失われるので退避しておく
    jp_cmap14 = next(
        (t for t in jp["cmap"].tables if t.format == 14), None
    )
    jp_cmap14 = copy.deepcopy(jp_cmap14)
    jp.save(jp_path)

    merged = merge.Merger().merge([str(eng_path), str(jp_path)])

    fix_os2_table(merged, style, flag_35)
    fix_post_table(merged, flag_35)
    restore_cmap14(merged, jp_cmap14)
    fix_name_table(merged)

    merged.save(out_path)


def fix_os2_table(font, style: str, flag_35: bool):
    os2 = font["OS/2"]
    os2.xAvgCharWidth = FULL_WIDTH_35 * 3 // 5 if flag_35 else HALF_WIDTH_12

    # fsSelection: bit0 ITALIC, bit5 BOLD, bit6 REGULAR, bit8 WWS
    fs = {
        "Regular": 0b1_0100_0000,
        "Bold": 0b1_0010_0000,
        "Italic": 0b1_0000_0001,
        "BoldItalic": 0b1_0010_0001,
    }[style]
    os2.fsSelection = fs
    head = font["head"]
    head.macStyle = (1 if "Bold" in style else 0) | (2 if "Italic" in style else 0)

    panose = os2.panose
    panose.bFamilyType = 2
    panose.bSerifStyle = 11
    panose.bWeight = 8 if "Bold" in style else 5
    panose.bProportion = 3 if flag_35 else 9  # 9 = Monospaced
    panose.bContrast = 2
    panose.bStrokeVariation = 2
    panose.bArmStyle = 3
    panose.bLetterForm = 2
    panose.bMidline = 2
    panose.bXHeight = 7


def fix_post_table(font, flag_35: bool):
    post = font["post"]
    post.isFixedPitch = 0 if flag_35 else 1
    post.underlinePosition = UNDERLINE_POSITION
    post.underlineThickness = UNDERLINE_THICKNESS


def fix_name_table(font):
    """サブファミリー名 / フルネームの "BoldItalic" を "Bold Italic" にする"""
    for record in font["name"].names:
        if record.nameID in (2, 4):
            text = record.toUnicode()
            if "BoldItalic" in text:
                record.string = text.replace("BoldItalic", "Bold Italic")


def restore_cmap14(font, cmap14):
    """和文フォントの異体字シーケンスを復元する"""
    if cmap14 is None:
        return
    glyph_names = set(font.getGlyphOrder())
    for uv, entries in list(cmap14.uvsDict.items()):
        cmap14.uvsDict[uv] = [
            (u, name) for u, name in entries if name is None or name in glyph_names
        ]
    font["cmap"].tables.append(cmap14)


if __name__ == "__main__":
    main()
