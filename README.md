# OneUD Gothic

[Intel One Mono](https://github.com/intel/intel-one-mono) と
[BIZ UDゴシック](https://github.com/googlefonts/morisawa-biz-ud-gothic) を合成した、
プログラミング向けの日本語等幅フォントです。

ビルドの仕組みは [UDEV Gothic](https://github.com/yuru7/udev-gothic) を参考にしています。

![sample](doc/sample.png)

> [!NOTE]
> Intel One Mono のライセンスには Reserved Font Name **'Intel'** が付いています。
> そのため、このフォントやその派生物の名前に "Intel" を含めることはできません (SIL OFL 1.1)。

## 特徴

- 欧文は Intel One Mono です。ロービジョンの開発者の意見を取り入れて設計されていて、`0O` `1lI` などが区別しやすくなっています。
- 和文は BIZ UDゴシック です。モリサワのユニバーサルデザイン書体です。
- 半角:全角 = 1:2 の等幅です。3:5 幅のバリエーションもあります。
- 全角スペースは見える形にしてあります (HS 版では見えません)。
- 斜体にも対応しています。和文は機械的に 12° 傾けています。
- Intel One Mono のプログラミングリガチャを使えます。標準ではオフで、`ss01` で有効になります。

## バリエーション

| 名前 | 内容 |
| --- | --- |
| `OneUD Gothic` | 1:2 幅 (標準) |
| `OneUD Gothic 35` | 半角 3:全角 5 幅 |
| `OneUD Gothic JPDOC` | `※ × ÷ → …` や罫線など、日本語文書で多い記号を全角 (BIZ UDゴシック側) で表示 |
| `OneUD Gothic HS` | 全角スペースを見えなくした版 |
| `OneUD Gothic NF` | [Nerd Fonts](https://www.nerdfonts.com/) のアイコンを追加した版 |

これらは `35HS`、`35JPDOC` のように組み合わせた名前でも用意しています。
スタイルは Regular / Bold / Italic / Bold Italic の 4 つです。

## リガチャを有効にする (VS Code)

```json
{
  "editor.fontFamily": "'OneUD Gothic'",
  "editor.fontLigatures": "'ss01', 'ss02'"
}
```

`ss02` を有効にすると、`<=` と `>=` の矢印形が置き換わります。

## ビルド

必要なもの:

- [fontforge](https://fontforge.org/) (Python 拡張付き)
  - Ubuntu / Debian: `sudo apt install fontforge python3-fontforge`
  - macOS: `brew install fontforge`
- [uv](https://docs.astral.sh/uv/)

```sh
./make.sh          # 全バリエーションを release_files/ に出力
./make.sh --debug  # Regular のみ build/ に出力 (確認用)
```

`build.ini` で、フォント名、欧文の縮小率 (`ENG_X_SCALE_12` / `ENG_Y_SCALE`)、行の高さ (`OS2_ASCENT` / `OS2_DESCENT`) などを変えられます。

確認用のツールも入っています。

```sh
uv run tools/check.py release_files/*/*.ttf          # 字幅・名前テーブル等の検証
uv run tools/render.py sample.png path/to/font.ttf   # サンプル画像の出力
```

`v*` タグを push すると、GitHub Actions がビルドしてリリースの下書きを作ります。

## 合成の方針

| 項目 | 内容 |
| --- | --- |
| EM | 2048 (BIZ UDゴシックに合わせる) |
| 欧文 | Intel One Mono (UPM 1000, 字幅 0.614em) を 2048 に拡大し、横 0.90 / 縦 1.06 倍して半角 1024 の中央に置く |
| 重複する文字 | 欧文 (Intel One Mono) を優先。全角括弧 `｛｝` などは和文を優先 |
| 行の高さ | ascent 1962 / descent 540 (g, j, y の下が欠けない値) |
| ヒンティング | 欧文は ttfautohint で付け直す。和文は元のまま |

## ライセンス

SIL Open Font License, Version 1.1. 詳しくは [LICENSE](LICENSE) を参照してください。
