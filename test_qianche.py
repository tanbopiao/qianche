#!/usr/bin/env python3
"""前车 qianche 红蓝自攻：单测＋CLI 冒烟＋MCP 往返。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
QI = sys.executable
MOD = str(HERE / "qianche.py")

IDX = {
    "schema": "qianche-index/v1",
    "generated": "2026-12-20T01:00:00",
    "packages": [
        {"ecosystem": "npm", "name": "drizzle-orm", "version": "0.36.0", "repo": "drizzle-team/drizzle-orm"},
        {"ecosystem": "pypi", "name": "fake-pkg", "version": "1.2.3", "repo": "example/fake"},
    ],
    "landmines": [
        {"id": "drizzle-team/drizzle-orm#3402", "ecosystem": "npm", "package": "drizzle-orm", "version": "0.36.0",
         "issue": {"number": 3402, "title": "[BUG]: node-postgres client doesn't have end function", "url": "https://github.com/drizzle-team/drizzle-orm/issues/3402", "labels": ["bug"]},
         "symbols": ["$client.end", "drizzle-orm/node-postgres"],
         "corroborators": ["node-postgres", "pg.Pool"],
         "workaround": {"author": "cluah", "reactions": 3, "quote": "const pool = new pg.Pool(...); const db = drizzle(pool);"}},
        {"id": "example/fake#1", "ecosystem": "pypi", "package": "fake-pkg", "version": "1.2.3",
         "issue": {"number": 1, "title": "weird crash", "url": "u", "labels": []},
         "symbols": ["do_thing"], "corroborators": ["MODE_X"], "workaround": None},
    ],
}

PY_FILE = "import fake_pkg\nfake_pkg.do_thing(MODE_X)\n"
PY_FILE_NOCORROB = "import fake_pkg\nfake_pkg.do_thing()\n"
TS_FILE = "import { drizzle } from 'drizzle-orm/node-postgres';\nawait db.$client.end();\n"
UNRELATED = "print('hello world')\n"


def mcp_send(proc, obj):
    proc.stdin.write(json.dumps(obj) + "\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    return json.loads(line)


def load_mod():
    import importlib.util as iu
    spec = iu.spec_from_file_location("qianche_mod", MOD)
    m = iu.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class TestUnits(unittest.TestCase):
    def test_non_bug_filter(self):
        m = load_mod()
        self.assertFalse(m.is_non_bug("[BUG]: crash on end", ["bug"]))
        self.assertTrue(m.is_non_bug("Feature request: add retry", ["enhancement"]))
        self.assertTrue(m.is_non_bug("DOC: update readme", []))
        self.assertFalse(m.is_non_bug("Crash when version pinned", ["needs-triage"]))

    def test_extract_symbols(self):
        m = load_mod()
        syms = m.extract_symbols("uses `$client.end` and `pg.Pool` and `True` and `ok`")
        self.assertIn("$client.end", syms)
        self.assertNotIn("True", syms)
        self.assertNotIn("ok", syms)

    def test_parse_requirements(self):
        m = load_mod()
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("requests==2.31.0\n# comment\nflask>=2.0\nnumpy == 1.26.4\n-r other.txt\n")
            p = f.name
        pins = m.parse_requirements(p)
        os.unlink(p)
        self.assertEqual(pins, [("pypi", "requests", "2.31.0"), ("pypi", "numpy", "1.26.4")])

    def test_parse_package_lock(self):
        m = load_mod()
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"packages": {"node_modules/drizzle-orm": {"version": "0.36.0"},
                                    "node_modules/@scope/x": {"version": "1.0"},
                                    "node_modules/a/node_modules/b": {"version": "2.0"}}}, f)
            p = f.name
        pins = m.parse_package_lock(p)
        os.unlink(p)
        self.assertEqual(pins, [("npm", "drizzle-orm", "0.36.0")])

    def test_check_pass_block_warn_deny_once(self):
        m = load_mod()
        root = tempfile.mkdtemp()
        try:
            v = m.check_text(IDX, "src/db.ts", TS_FILE, "s1", root)
            self.assertEqual(v["action"], "block")
            self.assertIn("3402", v["message"])
            self.assertIn("cluah", v["message"])
            # 拦一次后同会话放行
            v2 = m.check_text(IDX, "src/db.ts", TS_FILE, "s1", root)
            self.assertEqual(v2["action"], "pass")
            self.assertIn("shown_before", v2)
            # 新会话再拦
            v3 = m.check_text(IDX, "src/db.ts", TS_FILE, "s2", root)
            self.assertEqual(v3["action"], "block")
            # 符号命中但无佐证 → warn
            v4 = m.check_text(IDX, "a.py", PY_FILE_NOCORROB, "s3", root)
            self.assertEqual(v4["action"], "warn")
            # 无命中 → pass
            v5 = m.check_text(IDX, "b.py", UNRELATED, "s3", root)
            self.assertEqual(v5["action"], "pass")
            # reset 后再拦
            self.assertTrue(m.reset_state("s1", root))
            v6 = m.check_text(IDX, "src/db.ts", TS_FILE, "s1", root)
            self.assertEqual(v6["action"], "block")
        finally:
            shutil.rmtree(root, ignore_errors=True)


class TestCliAndMcp(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.idxdir = Path(self.root) / ".qianche"
        self.idxdir.mkdir()
        (self.idxdir / "index.json").write_text(json.dumps(IDX), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_cli_check_block(self):
        f = Path(self.root) / "db.ts"
        f.write_text(TS_FILE)
        r = subprocess.run([QI, MOD, "--root", self.root, "check", "--file", str(f), "--session", "cs1"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        v = json.loads(r.stdout)
        self.assertEqual(v["action"], "block")
        r2 = subprocess.run([QI, MOD, "--root", self.root, "check", "--file", str(f), "--session", "cs1"],
                            capture_output=True, text=True)
        v2 = json.loads(r2.stdout)
        self.assertEqual(v2["action"], "pass")

    def test_cli_list_and_missing_index(self):
        r = subprocess.run([QI, MOD, "--root", self.root, "list"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(len(json.loads(r.stdout)["landmines"]), 2)
        empty = tempfile.mkdtemp()
        try:
            r2 = subprocess.run([QI, MOD, "--root", empty, "list"], capture_output=True, text=True)
            self.assertEqual(r2.returncode, 1)
            self.assertIn("索引不存在", r2.stdout)
        finally:
            shutil.rmtree(empty, ignore_errors=True)

    def test_mcp_roundtrip(self):
        proc = subprocess.Popen([QI, MOD, "--mcp", "--root", self.root], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        try:
            init = mcp_send(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                   "params": {"protocolVersion": "2024-11-05"}})
            self.assertEqual(init["result"]["serverInfo"]["name"], "qianche")
            lst = mcp_send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            names = {t["name"] for t in lst["result"]["tools"]}
            self.assertEqual(names, {"qianche_check", "qianche_list", "qianche_reset"})
            call = mcp_send(proc, {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                   "params": {"name": "qianche_check",
                                              "arguments": {"path": "src/db.ts", "content": TS_FILE, "session": "m1"}}})
            val = json.loads(call["result"]["content"][0]["text"])
            self.assertEqual(val["action"], "block")
            self.assertNotIn("isError", call["result"])
            # 业务错误（索引缺失）走 isError：另起无索引根的服务
            empty_root = tempfile.mkdtemp()
            proc2 = subprocess.Popen([QI, MOD, "--mcp", "--root", empty_root], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
            try:
                call2 = mcp_send(proc2, {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                         "params": {"name": "qianche_check", "arguments": {"path": "x.py", "content": "x"}}})
                self.assertTrue(call2["result"].get("isError"))
            finally:
                proc2.stdin.close()
                proc2.wait(timeout=10)
                shutil.rmtree(empty_root, ignore_errors=True)
            # unknown tool → -32603
            bad = mcp_send(proc, {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                                  "params": {"name": "nope", "arguments": {}}})
            self.assertEqual(bad["error"]["code"], -32603)
            # 通知无响应
            proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
            proc.stdin.flush()
            # unknown method → -32601
            nf = mcp_send(proc, {"jsonrpc": "2.0", "id": 6, "method": "no/such"})
            self.assertEqual(nf["error"]["code"], -32601)
            # reset 工具
            rs = mcp_send(proc, {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                                 "params": {"name": "qianche_reset", "arguments": {"session": "m1"}}})
            self.assertTrue(json.loads(rs["result"]["content"][0]["text"])["reset"])
        finally:
            proc.stdin.close()
            proc.wait(timeout=10)

    def test_mcp_invalid_json(self):
        proc = subprocess.Popen([QI, MOD, "--mcp", "--root", self.root], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        try:
            proc.stdin.write("not-json{{{\n")
            proc.stdin.flush()
            resp = json.loads(proc.stdout.readline())
            self.assertEqual(resp["error"]["code"], -32700)
        finally:
            proc.stdin.close()
            proc.wait(timeout=10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
