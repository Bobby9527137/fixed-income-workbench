# -*- coding: utf-8 -*-
"""核心逻辑测试：金额抓取、单位换算、文本拼装。"""

from __future__ import annotations

import unittest

from settlementtext.core import (
    AMOUNT_CASES,
    SAMPLE_OUTPUT,
    SAMPLE_QUOTE,
    SAMPLE_WIND,
    compose,
    extract_buy_total,
    format_amount,
    normalize_quote,
)


def amount_of(raw: str):
    return extract_buy_total(f"买入总额\n{raw}")


class AmountFormatTest(unittest.TestCase):
    def test_required_cases(self) -> None:
        for raw, expected in AMOUNT_CASES:
            with self.subTest(raw=raw):
                amount = extract_buy_total(f"买入总额\n{raw}")
                self.assertIsNotNone(amount)
                self.assertEqual(format_amount(amount), expected)

    def test_five_significant_digits(self) -> None:
        cases = {
            "12,345.00": "1.2345万元",
            "99,999.00": "10.000万元",
            "0.00": "0.00万元",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(format_amount(amount_of(raw)), expected)

    def test_yi_boundary(self) -> None:
        self.assertEqual(format_amount(amount_of("100,000,000")), "1.0000亿元")
        self.assertEqual(format_amount(amount_of("99,999,999")), "10000.00万元")


class ExtractTest(unittest.TestCase):
    def test_label_variants(self) -> None:
        cases = {
            "买入总额\n103,551,984.78": "103551984.78",
            "买入总额：103,551,984.78": "103551984.78",
            "买入总额（元）\n103,551,984.78": "103551984.78",
            "买入总额(元) 103,551,984.78 元": "103551984.78",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(str(extract_buy_total(text)), expected)

    def test_no_label_returns_none(self) -> None:
        self.assertIsNone(extract_buy_total("买入净价 100.12\n到期收益率 2.05%\n全价 103.55"))
        self.assertIsNone(extract_buy_total(""))
        self.assertIsNone(extract_buy_total("买入总额\n--"))

    def test_does_not_take_other_number(self) -> None:
        # 标签后面紧跟的不是数字：不能跳到后面的其他数字上去顶替。
        text = "买入总额\n（未计算）\n持有期收益 12,345.67"
        self.assertIsNone(extract_buy_total(text))


class ComposeTest(unittest.TestCase):
    def test_example_output_exact(self) -> None:
        result = compose(SAMPLE_QUOTE, SAMPLE_WIND)
        self.assertTrue(result["ok"])
        self.assertEqual(result["output"], SAMPLE_OUTPUT)
        self.assertEqual(result["amountText"], "2.0443亿元")

    def test_brackets_removed_spacing_kept(self) -> None:
        quote = "（4.23Y  2528003.IB  25江苏债18）"
        result = compose(quote, "买入总额\n1,050,000.00")
        self.assertEqual(
            result["output"],
            "4.23Y  2528003.IB  25江苏债18\n结算金额：105.00万元",
        )

    def test_half_width_brackets(self) -> None:
        self.assertEqual(normalize_quote("(abc  def)"), "abc  def")
        self.assertEqual(normalize_quote("（abc）"), "abc")

    def test_missing_amount_is_reported(self) -> None:
        result = compose(SAMPLE_QUOTE, "买入净价 100.12")
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "未识别到买入总额")

    def test_empty_quote_is_reported(self) -> None:
        result = compose("   ", SAMPLE_WIND)
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "请先粘贴询价行")


if __name__ == "__main__":
    unittest.main()
