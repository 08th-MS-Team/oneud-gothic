"""サンプル画像を出力する: uv run tools/render.py out.png font1.ttf [font2.ttf ...]"""
import sys
from PIL import Image, ImageDraw, ImageFont

LINES = [
    "0O8B1lI| rf {}[]() <= != -> ===",
    "def hello(name: str) -> None:  # 挨拶する",
    "    print(f\"こんにちは、{name}さん！\")",
    "|1234567890|一二三四五|",
    "|abcdefghij|あいうえお|",
    "「全角括弧」（テスト）　←全角スペース",
    "ABCDEFGHIJ 漢字かなカナ ｱｲｳｴｵ",
]
out, *fonts = sys.argv[1:]
size = 32
lh = int(size * 1.4)
img = Image.new("RGB", (900, (len(LINES) * lh + 40) * len(fonts)), "white")
d = ImageDraw.Draw(img)
y = 10
for path in fonts:
    f = ImageFont.truetype(path, size)
    d.text((10, y), path.split("/")[-1], font=ImageFont.truetype(path, 16), fill="gray")
    y += 24
    for line in LINES:
        d.text((10, y), line, font=f, fill="black")
        y += lh
    y += 16
img.save(out)
