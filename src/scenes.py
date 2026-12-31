# 状況図のデータ。ページIDごとに、本文に出てくる順で並べる。
# seats: 9人卓は UTG, UTG+1, MP, LJ, HJ, CO, BTN, SB, BB の順。
# cards: 'Kd' = K♦。s=♠ h=♥ d=♦ c=♣

NINE = ["UTG", "UTG+1", "MP", "LJ", "HJ", "CO", "BTN", "SB", "BB"]
SIX = ["UTG", "HJ", "CO", "BTN", "SB", "BB"]


def table(stack, hero, acts, live=None, stacks=None, order=NINE):
    """acts: {pos: 行動}。live に入っていないポジションはフォールド扱い。"""
    live = live or [p for p in acts]
    seats = []
    for p in order:
        seats.append({
            "pos": p,
            "stack": (stacks or {}).get(p, stack),
            "act": acts.get(p, "" if p in live else "フォールド"),
            "live": p in live,
            "hero": p == hero,
        })
    return seats


def hu(stack, hero_pos, opp_pos, hero, board, pre, flop=None, turn=None, river=None,
       pots=None, post=None, start=None, **extra):
    """ヘッズアップのシングルレイズドポット。"""
    import re
    m = re.search(r"(UTG\+1|UTG|MP|LJ|HJ|CO|BTN|SB) ([\d.]+bb)", pre)
    opener = m.group(1) if m else "BTN"
    caller = opp_pos if hero_pos == opener else hero_pos
    acts = {opener: m.group(2) if m else "", caller: "コール"}
    sc = {
        "seats": table(stack, hero_pos, acts, live=[hero_pos, opp_pos]),
        "hero": hero,
        "board": board,
        "line": {k: v for k, v in (("pre", pre), ("flop", flop), ("turn", turn), ("river", river)) if v},
        "pot": pots or {"pre": 5.9, "flop": 5.9},
        "post": post,
        "start": start,
    }
    sc.update(extra)
    # 各ストリート開始時の残りスタック（ヘッズアップ：増えたポットの半分ずつを払う）
    pot = sc["pot"]
    if post is not None and isinstance(pot.get("flop"), (int, float)):
        opened = float(m.group(2)[:-2]) if m else stack - post
        posts, cur, prev = {}, stack - opened, pot["flop"]
        for st in ("flop", "turn", "river"):
            if isinstance(pot.get(st), (int, float)):
                cur -= (pot[st] - prev) / 2
                prev = pot[st]
                posts[st] = round(cur, 2)
        sc["posts"] = posts
    return sc


STD_PRE = "BTN 2.2bb → SB フォールド → BB コール"
PRE2 = "BTN 2bb → SB フォールド → BB コール"
STD_FLOP = "BB チェック → あなたの番"


def board_page(hero, board):
    return hu(30, "BTN", "BB", hero, board, STD_PRE, STD_FLOP, post=27.8, start="flop")


