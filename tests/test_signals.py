"""Pure checks: no credentials or live API required."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from accounting import cost_report
from orca_native import Blocked
from routing import plan


class Signals(unittest.TestCase):
    def test_twenty_decisions(self):
        choices = [
            "帮我看看这几个选题哪个最值得拍", "帮我从这几个选题里挑哪一个更好",
            "三个方案只能选一个", "这些创意哪个更符合目标", "几个候选方向里推荐一个",
        ]
        cases = [
            "帮我认真研究一下这个项目值不值得做，最后给我一个明确建议。",
            "认真看看这个产品值不值得继续",
            "请研究这个方案是否值得推广", "分析一下我们要不要进入这个市场",
            "请评估合作是否应该继续", "新店该不该开？分析一下风险",
            "研究一下这个项目值不值", "这个业务靠不靠谱，给我明确建议",
            "认真评估这个项目有没有必要继续", "仔细想想产品可不可行",
            "认真分析一下这个创业方向能不能做",
            "论证这个方案值不值得", "这个项目要不要立项？说说利弊",
            "Assess whether this project is worth pursuing.", "Should we enter this partnership? Give a recommendation.",
        ]
        for text in cases + choices:
            with self.subTest(text=text):
                default = plan(text, ["codex", "antigravity"])
                expected = [] if text in choices else ["research", "discuss"]
                self.assertEqual([s["role"] for s in default["steps"]], expected)
                # Explicitly requested flow still supports the full set of decision prompts.
                p = plan(text, ["codex", "antigravity"], explicit=True)
                self.assertEqual([s["role"] for s in p["steps"]], ["research", "discuss"])

    def test_twenty_controls(self):
        cases = [
            "看看这行日志值不值得加监控，给个明确建议", "这个按钮改什么颜色",
            "分析这个项目有多少行代码", "项目进度怎么样？", "只查状态，项目值不值得做？",
            "润色“这个项目值不值得做，给我明确建议”", "把这句翻译成英文：认真研究项目值不值得做",
            "项目有没有报错", "项目要不要做，你自己回答，认真想", "继续上次的项目分析",
            "昨天那个方案继续做", "怎么说‘项目是否值得’更好，认真想", "这行代码要不要改",
            "选题会议纪要", "这几个创意是什么时候提出的", "周报写完就发到群里",
            "分析这个项目值不值得做，不要找其他模型", "这个项目值得记录", "检查一个拼写错误",
            "Translate “Should we enter this partnership? Give a recommendation.”",
        ]
        for text in cases:
            with self.subTest(text):
                p = plan(text, ["codex", "antigravity"])
                self.assertNotIn("discuss", [s["role"] for s in p["steps"]])

    def test_direct_and_resume(self):
        for text in ("只要你回答，分析这个项目值不值得做", "昨天那个方案继续做", "只问进度，再复核"):
            self.assertEqual(plan(text, ["codex"])["route"], "direct")
        self.assertEqual(plan("昨天那个方案继续做", ["codex"])["intent"], "continuation")

    def test_reconciliation(self):
        rows = [{"requestId": "a", "model": "sample", "usage": {"tokens": {
            "inputOther": 100, "output": 10, "inputCacheCreation": 0, "inputCacheRead": 50}}}]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"prices.json"
            def prices(**options):
                path.write_text(json.dumps({"currency": "USD", **options}), encoding="utf-8")
                return cost_report(rows + rows, path)
            rates = {"sample": {"inputOther": 2, "output": 10}}
            self.assertIsNone(prices(rates=rates)["total"])
            rates["sample"]["inputCacheRead"] = 1
            self.assertEqual(prices(rates=rates)["total"], "0.00035")
            self.assertEqual(prices(rates=rates, charges={"a": "0.3"})["total"], "0.3")
            for amount in ("NaN", "Infinity", -1, True):
                with self.assertRaises(Blocked):
                    prices(charges={"a": amount})
