#!fontforge --lang=py -script

# 欧文フォントと BIZ UDゴシック (和文) を合成する前処理を行う。
# UDEV Gothic (https://github.com/yuru7/udev-gothic) の fontforge_script.py を参考にしている。
#
# 使い方: fontforge -script fontforge_script.py --family <name> [options]
#   <name> は fonts/ 以下のディレクトリ名 (例: oneud-gothic)。
#   共通設定 build.ini を読んだあと、fonts/<name>/font.ini で上書きする。
#
# 出力は 欧文 (-eng.ttf) と 和文 (-jp.ttf) の 2 ファイルで、
# fonttools_script.py がヒンティングとマージを行う。

import configparser
import math
import os
import shutil
import sys
from decimal import ROUND_HALF_UP, Decimal

import fontforge
import psMat


def find_family():
    """--family の値を取り出す (他のオプションより先に設定を読むため)"""
    args = sys.argv[1:]
    if "--family" in args:
        i = args.index("--family")
        if i + 1 < len(args):
            return args[i + 1]
    print("Error: --family <name> を指定してください (fonts/ 以下のディレクトリ名)")
    sys.exit(1)


FAMILY = find_family()
FAMILY_DIR = f"fonts/{FAMILY}"
FAMILY_INI = f"{FAMILY_DIR}/font.ini"
if not os.path.isfile(FAMILY_INI):
    print(f"Error: {FAMILY_INI} が見つかりません")
    sys.exit(1)

# iniファイルを読み込む (共通設定 → ファミリー設定の順で上書き)
settings = configparser.ConfigParser(inline_comment_prefixes=None)
settings.read(["build.ini", FAMILY_INI], encoding="utf-8")

VERSION = settings.get("DEFAULT", "VERSION")
FONT_NAME = settings.get("DEFAULT", "FONT_NAME")
JP_FONT = settings.get("DEFAULT", "JP_FONT")
ENG_FONT = settings.get("DEFAULT", "ENG_FONT")
COMMON_SOURCE_DIR = settings.get("DEFAULT", "COMMON_SOURCE_DIR")
BUILD_FONTS_DIR = f"{settings.get('DEFAULT', 'BUILD_FONTS_DIR')}/{FAMILY}"
# ENG_SUBSET = yes のときは tools/prepare_eng.py で前処理した欧文フォントを使う
if settings.getboolean("DEFAULT", "ENG_SUBSET", fallback=False):
    ENG_SOURCE_DIR = f"{settings.get('DEFAULT', 'BUILD_FONTS_DIR')}/_prepared/{FAMILY}"
    if not os.path.isdir(ENG_SOURCE_DIR):
        print(f"Error: {ENG_SOURCE_DIR} がありません。先に uv run tools/prepare_eng.py {FAMILY} を実行してください")
        sys.exit(1)
else:
    ENG_SOURCE_DIR = f"{FAMILY_DIR}/source"