def board2(hero, board):
    """データに合わせた前提（30bb、BTN 2bb、ポット5.5bb）。"""
    return hu(30, "BTN", "BB", hero, board, PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")


SCENES = {
    "1-1": [hu(25, "BB", "BTN", ["Kc", "5c"], ["Kd", "7c", "2s", "3h", "9c"],
               "BTN 2.25bb → SB フォールド → BB コール",
               "BB チェック → BTN 2bb → BB コール",
               "BB チェック → BTN チェック",
               "BB チェック → BTN 5bb → あなたの番",
               pots={"pre": 6, "flop": 6, "turn": 10, "river": 10}, post=20.75, start="river")],
    "1-2": [{"seats": table(25, "BB", {"BTN": "2.2bb", "BB": "あなた"}, live=["BTN", "BB"]),
             "hero": ["Kd", "2c"], "board": [], "line": {"pre": "BTN 2.2bb → SB フォールド → あなたの番"},
             "pot": {"pre": 4.7}, "start": "pre",
             "compare": {"title": "比べるハンド", "items": [
                 {"label": "K2o", "cards": ["Kd", "2c"]}, {"label": "65s", "cards": ["6h", "5h"]}]}}],
    "4-1": [hu(30, "BTN", "BB", [], ["Kd", "7c", "2s"], PRE2, "BB チェック", pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop",
               compare={"title": "比べるボード", "items": [
                   {"label": "K72r", "cards": ["Kd", "7c", "2s"]}, {"label": "654r", "cards": ["6c", "5d", "4h"]}]})],
    "2-3": [{"seats": table(30, "BTN", {"BTN": "あなた", "BB": "1bb"}, live=["BTN", "BB"]),
             "hero": ["Kc", "Tc"], "board": [], "line": {"pre": "UTG〜CO フォールド → あなた 2bb → SB フォールド → BB コール"},
             "pot": {"pre": 5.5}, "start": "pre"}],
    "4-7": [hu(30, "BTN", "BB", ["Ks", "Th"], ["Kd", "7c", "2s", "3h", "9c"], PRE2,
               "BB チェック → BTN 1.8bb（1/3ポット） → BB コール",
               "BB チェック → BTN 6.1bb（2/3ポット） → BB コール",
               "BB チェック → あなたの番",
               pots={"pre": 5.5, "flop": 5.5, "turn": 9.1, "river": 21.3}, post=28, start="river")],
    "4-2": [hu(30, "BB", "BTN", [], ["Qc", "8h", "4d", "2s", "6h"],
               "BTN 2bb → SB フォールド → BB コール",
               "BB チェック → BTN 2.75bb（1/2ポット） → BB コール",
               "BB チェック → BTN チェック",
               "BB チェック → BTN 8.25bb（3/4ポット） → あなたの番",
               pots={"pre": 5.5, "flop": 5.5, "turn": 11, "river": 11}, post=25.25, start="river")],
    "1-3": [hu(20, "BTN", "BB", ["Ks", "Th"], ["Kd", "7c", "2s"],
               "BTN 2.2bb → SB フォールド → BB コール", STD_FLOP,
               pots={"pre": 5.9, "flop": 5.9}, post=17.8, start="flop")],
    "4-3": [hu(30, "BTN", "BB", ["As", "Kh"], ["Kd", "7c", "2s"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop"),
           hu(30, "BTN", "BB", [], ["Kd", "7c", "2s", "3h"], PRE2,
               "BB チェック → BTN 1.8bb（1/3ポット） → BB コール", "BB チェック",
               pots={"pre": 5.5, "flop": 5.5, "turn": 9.1}, post=26.2, start="turn")],
    "2-4": [{"seats": table(30, "BTN", {"UTG": "2bb", "BTN": "あなた", "SB": "0.5bb", "BB": "1bb"}, live=["UTG", "BTN", "SB", "BB"]),
             "hero": ["Ah", "Td"], "board": [], "line": {"pre": "UTG 2bb → UTG+1〜CO フォールド → あなたの番"},
             "pot": {"pre": 4.5}, "start": "pre"}],
    "3-1": [{"seats": table(10, "BTN", {"BTN": "あなた", "SB": "0.5bb", "BB": "1bb"}, live=["BTN", "SB", "BB"]),
             "hero": ["Kc", "9d"], "board": [], "line": {"pre": "UTG〜CO フォールド → あなたの番"},
             "pot": {"pre": 2.5}, "start": "pre"}],
    "3-2": [{"seats": table(15, "BB", {"BTN": "2bb", "BB": "あなた"}, live=["BTN", "BB"]),
             "hero": ["Ad", "8c"], "board": [], "line": {"pre": "BTN 2bb → SB フォールド → あなたの番"},
             "pot": {"pre": 4.5}, "start": "pre"}],
    "3-3": [{"seats": table(25, "BTN", {"CO": "2bb", "BTN": "あなた", "SB": "0.5bb", "BB": "1bb"},
                            live=["CO", "BTN", "SB", "BB"]),
             "hero": ["As", "Jd"], "board": [], "line": {"pre": "CO 2bb → あなたの番"},
             "pot": {"pre": 4.5}, "start": "pre"}],
    "3-4": [{"seats": table(40, "BTN", {"HJ": "2.5bb", "BTN": "あなた", "SB": "0.5bb", "BB": "1bb"},
                            live=["HJ", "BTN", "SB", "BB"]),
             "hero": ["5s", "5h"], "board": [], "line": {"pre": "HJ 2.5bb → CO フォールド → あなたの番"},
             "pot": {"pre": 5.0}, "start": "pre"}],
    "3-5": [{"seats": table(30, "BB", {"BTN": "2bb", "BB": "あなた"}, live=["BTN", "BB"]),
             "hero": ["Jc", "5d"], "board": [], "line": {"pre": "BTN 2bb → SB フォールド → あなたの番"},
             "pot": {"pre": 4.5}, "start": "pre"}],
    "2-1": [{"seats": table(30, "CO", {"CO": "あなた", "SB": "0.5bb", "BB": "1bb"}, live=["CO", "BTN", "SB", "BB"]),
             "hero": ["Ks", "Td"], "board": [], "line": {"pre": "UTG〜HJ フォールド → あなたの番"},
             "pot": {"pre": 2.5}, "start": "pre",
             "note": "UTGで同じK♠T♦を持った場合と比べる"}],
    "2-2": [{"seats": table(30, "BB", {"BTN": "2bb", "BB": "あなた"}, live=["BTN", "BB"]),
             "hero": ["Jd", "7c"], "board": [], "line": {"pre": "BTN 2bb → SB フォールド → あなたの番"},
             "pot": {"pre": 4.5}, "start": "pre",
             "note": "UTGのオープンに、同じJ♦7♣で向き合う場合と比べる"}],
    "2-5": [{"seats": table(30, "BTN", {"CO": "2bb", "BTN": "あなた", "SB": "0.5bb", "BB": "1bb"}, live=["CO", "BTN", "SB", "BB"]),
             "hero": ["As", "Js"], "board": [], "line": {"pre": "UTG〜HJ フォールド → CO 2bb → あなたの番"},
             "pot": {"pre": 4.5}, "start": "pre", "note": "同じ場面でA♠8♦を持った場合と比べる"},
            {"seats": table(30, "CO", {"CO": "2bb", "BTN": "6bb（3ベット）"}, live=["CO", "BTN"]),
             "hero": ["Ac", "Qd"], "board": [], "line": {"pre": "CO 2bb → BTN 6bb → SB・BB フォールド → あなたの番"},
             "pot": {"pre": 10.5}, "start": "pre"}],
    "2-7": [{"seats": table(30, "SB", {"SB": "あなた", "BB": "1bb"}, live=["SB", "BB"]),
             "hero": ["Kh", "6c"], "board": [], "line": {"pre": "UTG〜BTN フォールド → あなたの番"},
             "pot": {"pre": 2.5}, "start": "pre"}],
    "2-6": [{"seats": table(30, "BB", {"CO": "2bb", "BTN": "2bb（コール）", "BB": "あなた"}, live=["CO", "BTN", "BB"]),
             "hero": ["Jh", "Th"], "board": [], "line": {"pre": "CO 2bb → BTN コール → SB フォールド → あなたの番"},
             "pot": {"pre": 6.5}, "start": "pre"}],
    "4-5": [hu(30, "BTN", "BB", [], ["Jh", "8h", "4c"], "BTN 2bb → SB フォールド → BB コール", "BB チェック",
               pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop",
               compare={"title": "BTNの5つのハンド", "items": [
                   {"label": "オーバーペア", "cards": ["As", "Ad"]},
                   {"label": "トップペア", "cards": ["Js", "Ts"]},
                   {"label": "アンダーペア", "cards": ["9c", "9d"]},
                   {"label": "ナッツFD", "cards": ["Ah", "5h"]},
                   {"label": "エア", "cards": ["Qs", "2s"]}]})],
    "5-5": [hu(30, "BTN", "BB", ["Kd", "Qc"], ["As", "7c", "2h"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-6": [dict(hu(30, "BTN", "BB", ["Ks", "Th"], ["Kd", "7c", "2s"], PRE2, STD_FLOP, "BB チェック → あなたの番",
                    pots={"pre": 5.5, "flop": 5.5, "turn": 9.1}, post=28, start="flop"),
                 done={"flop": "BB チェック → BTN 1.8bb（1/3ポット） → BB コール"},
                 turnOptions=[{"label": "ラグ", "card": "3h"}, {"label": "A", "card": "As"},
                              {"label": "ボードペア", "card": "7h"}])],
    "5-7": [hu(30, "BTN", "BB", ["Qh", "Jh"], ["Kh", "8h", "5c"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-8": [hu(30, "BTN", "BB", ["As", "Ad"], ["9c", "8d", "7s"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-9": [hu(30, "BTN", "BB", ["Kc", "Ks"], ["6c", "5d", "4h"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-10": [hu(30, "BTN", "BB", ["Ad", "Th"], ["Kh", "Qd", "Jc"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-11": [hu(30, "BTN", "BB", ["Qc", "Jc"], ["Ks", "Kd", "5c"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-12": [hu(30, "BTN", "BB", ["9c", "9d"], ["7s", "7d", "3c"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-13": [hu(30, "BTN", "BB", ["Qs", "Qh"], ["Jc", "7d", "2h"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-14": [hu(30, "BTN", "BB", ["Ah", "Kh"], ["Jh", "Th", "8c"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-15": [hu(30, "BTN", "BB", ["Qh", "Th"], ["Js", "9d", "7c"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-16": [hu(30, "BTN", "BB", ["As", "Qd"], ["Ks", "7s", "3s"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-17": [hu(30, "BTN", "BB", ["Ac", "Kd"], ["7s", "7d", "7c"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-18": [hu(30, "BB", "BTN", [], ["Qc", "8h", "4d", "2s"],
                "BTN 2bb → SB フォールド → BB コール", "BB チェック → BTN チェック", "あなたの番",
                pots={"pre": 5.5, "flop": 5.5, "turn": 5.5}, post=28, start="turn")],
    "5-19": [{"seats": table(30, "BTN", {"CO": "2bb → コール", "BTN": "6bb（3ベット）"}, live=["CO", "BTN"]),
              "hero": ["Ad", "Kc"], "board": ["Ks", "8d", "3c"],
              "line": {"pre": "CO 2bb → BTN 6bb → SB・BB フォールド → CO コール", "flop": "CO チェック → あなたの番"},
              "pot": {"pre": 14.5, "flop": 14.5}, "post": 24, "start": "flop"}],
    "5-21": [{"seats": table(30, "BTN", {"BTN": "2bb", "SB": "コール", "BB": "コール"}, live=["BTN", "SB", "BB"]),
              "hero": ["Ac", "Jc"], "board": ["Kh", "9d", "4s"],
              "line": {"pre": "BTN 2bb → SB コール → BB コール", "flop": "SB チェック → BB チェック → あなたの番"},
              "pot": {"pre": 7, "flop": 7}, "post": 28, "start": "flop"}],
    "6-1": [hu(30, "BTN", "BB", [], ["Kd", "7c", "2s", "7h"], PRE2,
               "BB チェック → BTN 1.8bb（1/3ポット） → BB コール", "BB チェック → あなたの番",
               pots={"pre": 5.5, "flop": 5.5, "turn": 9.1}, post=26.2, start="turn")],
    "6-2": [hu(30, "BTN", "BB", ["Ah", "5h"], ["Kd", "7c", "2h", "9h"], PRE2,
               "BB チェック → BTN 1.8bb（1/3ポット） → BB コール", "BB チェック → あなたの番",
               pots={"pre": 5.5, "flop": 5.5, "turn": 9.1}, post=26.2, start="turn")],
    "6-4": [hu(30, "BTN", "BB", ["Ks", "Th"], ["Kd", "7c", "2s", "3h", "9c"], PRE2,
               "BB チェック → BTN 1.8bb（1/3ポット） → BB コール",
               "BB チェック → BTN 6.1bb（2/3ポット） → BB コール",
               "BB チェック → あなたの番",
               pots={"pre": 5.5, "flop": 5.5, "turn": 9.1, "river": 21.3}, post=20.1, start="river")],
    "6-5": [hu(30, "BB", "BTN", ["Kc", "9c"], ["Kd", "7c", "2s", "3h", "Js"],
               "BTN 2bb → SB フォールド → BB コール",
               "BB チェック → BTN 1.8bb → BB コール",
               "BB チェック → BTN 6.1bb → BB コール",
               "BB チェック → BTN オールイン（20.1bb） → あなたの番",
               pots={"pre": 5.5, "flop": 5.5, "turn": 9.1, "river": 21.3}, post=20.1, start="river"),
           hu(30, "BTN", "BB", ["Ah", "Qc"], ["Kh", "9h", "4c", "7d", "2h"], STD_PRE,
               "BB チェック → BTN 2bb → BB コール", "BB チェック → BTN チェック", "BB チェック → あなたの番",
               pots={"pre": 5.9, "flop": 5.9, "turn": 9.9, "river": 9.9}, post=25.8, start="river",
               compare={"title": "比べるハンド", "items": [
                   {"label": "A♥Q♣", "cards": ["Ah", "Qc"]}, {"label": "A♠Q♣", "cards": ["As", "Qc"]}]})],
    "6-6": [hu(30, "BB", "BTN", ["8s", "8d"], ["Tc", "6h", "2d", "4s", "5c"],
               "BTN 2bb → SB フォールド → BB コール",
               "BB チェック → BTN 1.8bb → BB コール",
               "BB チェック → BTN チェック",
               "あなたの番",
               pots={"pre": 5.5, "flop": 5.5, "turn": 9.1, "river": 9.1}, post=26.2, start="river")],
    "6-7": [hu(100, "BTN", "BB", ["Kh", "Kc"], ["Kd", "7c", "2s", "5h"], "BTN 3bb → SB フォールド → BB コール",
               "BB チェック → BTN 2.5bb（1/3ポット） → BB コール",
               "BB チェック → BTN 8.3bb（2/3ポット） → BB コール",
               pots={"pre": 7.5, "flop": 7.5, "turn": 12.5}, post=86.2, start="turn",
               note="次のリバーで、BTNはオーバーベットの候補になる")],
    "8-3": [{"seats": table(15, "CO", {"CO": "あなた", "SB": "0.5bb", "BB": "1bb"}, live=["CO", "BTN", "SB", "BB"],
                            stacks={"UTG": 22, "UTG+1": 30, "MP": 18, "LJ": 25, "HJ": 20, "CO": 15, "BTN": 50, "SB": 12, "BB": 10}),
             "hero": [], "board": [], "line": {"pre": "UTG〜HJ フォールド → あなたの番"},
             "pot": {"pre": 2.5}, "start": "pre", "note": "バブル前。後ろのBTNに自分はカバーされている"},
            {"seats": table(25, "BB", {"BTN": "オールイン", "BB": "あなた"}, live=["BTN", "BB"],
                            stacks={"UTG": 8, "UTG+1": 22, "MP": 30, "LJ": 18, "HJ": 8, "CO": 27, "BTN": 60, "SB": 20, "BB": 25}),
             "hero": ["As", "Jd"], "board": [], "line": {"pre": "UTG〜CO フォールド → BTN オールイン（60bb） → SB フォールド → あなたの番"},
             "pot": {"pre": 62.5}, "start": "pre", "note": "バブル。8bbのショートが2人いる"}],
    "8-5": [{"seats": table(30, "BTN", {"CO": "オールイン", "BTN": "あなた"}, live=["CO", "BTN", "SB", "BB"],
                            stacks={"UTG": 18, "HJ": 5, "CO": 45, "BTN": 32, "SB": 15, "BB": 12}, order=SIX),
             "hero": ["Ad", "Qc"], "board": [], "line": {"pre": "UTG・HJ フォールド → CO（チップリーダー）オールイン → あなたの番"},
             "pot": {"pre": 47.5}, "start": "pre", "note": "残り6人。自分は2番目のスタックで、5bbのショートが1人いる"}],
    "10-1": [{"seats": table(40, "BB", {"BTN": "オールイン", "BB": "あなた"}, live=["BTN", "BB"],
                            stacks={"BTN": 15}),
             "hero": [], "board": [], "line": {"pre": "UTG〜CO フォールド → BTN オールイン（15bb） → SB フォールド → あなたの番"},
             "pot": {"pre": 17.5}, "start": "pre", "note": "PKO。BTNのバウンティは、チップに直すと約10bb"}],
}

SCENES.update({
    "5-3": [hu(30, "UTG", "BTN", ["Ad", "Qs"], ["Qh", "7s", "3d"], "UTG 2bb → BTN コール → SB・BB フォールド",
                "あなたの番", pots={"pre": 6.5, "flop": 6.5}, post=28, start="flop")],
    "5-4": [hu(30, "BTN", "CO", ["Jh", "Th"], ["Qc", "9d", "4s"], "CO 2bb → BTN コール → SB・BB フォールド",
                "CO 2.2bb（1/3ポット） → あなたの番", pots={"pre": 6.5, "flop": 6.5}, post=28, start="flop")],
    "5-20": [{"seats": table(30, "BTN", {"CO": "2bb → コール", "BTN": "6bb（3ベット）"}, live=["CO", "BTN"]),
              "hero": ["As", "Ad"], "board": ["7h", "6h", "5s"],
              "line": {"pre": "CO 2bb → BTN 6bb → SB・BB フォールド → CO コール", "flop": "CO チェック → あなたの番"},
              "pot": {"pre": 14.5, "flop": 14.5}, "post": 24, "start": "flop"}],
    "6-3": [hu(30, "BB", "BTN", ["Kc", "5c"], ["Kd", "7c", "2s", "3h"], PRE2,
               "BB チェック → BTN 1.8bb（1/3ポット） → BB コール", "BB チェック → BTN 6.1bb（2/3ポット） → あなたの番",
               pots={"pre": 5.5, "flop": 5.5, "turn": 9.1}, post=26.2, start="turn")],
    "6-9": [hu(30, "BTN", "BB", ["Ks", "Th"], ["Kd", "7c", "2s", "3h", "9c"], PRE2,
               "BB チェック → BTN 1.8bb（1/3ポット） → BB コール",
               "BB チェック → BTN 6.1bb（2/3ポット） → BB コール",
               "BB チェック → BTN 7.1bb（1/3ポット） → BB オールイン（20.1bb） → あなたの番",
               pots={"pre": 5.5, "flop": 5.5, "turn": 9.1, "river": 21.3}, post=20.1, start="river")],
    "6-8": [hu(100, "BB", "BTN", ["Kh", "Qc"], ["Kd", "7c", "2s", "5h", "Js"], "BTN 3bb → SB フォールド → BB コール",
               "BB チェック → BTN 2.5bb（1/3ポット） → BB コール",
               "BB チェック → BTN 8.3bb（2/3ポット） → BB コール",
               "BB チェック → BTN 44bb（ポットの1.5倍） → あなたの番",
               pots={"pre": 7.5, "flop": 7.5, "turn": 12.5, "river": 29.1}, post=86.2, start="river")],
})

SCENES.update({
    "実例1": [board2(["Ks", "Th"], ["Kd", "7c", "2s"])],
    "実例2": [hu(30, "BB", "BTN", ["Kc", "9c"], ["Kd", "7c", "2s"], PRE2,
               "BB チェック → BTN 1.8bb（1/3ポット） → あなたの番", pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "実例3": [board2(["Kd", "Qc"], ["As", "7c", "2h"])],
    "実例4": [board2(["As", "Ad"], ["9c", "8d", "7s"])],
    "実例5": [dict(SCENES["5-19"][0])],
    "実例6": [dict(SCENES["5-3"][0])],
    "実例7": [dict(SCENES["5-4"][0])],
    "実例8": [hu(20, "BTN", "BB", ["Ac", "Jd"], ["As", "7c", "2h"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=18, start="flop")],
    "実例9": [board2(["Ah", "Kc"], ["Ks", "Kd", "5c"])],
    "4-0": [hu(30, "BTN", "BB", ["Ks", "Th"], ["Kd", "7c", "2s"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "4-4": [hu(30, "BTN", "BB", [], ["Kd", "7c", "2s"], PRE2, "BB チェック", pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "4-6": [hu(30, "BB", "BTN", ["Ks", "Th"], ["Kd", "7c", "2s"], PRE2, "BB チェック → BTN 1.8bb（1/3ポット） → あなたの番", pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-1": [hu(30, "BTN", "BB", ["Qs", "Qd"], ["6h", "3d", "2c"], PRE2, STD_FLOP, pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "5-2": [hu(30, "BB", "BTN", ["7h", "6h"], ["Kd", "7c", "2s"], PRE2, "BB チェック → BTN 1.8bb（1/3ポット） → あなたの番", pots={"pre": 5.5, "flop": 5.5}, post=28, start="flop")],
    "実例11": [{"seats": table(30, "BTN", {"BTN": "2bb", "BB": "コール"}, live=["BTN", "BB"], stacks={"CO": 8, "BTN": 30, "SB": 20, "BB": 50}, order=["CO", "BTN", "SB", "BB"]),
               "hero": ["Ks", "Th"], "board": ["Kd", "7c", "2s", "3h", "9c"],
               "line": {"pre": "CO フォールド → あなた 2bb → SB フォールド → BB コール", "flop": "BB チェック → あなた 1.8bb（1/3ポット） → BB コール",
                        "turn": "BB チェック → あなた 6.1bb（2/3ポット） → BB コール", "river": "BB チェック → あなた 7.1bb（1/3ポット） → BB オールイン（20.1bb） → あなたの番"},
               "pot": {"pre": 5.5, "flop": 5.5, "turn": 9.1, "river": 21.3}, "start": "river",
               "note": "残り4人・3人入賞のバブル。賞金は1位50%、2位30%、3位20%"}],
    "実例10": [board2(["Kc", "Qd"], ["Ks", "7s", "3s"])],
})

# 第11部 実戦の思考
_K72 = ["Kd", "7c", "2s"]
SCENES.update({
    "11-1": [{"seats": table(30, "BB", {"BTN": "2.2bb"}, live=["BTN", "BB"]),
              "hero": ["5s", "5d"], "board": [], "line": {"pre": "UTG〜CO フォールド → BTN 2.2bb → SB フォールド → あなたの番"},
              "pot": {"pre": 4.7}, "start": "pre"}],
    "11-2": [{"seats": table(30, "HJ", {"HJ": "2.2bb", "BTN": "6bb（3ベット）"}, live=["HJ", "BTN"]),
              "hero": ["9h", "9c"], "board": [], "line": {"pre": "HJ 2.2bb → BTN 6bb → SB・BB フォールド → あなたの番"},
              "pot": {"pre": 10.7}, "start": "pre"}],
    "11-3": [hu(30, "BTN", "BB", ["Ks", "Th"], _K72, STD_PRE,
                "BB チェック → BTN 2bb → BB 6.5bb（チェックレイズ） → あなたの番",
                pots={"pre": 5.9, "flop": 5.9}, post=27.8, start="flop")],
    "11-4": [hu(30, "BTN", "BB", ["Ks", "Th"], _K72 + ["3h", "8d"], STD_PRE,
                "BB チェック → BTN 2bb → BB コール",
                "BB チェック → BTN 6.5bb → BB コール",
                "BB チェック → あなたの番",
                pots={"pre": 5.9, "flop": 5.9, "turn": 9.9, "river": 22.9}, post=19.3, start="river")],
    "11-5": [hu(30, "BB", "BTN", ["Kc", "9c"], _K72 + ["3h", "Js"],
                "BTN 2.2bb → SB フォールド → BB コール",
                "BB チェック → BTN 2bb → BB コール",
                "BB チェック → BTN 6.5bb → BB コール",
                "BB チェック → BTN オールイン（19.3bb） → あなたの番",
                pots={"pre": 5.9, "flop": 5.9, "turn": 9.9, "river": 22.9}, post=19.3, start="river")],
})
