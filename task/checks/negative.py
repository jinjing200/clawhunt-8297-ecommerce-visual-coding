#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""负例校验：把参考成品复制到临时目录并做 3 处定向破坏，逐条期望 rubric 判不通过。

    cd task && python3 checks/negative.py

结果写到 checks/negative.json。任一条负例仍然全部通过，说明对应 rubric 失去区分力。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TASK = os.path.dirname(HERE)
RESULTS = os.path.join(HERE, "negative.json")


def mutate_copy(dst, rel, old, new):
    fp = os.path.join(dst, rel)
    txt = open(fp, encoding="utf-8").read()
    assert old in txt, "mutation target not found in %s" % rel
    open(fp, "w", encoding="utf-8").write(txt.replace(old, new, 1))


CASES = [
    {"id": "N-1", "desc": "阶梯价折扣率置 0（pricing.js：tierPctFor 直接返回 0）", "groups": "quant",
     "rel": "reference/js/pricing.js", "old": "  if (!product.tiered) return 0;", "new": "  return 0;",
     "expect_fail": ["Q-C2", "Q-C7", "Q-C8"]},
    {"id": "N-2", "desc": "删掉手机号校验（app.js：validateAddress 里手机号那条条件恒假）", "groups": "functional",
     "rel": "reference/js/app.js", "old": '  if (!/^1[3-9]\\d{9}$/.test(a.phone || "")) errs.push', "new": "  if (false) errs.push",
     "expect_fail": ["F17", "F19"]},
    {"id": "N-3", "desc": "把卡片间距改小（styles.css：--space-4 16px → 4px）", "groups": "visual",
     "rel": "reference/styles.css", "old": "--space-4: 16px;", "new": "--space-4: 4px;",
     "expect_fail": ["visual"]},
]


def main():
    env = dict(os.environ, VERIFY_QUIET="1")
    out = []
    ok_all = True
    for c in CASES:
        tmp = tempfile.mkdtemp(prefix="neg_%s_" % c["id"])
        try:
            dst = os.path.join(tmp, "task")
            shutil.copytree(TASK, dst, ignore=shutil.ignore_patterns("_shots", "__pycache__"))
            mutate_copy(dst, c["rel"], c["old"], c["new"])
            cmd = [sys.executable, os.path.join(dst, "checks", "verify.py"), "--groups", c["groups"]]
            p = subprocess.run(cmd, cwd=dst, env=env, capture_output=True, text=True, timeout=600)
            rep_path = os.path.join(dst, "checks", "report.json")
            fails = []
            total = 0
            if os.path.exists(rep_path):
                rep = json.load(open(rep_path, encoding="utf-8"))
                total = rep["total"]
                fails = [x["id"] for x in rep["checks"] if not x["ok"]]
            caught = p.returncode != 0 and len(fails) > 0
            hit = [f for f in c["expect_fail"] if any(f == x or (f == "visual" and x.startswith("V-")) for x in fails)]
            ok = caught and len(hit) >= 1
            ok_all = ok_all and ok
            rec = {"id": c["id"], "desc": c["desc"], "groups": c["groups"], "exit_code": p.returncode,
                   "total_checks": total, "failed_checks": fails, "expected_fail_hit": hit, "caught": ok}
            out.append(rec)
            print("%s %s | exit=%s failed=%s hit=%s" % ("OK " if ok else "BAD", c["id"], p.returncode, fails, hit))
            if p.returncode not in (0, 1):
                print(p.stderr[-800:])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    res = {"task_no": "00018", "all_caught": ok_all, "cases": out,
           "conclusion": "3 个负例全部被 rubric 判不通过：rubric 有区分力" if ok_all else "存在未被判不通过的负例，需检查对应 rubric"}
    json.dump(res, open(RESULTS, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(res["conclusion"])
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
