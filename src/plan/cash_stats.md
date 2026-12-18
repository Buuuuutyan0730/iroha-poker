# キャッシュ編用：スタッツの目安と出典（2026-12-18に調べた記録）

**使う前に**：キャッシュ編を作るときは、対象にする人数（6人卓／フルリング）・スタックの深さ・レーキの条件を先に決め、最新のソルバー解や実測データと照らし合わせて確かめ直すこと。下の値は2026年12月時点でネットに出ていたもので、要再確認。

## MTT編では使わない理由（作者とGeminiで決定）
MTTはスタックの深さ・ICM・アンティ・人数で正しい参加率が動き、1つの目標値に合わせる意味が薄い。MTTの解説やフォーラムでも、HUDはVPIP・PFR・3ベット程度で十分、自分の振り返りは深さ別のEV bb/100のほうが役立つ、という声が多い。MTT編では付録2に数行だけ触れる。

## 集めた目安
| 数値 | 目安 | 前提・出典 |
|---|---|---|
| VPIP | 6人卓キャッシュ22〜28／フルリング15〜20／6人卓MTT 20〜30（深さで変わる） | PokerCoaching（Jonathan Little）「poker stats」 https://pokercoaching.com/blog/poker-stats/ |
| PFR | 6人卓でVPIP 25に約18、攻撃的な常連17〜22／フルリング約10〜15。VPIPとの差が10ポイント超で受け身、3未満でかなり攻撃的 | 同上 |
| ATS（スチール率） | フルリング約30／6人卓約35 | 同上 |
| スチールへのフォールド | 約60（35は守りすぎ、80は降りすぎ） | 同上。BBアンティのあるMTTでは降りすぎになりやすい |
| 3ベット率 | 5〜10%（15%はやりすぎ） | 同上 |
| 4ベット率 | 2〜4（6超はブラフ4ベットが多い、1未満は強い手だけ） | 同上 |
| 3ベットへのフォールド | 約50% | 同上 |
| WTSD | 約30 | 同上 |
| フロップのCベット | 約70（80以上は打ちすぎ） | 同上 |
| Cベットへのフォールド | 約60 | 同上 |
| AF | 約3 | 同上 |
| MTTのよく言われる一覧 | VPIP約25、3ベット5〜10、3ベットへのフォールド約50、ATS 30、スチールへのフォールド約60、AF 3、WTSD 30、Cベット70、Cベットへのフォールド50〜60 | 2+2フォーラム「MTT HUD stats」 https://forumserver.twoplustwo.com/23/no-limit-tournaments/mtt-hud-stats-1860156/ （「ネットで見つけた目安」のまとめ） |
| 6人卓キャッシュの帯 | VPIP 20〜28、PFR 15〜24、VPIP−PFRの差2〜8、3ベット5〜10、フロップCベット50〜75、WTSD 22〜30、W$SD 48〜56 | pokerpro.tools https://pokerpro.tools/articles/poker-stats-explained |
| 3ベット・WTSD・WWSF | 3ベット6〜10、WTSD 27〜32、WWSF 45〜53（平均約48） | GrindLab https://www.grindlab.gg/en/blog/poker-stats-grindlab |
| 6人卓の基準 | VPIP 22〜26、PFR 18〜22、3ベット7〜10、Cベット55〜70、Cベットへのフォールド40〜50、WTSD 25〜30 | pokerjudge.com https://pokerjudge.com/blog/stats-guide/ |
| フルリングのキャッシュ | VPIP 14〜20、PFR 10〜16、3ベット3〜6、WTSD 26〜32 | vibromedia https://vibromedia.com/poker-stats/ |
| マイクロのキャッシュ | 6人卓 VPIP 20・PFR 17・3ベット7・3ベットへのフォールド65・AF 3・4ベット比2.5／フルリング VPIP 15・PFR 12・3ベット6・3ベットへのフォールド70・AF 3・4ベット比2 | BlackRain79 https://www.blackrain79.com/2017/10/what-are-the-best-poker-hud-stats.html |
| 実例（勝っているレギュラーの自己申告） | VPIP 27.7、PFR 19.6、3ベット10.6、3ベットへのフォールド43、AF 1.55、Cベット57.5、Cベットへのフォールド54、W$WSF 43.6、WTSD 33.3、W$SD 53.3 | Run It Once フォーラム https://www.runitonce.com/nlhe/what-are-considered-good-reg-stats/ （1人の数字。目安ではない） |
| ハンド数（±5%に収まるまで） | PFR 227、VPIP 273、3ベット333、WTSD 1,010、Cベット1,393、Cベットへのフォールド1,918 | toolsgambling.com https://toolsgambling.com/poker/hud-stats |

## 使うときの注意（Geminiの指摘）
- PokerCoachingと2+2の値はほぼ同じだが、同じ定番の一覧を写し合っている可能性が高い。2つの独立した裏付けとは書かない。
- BlackRain79の値は、キャッシュの相手がバリューに偏る前提でのずらし方を含む。理論上の基準ではない。
- W$SD・WWSF・WTSDはサイトで幅が割れている。1つの値に決めず幅で書く。
- ±5%のハンド数の表は、そのまま載せない。元の値が小さい数値では役に立たない（3ベット率7%の±5%は2〜12%）。3ベット率を±2%に収めるには3ベットの機会が約625回（約2,100〜2,500ハンド）要る。実用の目安：VPIP・PFRは1,000〜数千、3ベット関係は数千〜1万、4ベット・スクイーズは1万以上。
- AFはフォールドを計算に含まないので、目標値にしにくい。ATSは、ツールによって含む席の定義がぶれる。
- 数値は近づける目標ではなく、ずれた所を見つけて、その場面の判断を見直す道具。必ず組で見る（VPIPとPFR、3ベット率と3ベットへのフォールド、WTSD・W$SD・WWSF）。
