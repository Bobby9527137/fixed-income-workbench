# -*- coding: utf-8 -*-
"""结算金额文本输出的核心逻辑。

输入两段文本：

* 询价行（整行原样，可能带全角/半角括号）
* 万得持有期计算器的整段复制文本

输出：

* 去掉括号的询价行
* 一行 ``结算金额：X.XXXX亿元``

只做本地文本处理：不识别债券要素、不算净价、不联网、不调万得。
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

NOT_FOUND = "未识别到买入总额"
EMPTY_QUOTE = "请先粘贴询价行"

HINT_NOT_FOUND = "请确认粘贴的是万得持有期计算器结果，且包含「买入总额」一行。"
HINT_EMPTY_QUOTE = "把整行询价粘贴到左边输入框，括号会一并去掉。"

YI = Decimal("100000000")
WAN = Decimal("10000")

# 只删括号本身，其余字符（双空格、简称、顺序、全角符号）一律原样。
_BRACKETS = str.maketrans({"(": None, ")": None, "（": None, "）": None})

# 「买入总额」后允许：空白/换行、可选括号、可选「元」、可选冒号，然后取数。
# 数字必须紧跟在标签后面，避免把页面上别的数字当成买入总额。
_BUY_TOTAL_RE = re.compile(
    r"买入总额\s*[（(]?\s*元?\s*[)）]?\s*[:：]?\s*([0-9][0-9,]*(?:\.[0-9]+)?)"
)

_MAX_DECIMALS = 12


def normalize_quote(text: str) -> str:
    """去掉询价行首尾空白和全部括号；内部排版完全不动。"""
    quote = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    return quote.translate(_BRACKETS).strip()


def extract_buy_total(text: str) -> Decimal | None:
    """从万得结果里抓「买入总额」后面的数；抓不到返回 None，绝不猜。"""
    normalized = unicodedata.normalize("NFKC", text)
    match = _BUY_TOTAL_RE.search(normalized)
    if match is None:
        return None
    raw = match.group(1).replace(",", "")
    try:
        return Decimal(raw)
    except InvalidOperation:  # 理论上正则已保证，兜底不抛异常
        return None


def _quantize(value: Decimal, digits: int) -> str:
    quantum = Decimal(1).scaleb(-digits)
    return format(value.quantize(quantum, rounding=ROUND_HALF_UP), "f")


def _significant_digits(text: str) -> int:
    digits = text.lstrip("-").replace(".", "").lstrip("0")
    return len(digits)


def format_amount(amount: Decimal) -> str:
    """≥1 亿用亿元 4 位小数；<1 亿用万元 2 位小数；有效数字不足 5 位时自动加小数位。"""
    if amount < 0:
        return "-" + format_amount(-amount)
    if amount == 0:
        return "0.00万元"

    if amount >= YI:
        value, unit, digits = amount / YI, "亿元", 4
    else:
        value, unit, digits = amount / WAN, "万元", 2

    text = _quantize(value, digits)
    while _significant_digits(text) < 5 and digits < _MAX_DECIMALS:
        digits += 1
        text = _quantize(value, digits)
    return f"{text}{unit}"


def compose(quote: str, wind: str) -> dict:
    """把两段文本合成成交文本；返回可直接 JSON 化的结果。"""
    quote = quote if isinstance(quote, str) else ""
    wind = wind if isinstance(wind, str) else ""

    cleaned = normalize_quote(quote)
    if not cleaned:
        return {"ok": False, "error": EMPTY_QUOTE, "hint": HINT_EMPTY_QUOTE}

    amount = extract_buy_total(wind)
    if amount is None:
        return {"ok": False, "error": NOT_FOUND, "hint": HINT_NOT_FOUND}

    amount_text = format_amount(amount)
    return {
        "ok": True,
        "output": f"{cleaned}\n结算金额：{amount_text}",
        "amount": format(amount, "f"),
        "amountDisplay": format(amount, ",.2f"),
        "amountText": amount_text,
    }


# ------------------------------------------------------------------ 验收用例
# 需求里的 6 条金额对照，测试与自测脚本共用同一份数据。
AMOUNT_CASES: tuple[tuple[str, str], ...] = (
    ("103,551,984.78", "1.0355亿元"),
    ("100,000,000.00", "1.0000亿元"),
    ("204,429,200.00", "2.0443亿元"),
    ("35,512,000.00", "3551.20万元"),
    ("5,512,000.00", "551.20万元"),
    ("1,050,000.00", "105.00万元"),
)

SAMPLE_QUOTE = (
    "(4.23Y  2528003.IB  25江苏债18  1.628  2E  11月12日+1  "
    "华泰证券 出给 招商银行)"
)
SAMPLE_WIND = "万得持有期计算器（示例）\n买入总额\n204,429,200.00"
SAMPLE_OUTPUT = (
    "4.23Y  2528003.IB  25江苏债18  1.628  2E  11月12日+1  "
    "华泰证券 出给 招商银行\n结算金额：2.0443亿元"
)