VENDER_NAME = settings.get("DEFAULT", "VENDER_NAME")
FONTFORGE_PREFIX = settings.get("DEFAULT", "FONTFORGE_PREFIX")
IDEOGRAPHIC_SPACE = settings.get("DEFAULT", "IDEOGRAPHIC_SPACE")
NERD_FONT = settings.get("DEFAULT", "NERD_FONT")
WIDTH_35_STR = settings.get("DEFAULT", "WIDTH_35_STR")
HIDDEN_ZENKAKU_SPACE_STR = settings.get("DEFAULT", "HIDDEN_ZENKAKU_SPACE_STR")
JPDOC_STR = settings.get("DEFAULT", "JPDOC_STR")
NERD_FONTS_STR = settings.get("DEFAULT", "NERD_FONTS_STR")
EM_ASCENT = settings.getint("DEFAULT", "EM_ASCENT")
EM_DESCENT = settings.getint("DEFAULT", "EM_DESCENT")
OS2_ASCENT = settings.getint("DEFAULT", "OS2_ASCENT")
OS2_DESCENT = settings.getint("DEFAULT", "OS2_DESCENT")
HALF_WIDTH_12 = settings.getint("DEFAULT", "HALF_WIDTH_12")
FULL_WIDTH_35 = settings.getint("DEFAULT", "FULL_WIDTH_35")
ENG_X_SCALE_12 = settings.getfloat("DEFAULT", "ENG_X_SCALE_12")
ENG_Y_SCALE = settings.getfloat("DEFAULT", "ENG_Y_SCALE")
# 空なら 3:5 幅の横倍率を自動計算する
ENG_X_SCALE_35 = settings.get("DEFAULT", "ENG_X_SCALE_35", fallback="").strip()
ENG_X_SCALE_35 = float(ENG_X_SCALE_35) if ENG_X_SCALE_35 else None
ITALIC_ANGLE = settings.getfloat("DEFAULT", "ITALIC_ANGLE")
JP_ITALIC_SKEW = settings.getfloat("DEFAULT", "JP_ITALIC_SKEW")

COPYRIGHT = settings.get("DEFAULT", "ENG_COPYRIGHT").strip() + """

[BIZ UDGothic]
Copyright 2022 The BIZ UDGothic Project Authors https://github.com/googlefonts/morisawa-biz-ud-gothic

[UDEV Gothic] (ideographic space glyph, build scripts)
Copyright (c) 2022 Yuko OTAWARA https://github.com/yuru7/udev-gothic

[Nerd Fonts] (NF variant only)
Copyright (c) 2014, Ryan L McIntyre https://ryanlmcintyre.com
"""

# (合成後のスタイル, 和文スタイル, 欧文スタイル)
STYLES = [
    ("Regular", "Regular", "Regular"),
    ("Bold", "Bold", "Bold"),
    ("Italic", "Regular", "Italic"),
    ("BoldItalic", "Bold", "BoldItalic"),
]

options = {}
nerd_fonts = []


def main():
    get_options()
    if options.get("unknown-option"):
        usage()
        sys.exit(1)

    # buildディレクトリを作成する
    if os.path.exists(BUILD_FONTS_DIR) and not options.get("do-not-delete-build-dir"):
        shutil.rmtree(BUILD_FONTS_DIR)
    os.makedirs(BUILD_FONTS_DIR, exist_ok=True)

    for merged_style, jp_style, eng_style in STYLES:
        generate_font(jp_style, eng_style, merged_style)
        if options.get("debug"):
            return


def usage():
    print(
        f"Usage: {sys.argv[0]} --family <name> "
        "[--35] [--hidden-zenkaku-space] [--jpdoc] [--nerd-font] "
        "[--do-not-delete-build-dir] [--debug]"
    )


def get_options():
    """オプションを取得する"""
    flags = {
        "--do-not-delete-build-dir": "do-not-delete-build-dir",
        "--hidden-zenkaku-space": "hidden-zenkaku-space",
        "--35": "35",
        "--jpdoc": "jpdoc",
        "--nerd-font": "nerd-font",
        "--debug": "debug",
    }
    args = sys.argv[1:]
    # --family <name> は読み込み時に処理済み
    i = args.index("--family")
    del args[i : i + 2]
    for arg in args:
        if arg in flags:
            options[flags[arg]] = True
        else:
            print(f"Unknown option: {arg}")
            options["unknown-option"] = True
            return


def variant_str():
    """オプション毎のファミリー名修飾子"""
    variant = WIDTH_35_STR if options.get("35") else ""
    variant += HIDDEN_ZENKAKU_SPACE_STR if options.get("hidden-zenkaku-space") else ""
    variant += JPDOC_STR if options.get("jpdoc") else ""
    variant += NERD_FONTS_STR if options.get("nerd-font") else ""
    return variant


