# -*- coding: utf-8 -*-
"""入門（levels/nyumon_v2.md）の状況図。席は日本語の呼び名で出す（jp=True）。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scenes import table, hu

PRE_BTN = "ボタン 2.2bb → SB フォールド → BB コール"


def jp(sc):
    sc["jp"] = True
    return sc


NSCENES = {
    "2-1": [jp({"seats": table(30, "UTG", {"UTG": "あなた", "SB": "0.5bb", "BB": "1bb"},
                              live=["UTG", "UTG+1", "MP", "LJ", "HJ", "CO", "BTN", "SB", "BB"]),
               "hero": ["Ks", "Td"], "board": [], "line": {"pre": "あなたが最初に動く（後ろに8人）"},
               "pot": {"pre": 2.5}, "start": "pre",
               "compare": {"title": "ポジションごとに比べる", "items": [
                   {"label": "一番前：降りる", "cards": ["Ks", "Td"]},
                   {"label": "ボタンの1つ前：レイズ", "cards": ["Ks", "Td"]},
                   {"label": "ボタン：レイズ", "cards": ["Qh", "5h"]}]}})],
    "2-2": [jp({"seats": table(30, "BB", {"BTN": "2.2bb", "BB": "あなた"}, live=["BTN", "BB"]),
               "hero": ["Jd", "5d"], "board": [], "line": {"pre": "ボタン 2.2bb → SB フォールド → あなたの番"},
               "pot": {"pre": 4.7}, "start": "pre"})],
    "3-1": [jp({"seats": table(10, "BTN", {"BTN": "あなた", "SB": "0.5bb", "BB": "1bb"}, live=["BTN", "SB", "BB"]),
               "hero": ["Kc", "9d"], "board": [], "line": {"pre": "前の6人は全員フォールド → あなたの番"},
               "pot": {"pre": 2.5}, "start": "pre"})],
    "1-1": [jp(hu(25, "BB", "BTN", ["Kc", "5c"], ["Kd", "7c", "2s", "3h", "9c"],
                  "ボタン 2.25bb → SB フォールド → BB コール",
                  "BB チェック → ボタン 2bb → BB コール",
                  "BB チェック → ボタン チェック",
                  "BB チェック → ボタン 5bb → あなたの番",
                  pots={"pre": 6, "flop": 6, "turn": 10, "river": 10}, post=20.75, start="river"))],
    "4-4": [jp(hu(30, "BTN", "BB", [], ["Kd", "7c", "2s"], PRE_BTN, "BB チェック → あなたの番",
                  post=27.8, start="flop",
                  compare={"title": "ハンドごとの役割", "items": [
                      {"label": "77：攻める", "cards": ["7s", "7h"]},
                      {"label": "AK：攻める", "cards": ["As", "Kc"]},
                      {"label": "A7：安く見る", "cards": ["As", "7s"]},
                      {"label": "65：降りる", "cards": ["6c", "5d"]}]}))],
    "5-1": [jp(hu(30, "BTN", "BB", [], ["Kd", "7c", "2s"], PRE_BTN, "BB チェック → あなたの番",
                  post=27.8, start="flop",
                  compare={"title": "比べる場", "items": [
                      {"label": "あなたの味方", "cards": ["Kd", "7c", "2s"]},
                      {"label": "相手の味方", "cards": ["9c", "8d", "7s"]}]}))],
    "8-1": [jp({"seats": table(25, "BB", {"BTN": "オールイン", "BB": "あなた"},
                              live=["BTN", "BB"], stacks={"BTN": 60, "UTG": 8, "HJ": 8}),
               "hero": ["As", "Jd"], "board": [], "line": {"pre": "あと1人飛べば全員入賞。ボタン（60bb）がオールイン → あなたの番"},
               "pot": {"pre": 62.5}, "start": "pre"})],
}
