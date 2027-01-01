# いろはポーカー（MTT編）

トーナメント（MTT）のポーカーを、基礎から実戦の考え方まで学べる教科書アプリです。

- 公開ページ：GitHub Pages（このリポジトリの `index.html`）
- 本文・問題・状況図などの元データ：`src/`

## 作り直し方

```bash
cd src
python3 levels/ranges_build.py   # レンジ表のデータ（dist/ranges.json）
python3 levels/make.py           # 段階（入門〜熟練）の振り分けと問題の段階
python3 build.py                 # dist/index.html を作る
cp dist/index.html dist/ranges.json ..
```

## 中身

| 場所 | 内容 |
| --- | --- |
| `src/book.md` | 本文（第0部〜第11部・付録） |
| `src/template.html` | 画面のつくり |
| `src/build.py` | 本文と問題・状況図をまとめて1つのページにする |
| `src/quiz*.py` | 4択の問題 |
| `src/scenes.py` | 状況図 |
| `src/levels/` | 段階、入門編、用語、格言 |
| `src/ranges_src/`, `ranges.json` | レンジ表のデータ（GTO Wizard の解を元にしたもの） |
| `src/research/` | 調べた記事と作業の記録 |
| `src/tools/` | 勝率・レンジの計算と、飛び先・表示の確認（`src/tools/README.md`） |
| `.claude/` | Claude Codeで書くときのスキル（本の決まりと手順）と、読者役・照合役 |

作者：いぶ