def generate_font(jp_style, eng_style, merged_style):
    print(f"=== Generate {merged_style} ({variant_str() or 'default'}) ===")

    jp_font, eng_font = open_fonts(jp_style, eng_style)

    # 欧文フォントの EM を和文 (2048) に揃える
    adjust_em(eng_font)

    # 日本語文書に頻出する記号を英語フォントから削除する (和文側の字形を使う)
    if options.get("jpdoc"):
        remove_jpdoc_symbols(eng_font)

    # いくつかのグリフ形状に調整を加える
    adjust_some_glyph(jp_font, eng_font)

    # 欧文と重複する和文グリフを削除する (欧文優先)
    delete_duplicate_glyphs(jp_font, eng_font)

    # 和文グリフの斜体を生成する
    if "Italic" in merged_style:
        transform_italic_glyphs(jp_font)

    if options.get("35"):
        adjust_width_35_eng(eng_font)
        adjust_width_35_jp(jp_font)
    else:
        transform_half_width(eng_font)
        down_scale_redundant_size_glyph(eng_font)

    # 和文側の GPOS (カーニング等) は等幅フォントでは不要なので削除する。
    # GSUB (縦書き vert 等) は残す。
    remove_lookups(jp_font, remove_gsub=False, remove_gpos=True)

    # 全角スペースを可視化する
    if not options.get("hidden-zenkaku-space"):
        visualize_zenkaku_space(jp_font)

    # Nerd Fonts のグリフを追加する
    if options.get("nerd-font"):
        add_nerd_font_glyphs(jp_font, eng_font)

    # macOS で post テーブルのエラーになるのを防ぐため、重複グリフ名をリネーム
    rename_duplicate_glyph_names(eng_font)
    rename_duplicate_glyph_names(jp_font)

    # メタデータを編集する
    cap_height = round_half_up(eng_font[0x0048].boundingBox()[3])
    x_height = round_half_up(eng_font[0x0078].boundingBox()[3])
    variant = variant_str()
    edit_meta_data(eng_font, merged_style, variant, cap_height, x_height)
    edit_meta_data(jp_font, merged_style, variant, cap_height, x_height)

    # ttf に保存。ヒンティングは後で ttfautohint で付け直す
    base = f"{BUILD_FONTS_DIR}/{FONTFORGE_PREFIX}{FONT_NAME}{variant}-{merged_style}"
    eng_font.generate(f"{base}-eng.ttf")
    jp_font.generate(f"{base}-jp.ttf")

    jp_font.close()
    eng_font.close()


def round_half_up(value):
    return int(Decimal(str(value)).quantize(Decimal("0"), ROUND_HALF_UP))


def open_fonts(jp_style: str, eng_style: str):
    """フォントを開き、参照グリフを解除する"""
    jp_font = fontforge.open(
        f"{COMMON_SOURCE_DIR}/{JP_FONT.replace('{style}', jp_style)}"
    )
    eng_font = fontforge.open(
        f"{ENG_SOURCE_DIR}/{ENG_FONT.replace('{style}', eng_style)}"
    )
    for font in (jp_font, eng_font):
        font.selection.none()
        for glyph in font.glyphs():
            if glyph.isWorthOutputting():
                font.selection.select(("more", None), glyph)
        font.unlinkReferences()
        font.selection.none()
    return jp_font, eng_font


def adjust_em(font):
    """EM を揃える (fontforge は em 変更時にアウトラインも拡大する)"""
    font.em = EM_ASCENT + EM_DESCENT


