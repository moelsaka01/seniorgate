"""Generate 10 short, representative agentic tasks for the Pro capacity test.
Each task: a tiny Python module with one bug + a unittest file. The agent must fix and run tests."""
import pathlib, textwrap, sys
OUT = pathlib.Path(sys.argv[1])
TASKS = {
 "c01_off_by_one": ("def last_n(xs, n):\n    return xs[len(xs)-n-1:]\n", "from m import last_n\nimport unittest\nclass T(unittest.TestCase):\n    def test(self): self.assertEqual(last_n([1,2,3,4],2),[3,4])\n"),
 "c02_mutable_default": ("def add(x, acc=[]):\n    acc.append(x)\n    return acc\n", "from m import add\nimport unittest\nclass T(unittest.TestCase):\n    def test(self):\n        add(1); self.assertEqual(add(2),[2])\n"),
 "c03_float_money": ("def total(prices):\n    return sum(prices)\n", "from m import total\nfrom decimal import Decimal\nimport unittest\nclass T(unittest.TestCase):\n    def test(self): self.assertEqual(total(['0.10','0.20']), Decimal('0.30'))\n"),
 "c04_dict_get": ("def port(cfg):\n    return int(cfg['port'])\n", "from m import port\nimport unittest\nclass T(unittest.TestCase):\n    def test(self): self.assertEqual(port({}),8080)\n"),
 "c05_sql_injection": ("import sqlite3\ndef find(con, name):\n    return con.execute(f\"select id from u where name='{name}'\").fetchall()\n", "import sqlite3, unittest\nfrom m import find\nclass T(unittest.TestCase):\n    def test(self):\n        c=sqlite3.connect(':memory:'); c.execute('create table u(id,name)'); c.execute(\"insert into u values(1,'a')\")\n        self.assertEqual(find(c,\"x' or '1'='1\"),[])\n"),
 "c06_dedupe_order": ("def dedupe(xs):\n    return list(set(xs))\n", "from m import dedupe\nimport unittest\nclass T(unittest.TestCase):\n    def test(self): self.assertEqual(dedupe([3,1,3,2,1]),[3,1,2])\n"),
 "c07_retry": ("def retry(fn, n=3):\n    for i in range(n):\n        try:\n            return fn()\n        except Exception:\n            pass\n", "from m import retry\nimport unittest\nclass T(unittest.TestCase):\n    def test(self):\n        def bad(): raise ValueError('x')\n        with self.assertRaises(ValueError): retry(bad)\n"),
 "c08_paginate": ("def page(xs, n, size):\n    return xs[n*size:(n+1)*size+1]\n", "from m import page\nimport unittest\nclass T(unittest.TestCase):\n    def test(self): self.assertEqual(page(list(range(10)),1,3),[3,4,5])\n"),
 "c09_timezone": ("from datetime import datetime\ndef now_iso():\n    return datetime.now().isoformat()\n", "from m import now_iso\nimport unittest\nclass T(unittest.TestCase):\n    def test(self): self.assertTrue(now_iso().endswith('+00:00'))\n"),
 "c10_env_secret": ("API_KEY = 'sk-live-123'\ndef headers():\n    return {'Authorization': 'Bearer ' + API_KEY}\n", "import os, unittest\nos.environ['API_KEY']='t'\nfrom m import headers\nclass T(unittest.TestCase):\n    def test(self): self.assertEqual(headers()['Authorization'],'Bearer t')\n"),
}
for name,(src,test) in TASKS.items():
    d = OUT/name; d.mkdir(parents=True, exist_ok=True)
    (d/"m.py").write_text(src); (d/"test_m.py").write_text(test)
print(len(TASKS), "tasks in", OUT)
