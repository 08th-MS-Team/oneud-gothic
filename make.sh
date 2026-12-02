#!/usr/bin/env bash
# 全バリエーションをビルドして release_files/ にまとめる
#
# 必要なもの: fontforge (Python 拡張付き), uv
#   Ubuntu/Debian: sudo apt install fontforge python3-fontforge
#   macOS:         brew install fontforge
#
# 使い方:
#   ./make.sh            全バリエーション
#   ./make.sh --debug    Regular の通常版のみ (動作確認用)

set -euo pipefail
cd "$(dirname "$0")"

FONTFORGE="${FONTFORGE:-fontforge}"
VERSION="$(sed -n 's/^VERSION *= *//p' build.ini)"
FONT_NAME="$(sed -n 's/^FONT_NAME *= *//p' build.ini | tr -d ' ')"
JOBS="${JOBS:-$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 2)}"

uv sync --quiet

build_variant() {
    # $1: fontforge オプション, $2: fonttools に渡すバリエーション名
    echo "=== build: options='$1' variant='$2' ==="
    # shellcheck disable=SC2086
    local log="build/log_${2:-default}.txt"
    if ! { "$FONTFORGE" -quiet -lang=py -script fontforge_script.py --do-not-delete-build-dir $1 \
            && uv run --quiet fonttools_script.py "$2"; } > "$log" 2>&1; then
        echo "FAILED: options='$1' (see $log)" >&2
        touch "build/FAILED_${2:-default}"
    fi
}

rm -rf build
mkdir -p build

if [[ "${1:-}" == "--debug" ]]; then
    "$FONTFORGE" -quiet -lang=py -script fontforge_script.py --debug
    uv run fonttools_script.py
    exit 0
fi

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

for v in "${VARIANTS[@]}"; do
    build_variant "${v%%|*}" "${v##*|}" &
    # 同時実行数を制限する
    while (( $(jobs -rp | wc -l) >= JOBS )); do wait -n || true; done
done
wait
if compgen -G "build/FAILED_*" > /dev/null; then
    echo "ビルドに失敗したバリエーションがあります。build/log_*.txt を確認してください" >&2
    exit 1
fi

# 配布用に振り分ける
out="release_files/${FONT_NAME}_${VERSION}"
mkdir -p "$out" "${out/_${VERSION}/_HS_${VERSION}}" "${out/_${VERSION}/_NF_${VERSION}}"
mv build/"${FONT_NAME}"*HS*-*.ttf "${out/_${VERSION}/_HS_${VERSION}}/"
mv build/"${FONT_NAME}"*NF*-*.ttf "${out/_${VERSION}/_NF_${VERSION}}/"
mv build/"${FONT_NAME}"*-*.ttf "$out/"
for d in "$out" "${out/_${VERSION}/_HS_${VERSION}}" "${out/_${VERSION}/_NF_${VERSION}}"; do
    cp LICENSE "$d/"
done

echo "done: release_files/"
ls -R release_files