def adjust_some_glyph(jp_font, eng_font):
    """いくつかのグリフ形状に調整を加える"""
    # 全角括弧は和文側を優先するため欧文から削除
    for uni in (0xFF5B, 0xFF5D):
        if uni in eng_font:
            eng_font[uni].clear()

    full_width = jp_font[0x3042].width
    # 全角括弧の開きを広くする
    for uni in (0xFF08, 0xFF3B, 0xFF5B):
        glyph = jp_font[uni]
        glyph.transform(psMat.translate(-(full_width / 6), 0))
        glyph.width = full_width
    for uni in (0xFF09, 0xFF3D, 0xFF5D):
        glyph = jp_font[uni]
        glyph.transform(psMat.translate(full_width / 6, 0))
        glyph.width = full_width

    # 一部の全角記号の可読性を上げるため拡大する
    for uni in (0xFF1B, 0xFF1A, 0xFF07, 0xFF02, 0xFF0C, 0xFF0E):
        if uni in jp_font and jp_font[uni].isWorthOutputting():
            scale_glyph(jp_font[uni], 1.15, 1.2)


def scale_glyph(glyph, scale_x, scale_y):
    """グリフの中心位置を基点としてスケールする"""
    original_width = glyph.width
    before = glyph.boundingBox()
    glyph.transform(psMat.scale(scale_x, scale_y))
    after = glyph.boundingBox()
    glyph.transform(
        psMat.translate(
            (before[0] + before[2]) / 2 - (after[0] + after[2]) / 2,
            (before[1] + before[3]) / 2 - (after[1] + after[3]) / 2,
        )
    )
    glyph.width = original_width


def delete_duplicate_glyphs(jp_font, eng_font):
    """欧文フォントに存在するコードポイントを和文フォントから削除する"""
    eng_font.selection.none()
    jp_font.selection.none()
    eng_unicodes = {
        g.unicode for g in eng_font.glyphs() if g.isWorthOutputting() and g.unicode > 0
    }
    for glyph in jp_font.glyphs():
        if glyph.unicode in eng_unicodes:
            glyph.clear()


def remove_lookups(font, remove_gsub=True, remove_gpos=True):
    if remove_gsub:
        for lookup in font.gsub_lookups:
            font.removeLookup(lookup)
    if remove_gpos:
        for lookup in font.gpos_lookups:
            font.removeLookup(lookup)


def transform_italic_glyphs(font):
    """和文グリフを機械的に傾ける"""
    font.italicangle = -ITALIC_ANGLE
    skew = JP_ITALIC_SKEW * math.pi / 180
    # 字面の中心 (おおよそ高さ 600) が動かないように左へ戻す
    shift = -math.tan(skew) * 600
    for glyph in font.glyphs():
        orig_width = glyph.width
        glyph.transform(psMat.skew(skew))
        glyph.transform(psMat.translate(shift, 0))
        glyph.width = orig_width


def remove_jpdoc_symbols(eng_font):
    """日本語文書に頻出する記号を欧文フォントから削除する"""
    singles = [
        0x00A7, 0x00B1, 0x00B6, 0x00F7, 0x00D7, 0x21D2, 0x21D4, 0x25CB, 0x25E5,
        0x25EF, 0x221A, 0x221E, 0x2010, 0x2026, 0x2030, 0x2200, 0x2208, 0x220B,
        0x2211, 0x2225,
    ]  # fmt: skip
    ranges = [
        (0x25A0, 0x25A1), (0x25B2, 0x25B3), (0x25BC, 0x25BD), (0x25C6, 0x25C7),
        (0x25CE, 0x25CF), (0x2018, 0x201A), (0x201C, 0x201E), (0x2020, 0x2021),
        (0x2190, 0x2193), (0x2202, 0x2203), (0x2227, 0x222C), (0x2260, 0x2261),
        (0x2282, 0x2283), (0x2286, 0x2287), (0x2500, 0x257F),
    ]  # fmt: skip
    targets = set(singles)
    for start, end in ranges:
        targets.update(range(start, end + 1))
    for glyph in eng_font.glyphs():
        if glyph.unicode in targets and glyph.isWorthOutputting():
            glyph.clear()


