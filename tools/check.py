"""ビルド済みフォントの簡易検証"""
import sys
from collections import Counter
from fontTools.ttLib import TTFont

for path in sys.argv[1:]:
    f = TTFont(path)
    cmap = f.getBestCmap()
    hmtx = f["hmtx"]
    widths = Counter(hmtx[g][0] for g in set(cmap.values()))
    n = f["name"]
    print(f"== {path}")
    print("  family:", n.getDebugName(1), "/", n.getDebugName(2), "| full:", n.getDebugName(4), "| ps:", n.getDebugName(6))
    print("  glyphs:", len(f.getGlyphOrder()), "cmap:", len(cmap), "widths:", dict(widths.most_common(5)))
    for ch in "0aAあ漢「（　":
        print(f"   {ch!r}: {hmtx[cmap[ord(ch)]][0]}", end="")
    print()
    cm14 = [t for t in f["cmap"].tables if t.format == 14]
    print("  cmap14 entries:", sum(len(v) for v in cm14[0].uvsDict.values()) if cm14 else 0)
    if "GSUB" in f:
        print("  GSUB features:", sorted({r.FeatureTag for r in f["GSUB"].table.FeatureList.FeatureRecord}))
    o = f["OS/2"]
    print("  OS/2 fsSel", bin(o.fsSelection), "weight", o.usWeightClass, "avg", o.xAvgCharWidth, "vendor", o.achVendID, "post fixed", f["post"].isFixedPitch, "italic", f["post"].italicAngle)
    assert "Intel" not in (n.getDebugName(1) or "") and "Intel" not in (n.getDebugName(4) or ""), "RFN violation"
