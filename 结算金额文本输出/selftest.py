#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自测脚本：把需求里的金额对照和示例逐条跑一遍。

    python3 selftest.py

退出码 0 = 全部通过；1 = 有失败。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from settlementtext.core import (  # noqa: E402
    AMOUNT_CASES,
    SAMPLE_OUTPUT,
    SAMPLE_QUOTE,
    SAMPLE_WIND,
    compose,
    extract_buy_total,
    format_amount,
    normalize_quote,
)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass

    checks: list[tuple[str, bool, str]] = []

    for raw, expected in AMOUNT_CASES:
        amount = extract_buy_total(f"买入总额\n{raw}")
        actual = format_amount(amount) if amount is not None else "（没抓到）"
        checks.append((f"{raw} → {expected}", actual == expected, actual))

    result = compose(SAMPLE_QUOTE, SAMPLE_WIND)
    actual_output = result.get("output", "")
    checks.append(("示例输出逐字一致", actual_output == SAMPLE_OUTPUT, repr(actual_output)))

    checks.append(
        (
            "没有「买入总额」时不猜",
            compose(SAMPLE_QUOTE, "买入净价 100.12\n到期收益率 2.05%") == {
                "ok": False,
                "error": "未识别到买入总额",
                "hint": "请确认粘贴的是万得持有期计算器结果，且包含「买入总额」一行。",
            },
            "已直接拒绝",
        )
    )

    cleaned = normalize_quote("（4.23Y  2528003.IB）")
    checks.append(("全角括号去掉、双空格保留", cleaned == "4.23Y  2528003.IB", cleaned))

    ok = all(passed for _, passed, _ in checks)
    for name, passed, detail in checks:
        mark = "✓" if passed else "✗"
        print(f"{mark} {name}" + ("" if passed else f"：实际 {detail}"))
    print(f"\n{'全部通过' if ok else '有失败'}：{sum(p for _, p, _ in checks)}/{len(checks)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
