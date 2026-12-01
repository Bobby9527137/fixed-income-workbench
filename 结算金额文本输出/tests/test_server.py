# -*- coding: utf-8 -*-
"""服务端测试：健康检查、示例、拼装接口、静态页。"""

from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request

import app

from settlementtext.core import SAMPLE_OUTPUT, SAMPLE_QUOTE, SAMPLE_WIND


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.httpd = app.QuietThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _get(self, path: str) -> tuple[int, bytes]:
        with urllib.request.urlopen(self.base + path, timeout=5) as response:
            return response.status, response.read()

    def _post(self, path: str, payload: dict) -> tuple[int, dict]:
        request = urllib.request.Request(
            self.base + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            with exc:
                return exc.code, json.loads(exc.read().decode("utf-8"))

    def test_health(self) -> None:
        status, body = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_index(self) -> None:
        status, body = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("结算金额文本输出".encode("utf-8"), body)

    def test_sample(self) -> None:
        status, body = self._get("/api/sample")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("4.23Y", data["quote"])
        self.assertIn("买入总额", data["wind"])

    def test_compose_endpoint(self) -> None:
        status, data = self._post(
            "/api/compose",
            {
                "quote": SAMPLE_QUOTE,
                "wind": SAMPLE_WIND,
            },
        )
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(data["output"], SAMPLE_OUTPUT)

    def test_compose_missing_amount(self) -> None:
        status, data = self._post(
            "/api/compose", {"quote": SAMPLE_QUOTE, "wind": "买入净价 100.12"}
        )
        self.assertEqual(status, 200)
        self.assertFalse(data["ok"])
        self.assertEqual(data["error"], "未识别到买入总额")

    def test_compose_bad_payload(self) -> None:
        status, data = self._post("/api/compose", {"quote": 1, "wind": ""})
        self.assertEqual(status, 400)
        self.assertFalse(data["ok"])


if __name__ == "__main__":
    unittest.main()
