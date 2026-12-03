# 日本語プログラミングフォント (BIZ UDゴシック 合成)

欧文のプログラミングフォントと
[BIZ UDゴシック](https://github.com/googlefonts/morisawa-biz-ud-gothic) を合成した、
日本語の等幅フォントを作るリポジトリです。

ビルドの仕組みは [UDEV Gothic](https://github.com/yuru7/udev-gothic) を参考にしています。

| フォント | 欧文 | 和文 |
| --- | --- | --- |
| **OneUD Gothic** | [Intel One Mono](https://github.com/intel/intel-one-mono) | BIZ UDゴシック |
| **CharonUD Gothic** | [Iosevka Charon Mono](https://github.com/jul-sh/iosevka-charon) | BIZ UDゴシック |

![OneUD Gothic のサンプル](doc/sample.png)

![CharonUD Gothic のサンプル (Regular / Italic / 35)](doc/sample_charonud.png)

## 共通の特徴

- 和文は BIZ UDゴシック です。モリサワのユニバーサルデザイン書体です。
- 半角:全角 = 1:2 の等幅です。3:5 幅のバリエーションもあります。
- 全角スペースは見える形にしてあります (HS 版では見えません)。
- 斜体にも対応しています。和文は機械的に 12° 傾けています。

### OneUD Gothic

- 欧文は Intel One Mono です。ロービジョンの開発者の意見を取り入れて設計されていて、`0O` `1lI` などが区別しやすくなっています。
- Intel One Mono のプログラミングリガチャを使えます。標準ではオフで、`ss01` で有効になります。

> [!NOTE]
> Intel One Mono のライセンスには Reserved Font Name **'Intel'** が付いています。
> そのため、このフォントやその派生物の名前に "Intel" を含めることはできません (SIL OFL 1.1)。

### CharonUD Gothic

- 欧文は Iosevka Charon Mono です。[Iosevka](https://github.com/be5invis/Iosevka) をもとにした、字幅の狭い等幅フォントです。
- 半角幅が元から 0.5em なので、1:2 幅では欧文を拡大・縮小していません。
- 矢印 `←→`、`※`、丸数字 `①`、図形 `■○★` などは、元のフォントの設計どおり全角幅です。
- リガチャはありません (元のフォントに無いため)。
- 上下に付く括弧類の結合記号 (U+1ABB〜1ABD, U+1AC5) は収録していません。
  これらの位置調整のデータが大きすぎて、合成するとフォントが壊れるためです。

## バリエーション

各フォントに次のバリエーションがあります (例は OneUD Gothic)。

| 名前 | 内容 |
| --- | --- |
| `OneUD Gothic` | 1:2 幅 (標準) |
| `OneUD Gothic 35` | 半角 3:全角 5 幅 |
| `OneUD Gothic JPDOC` | `※ × ÷ → …` や罫線など、日本語文書で多い記号を全角 (BIZ UDゴシック側) で表示 |
| `OneUD Gothic HS` | 全角スペースを見えなくした版 |
| `OneUD Gothic NF` | [Nerd Fonts](https://www.nerdfonts.com/) のアイコンを追加した版 |

これらは `35HS`、`35JPDOC` のように組み合わせた名前でも用意しています。
スタイルは Regular / Bold / Italic / Bold Italic の 4 つです。

## リガチャを有効にする (VS Code, OneUD Gothic)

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
./make.sh                         # 全フォントの全バリエーションを release_files/ に出力
./make.sh charonud-gothic         # 指定したフォントだけ (fonts/ 以下のディレクトリ名、複数可)
./make.sh --debug oneud-gothic    # Regular のみ build/oneud-gothic/ に出力 (確認用)
```

確認用のツールも入っています。

```sh
uv run tools/check.py release_files/*/*.ttf          # 字幅・名前テーブル等の検証
uv run tools/render.py sample.png path/to/font.ttf   # サンプル画像の出力
```

`v*` タグを push すると、GitHub Actions が全フォントをビルドしてリリースを作ります。

## ディレクトリ構成

```
build.ini                 全フォント共通の設定 (和文フォント、EM、行の高さなど)
source/                   共通の素材 (BIZ UDゴシック、Nerd Fonts、全角スペース)
fonts/<family>/font.ini   フォント毎の設定 (名前、欧文フォント、倍率、斜体の角度など)
fonts/<family>/source/    フォント毎の欧文フォントとそのライセンス
fonts/<family>/LICENSE    配布物に同梱するライセンス
```

`font.ini` の値は `build.ini` の値を上書きします。主な項目:

| 項目 | 内容 |
| --- | --- |
| `FONT_NAME` / `VENDER_NAME` | フォント名 / OS/2 のベンダー ID |
| `ENG_FONT` | 欧文フォントのファイル名 (`{style}` がスタイル名に置き換わる) |
| `ENG_COPYRIGHT` | 欧文フォントの著作権表記 |
| `ENG_X_SCALE_12` / `ENG_Y_SCALE` | 1:2 幅のときの欧文の倍率 |
| `ENG_X_SCALE_35` | 3:5 幅のときの欧文の横倍率。空なら半角幅に合わせて自動計算 |
| `ITALIC_ANGLE` | 欧文斜体の傾き (メタデータ用) |
| `UNDERLINE_POSITION` / `UNDERLINE_THICKNESS` | 下線の位置と太さ (UPM 2048) |
| `ENG_SUBSET` | `yes` なら、合成の前に欧文フォントから使われないグリフを削る (`tools/prepare_eng.py`) |
| `ENG_SUBSET_EXCLUDE` | `ENG_SUBSET` のとき、合わせて取り除く文字 (例: `U+1ABB-1ABD U+1AC5`) |

### 新しいフォントを追加する

1. `fonts/<family>/source/` に欧文フォント (Regular / Bold / Italic / BoldItalic の ttf) とライセンスを置く
2. `fonts/oneud-gothic/font.ini` を参考に `fonts/<family>/font.ini` を書く
3. `fonts/<family>/LICENSE` を用意する
4. `.github/workflows/build.yml` の `matrix.family` に追加する

欧文フォントのライセンスに Reserved Font Name がある場合は、その名前をフォント名に使えません。

グリフ数の多いフォント (Iosevka 系など) は、fontforge で書き出すと GSUB / GPOS が
16bit の上限を超えて壊れることがあります。`make.sh` はこれを検出するとそのバリエーションを
失敗扱いにします。そのときは `ENG_SUBSET` / `ENG_SUBSET_EXCLUDE` を試してください。

## 合成の方針

| 項目 | 内容 |
| --- | --- |
| EM | 2048 (BIZ UDゴシックに合わせる) |
| 欧文 (OneUD) | Intel One Mono (UPM 1000, 字幅 0.614em) を 2048 に拡大し、横 0.90 / 縦 1.06 倍して半角 1024 の中央に置く |
| 欧文 (CharonUD) | Iosevka Charon Mono (UPM 1000, 字幅 0.5em) を 2048 に拡大するだけ。3:5 幅では横 1.1 倍にして残りは余白にする |
| 重複する文字 | 欧文を優先。全角括弧 `｛｝` などは和文を優先 |
| 行の高さ | ascent 1962 / descent 540 (g, j, y の下が欠けない値) |
| ヒンティング | 欧文は ttfautohint で付け直す。和文は元のまま |

## ライセンス

SIL Open Font License, Version 1.1. 詳しくは [LICENSE](LICENSE) と各フォントの `fonts/<family>/LICENSE` を参照してください。