def transform_half_width(eng_font):
    """欧文を 半角:全角 = 1:2 になるよう縮小・センタリングする"""
    before_width = eng_font[0x0030].width
    for glyph in eng_font.glyphs():
        if glyph.width <= 0:
            continue
        after_width = HALF_WIDTH_12 * max(1, round(glyph.width / before_width))
        glyph.transform(psMat.scale(ENG_X_SCALE_12, ENG_Y_SCALE))
        glyph.transform(psMat.translate((after_width - glyph.width) / 2, 0))
        glyph.width = after_width
        # 幾何学模様 (U+25A0-U+25FF) は横幅をはみ出しすぎるので縮小する
        if 0x25A0 <= glyph.unicode <= 0x25FF:
            scale_glyph(glyph, 0.91, 0.91)


def down_scale_redundant_size_glyph(eng_font):
    """左右対称に規定幅からはみ出した記号類を幅内に収める"""
    for glyph in eng_font.glyphs():
        if glyph.width <= 0 or not glyph.isWorthOutputting():
            continue
        xmin, _, xmax, _ = glyph.boundingBox()
        u = glyph.unicode
        if (
            -45 < xmin < 0
            and abs(xmin) - 40 < xmax - glyph.width < abs(xmin) + 40
            and not (0x0020 <= u <= 0x02AF)  # Latin 系は意図的なはみ出しとみなす
            and not (0xE0B0 <= u <= 0xE0D7)  # Powerline
            and not (0x2500 <= u <= 0x259F)  # 罫線・ブロック要素
            and not (0x2800 <= u <= 0x28FF)  # 点字
        ):
            scale_glyph(glyph, 1 + (xmin / glyph.width) * 2, 1)


def adjust_width_35_eng(eng_font):
    """欧文を 半角:全角 = 3:5 幅にする"""
    original_half_width = eng_font[0x0030].width
    after_width = int(FULL_WIDTH_35 * 3 / 5)
    if ENG_X_SCALE_35 is None:
        # 半角幅に合わせて横に伸縮する (余白も同じ比率で伸縮する)
        x_scale = after_width / original_half_width
        centering = False
    else:
        # 指定の倍率で伸縮し、足りない分は左右の余白で調整する
        x_scale = ENG_X_SCALE_35
        centering = True
    for glyph in eng_font.glyphs():
        if glyph.width <= 0:
            continue
        multiply = max(1, round(glyph.width / original_half_width))
        if multiply == 2:
            # 欧文フォント自身の全角グリフ (Iosevka の矢印など) は和文の全角幅に揃える
            new_width = FULL_WIDTH_35
            glyph.transform(psMat.scale(FULL_WIDTH_35 / glyph.width, ENG_Y_SCALE))
            glyph.width = new_width
            continue
        glyph.transform(psMat.scale(x_scale, ENG_Y_SCALE))
        if centering:
            new_width = after_width * multiply
            glyph.transform(psMat.translate((new_width - glyph.width) / 2, 0))
        glyph.width = after_width * multiply


def adjust_width_35_jp(jp_font):
    """和文を 半角:全角 = 3:5 幅にする"""
    after_width = int(FULL_WIDTH_35 * 3 / 5)
    jp_full_width = jp_font[0x3000].width
    jp_half_width = jp_full_width / 2
    for glyph in jp_font.glyphs():
        if glyph.width == jp_half_width:
            glyph.transform(psMat.translate((after_width - glyph.width) / 2, 0))
            glyph.width = after_width
        elif glyph.width == jp_full_width:
            glyph.transform(psMat.translate((FULL_WIDTH_35 - glyph.width) / 2, 0))
            glyph.width = FULL_WIDTH_35


def visualize_zenkaku_space(jp_font):
    """全角スペースを可視化する (UDEV Gothic のグリフを流用)"""
    glyph = jp_font[0x3000]
    width_to = glyph.width
    glyph.clear()
    jp_font.mergeFonts(fontforge.open(f"{COMMON_SOURCE_DIR}/{IDEOGRAPHIC_SPACE}"))
    glyph = jp_font[0x3000]
    glyph.transform(psMat.translate((width_to - glyph.width) / 2, 0))
    glyph.width = width_to


