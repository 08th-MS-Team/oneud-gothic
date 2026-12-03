#!/usr/bin/env bash
# フォントをビルドして release_files/ にまとめる
#
# 必要なもの: fontforge (Python 拡張付き), uv
#   Ubuntu/Debian: sudo apt install fontforge python3-fontforge
#   macOS:         brew install fontforge
#
# 使い方:
#   ./make.sh                     全ファミリーの全バリエーション
#   ./make.sh oneud-gothic        指定したファミリーの全バリエーション (複数指定可)
#   ./make.sh --debug [family]    Regular の通常版のみ build/<family>/ に出力 (動作確認用)
#
# ファミリーは fonts/ 以下のディレクトリ (fonts/<family>/font.ini) です。

set -euo pipefail
cd "$(dirname "$0")"

FONTFORGE="${FONTFORGE:-fontforge}"
VERSION="$(sed -n 's/^VERSION *= *//p' build.ini | tr -d '\r')"
JOBS="${JOBS:-$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 2)}"

debug=0
if [[ "${1:-}" == "--debug" ]]; then
    debug=1
    shift
fi

if (( $# == 0 )); then
    families=()
    for d in fonts/*/; do
        families+=("$(basename "$d")")
    done
else
    families=("$@")
fi
for family in "${families[@]}"; do
    if [[ ! -f "fonts/$family/font.ini" ]]; then
        echo "fonts/$family/font.ini が見つかりません" >&2
        exit 1
    fi
done

uv sync --quiet

# 欧文フォントの前処理 (font.ini で ENG_SUBSET = yes のファミリーのみ)
for family in "${families[@]}"; do
    uv run --quiet tools/prepare_eng.py "$family"
done

if (( debug )); then
    for family in "${families[@]}"; do
        "$FONTFORGE" -quiet -lang=py -script fontforge_script.py --family "$family" --debug
        uv run fonttools_script.py "$family"
    done
    exit 0
fi

build_variant() {
    # $1: ファミリー, $2: fontforge オプション, $3: fonttools に渡すバリエーション名
    echo "=== build: family=$1 options='$2' variant='$3' ==="
    local log="build/$1/log_${3:-default}.txt"
    # shellcheck disable=SC2086
    if ! { "$FONTFORGE" -quiet -lang=py -script fontforge_script.py --family "$1" \
            --do-not-delete-build-dir $2 \
            && uv run --quiet fonttools_script.py "$1" "$3"; } > "$log" 2>&1; then
        echo "FAILED: family=$1 options='$2' (see $log)" >&2
        touch "build/$1/FAILED_${3:-default}"
    elif grep -q "into a 16-bit field" "$log"; then
        # fontforge は lookup が 16bit オフセットの上限を超えても警告だけで書き出してしまう
        echo "FAILED: family=$1 options='$2': GPOS/GSUB が上限を超えました (see $log)" >&2
        touch "build/$1/FAILED_${3:-default}"
    fi
}

# "fontforge オプション|バリエーション名"
VARIANTS=(
    "--nerd-font|NF"
    "--35 --nerd-font|35NF"
    "|"
    "--35|35"
    "--jpdoc|JPDOC"
    "--35 --jpdoc|35JPDOC"
    "--hidden-zenkaku-space|HS"
    "--hidden-zenkaku-space --35|35HS"
    "--hidden-zenkaku-space --jpdoc|HSJPDOC"
    "--hidden-zenkaku-space --35 --jpdoc|35HSJPDOC"
)

for family in "${families[@]}"; do
    rm -rf "build/$family"
    mkdir -p "build/$family"
done

for family in "${families[@]}"; do
    for v in "${VARIANTS[@]}"; do
        build_variant "$family" "${v%%|*}" "${v##*|}" &
        # 同時実行数を制限する
        while (( $(jobs -rp | wc -l) >= JOBS )); do wait -n || true; done
    done
done
wait

failed=0
for family in "${families[@]}"; do
    if compgen -G "build/$family/FAILED_*" > /dev/null; then
        echo "ビルドに失敗したバリエーションがあります: build/$family/log_*.txt を確認してください" >&2
        failed=1
    fi
done
(( failed )) && exit 1

# 配布用にファミリー毎に振り分ける
for family in "${families[@]}"; do
    font_name="$(sed -n 's/^FONT_NAME *= *//p' "fonts/$family/font.ini" | tr -d ' \r')"
    out="release_files/${font_name}_${VERSION}"
    out_hs="release_files/${font_name}_HS_${VERSION}"
    out_nf="release_files/${font_name}_NF_${VERSION}"
    rm -rf "$out" "$out_hs" "$out_nf"
    mkdir -p "$out" "$out_hs" "$out_nf"
    mv build/"$family"/"${font_name}"*HS*-*.ttf "$out_hs/"
    mv build/"$family"/"${font_name}"*NF*-*.ttf "$out_nf/"
    mv build/"$family"/"${font_name}"*-*.ttf "$out/"
    for d in "$out" "$out_hs" "$out_nf"; do
        cp "fonts/$family/LICENSE" "$d/"
    done
done

echo "done: release_files/"
ls -R release_files