def add_nerd_font_glyphs(jp_font, eng_font):
    """Nerd Fonts のグリフを追加する"""
    half_width = eng_font[0x0030].width
    # スタイル毎に開き直す (変形を重ねがけしないため)。
    # マージ後に close すると generate 時にクラッシュするため、開いたままにしておく
    nerd_font = fontforge.open(f"{COMMON_SOURCE_DIR}/{NERD_FONT}")
    nerd_fonts.append(nerd_font)
    nerd_font.em = EM_ASCENT + EM_DESCENT
    names = set()
    for g in nerd_font.glyphs():
        g.glyphname = f"{g.glyphname}-nf"
        if g.glyphname in names:
            g.glyphname = f"{g.glyphname}-{g.encoding}"
        names.add(g.glyphname)
    for g in nerd_font.glyphs():
        if g.width <= 0:
            continue
        if 0xE0B0 <= g.unicode <= 0xE0D7:
            # Powerline: 幅いっぱい、行の高さいっぱいに広げる
            if g.width != half_width:
                g.transform(psMat.scale(half_width / g.width, 1))
            g.transform(psMat.scale(1, 1.21))
            g.transform(psMat.translate(0, -24))
        elif g.width < (EM_ASCENT + EM_DESCENT) * 0.6:
            # 幅が狭いグリフは中央寄せする
            g.transform(psMat.translate((half_width - g.width) / 2, 0))
        # 幅の広いアイコンは縮小せず右にはみ出させる (Nerd Fonts 非 Mono 版と同じ挙動。
        # アイコンの後ろにスペースを置く前提)
        g.width = half_width
    # 既存の同じコードポイントは Nerd Fonts を優先
    nerd_unicodes = {g.unicode for g in nerd_font.glyphs() if g.unicode > 0}
    for font in (jp_font, eng_font):
        for glyph in font.glyphs():
            if glyph.unicode in nerd_unicodes:
                glyph.clear()
    jp_font.mergeFonts(nerd_font)


def rename_duplicate_glyph_names(font):
    """重複するグリフ名を持つグリフをリネームする"""
    names = set()
    for glyph in font.glyphs():
        if glyph.glyphname in names:
            glyph.glyphname = f"{glyph.glyphname}_{glyph.encoding}"
        else:
            names.add(glyph.glyphname)


def edit_meta_data(font, style: str, variant: str, cap_height: int, x_height: int):
    """フォント内のメタデータを編集する"""
    font.ascent = EM_ASCENT
    font.descent = EM_DESCENT

    font.os2_typoascent = OS2_ASCENT
    font.os2_typodescent = -OS2_DESCENT
    font.os2_typolinegap = 0
    font.os2_winascent = OS2_ASCENT
    font.os2_windescent = OS2_DESCENT
    font.hhea_ascent = OS2_ASCENT
    font.hhea_descent = -OS2_DESCENT
    font.hhea_linegap = 0

    font.os2_xheight = x_height
    font.os2_capheight = cap_height
    font.os2_weight = 700 if "Bold" in style else 400

    font.sfnt_names = (
        (
            "English (US)",
            "License",
            "This Font Software is licensed under the SIL Open Font License, "
            "Version 1.1. This license is available with a FAQ at: "
            "https://openfontlicense.org",
        ),
        ("English (US)", "License URL", "https://openfontlicense.org"),
        ("English (US)", "Version", VERSION),
    )
    font.familyname = f"{FONT_NAME} {variant}".strip()
    font.fontname = f"{FONT_NAME}{variant}-{style}".replace(" ", "")
    font.fullname = f"{FONT_NAME} {variant}".strip() + f" {style}"
    font.os2_vendor = VENDER_NAME
    font.copyright = COPYRIGHT


if __name__ == "__main__":
    main()
