"""把代理实时流（stream.jsonl）整理成协议目录 + 覆盖率报告。

用法: python live_catalog.py
产物:
  _work/capture/live/live_catalog.json   每个 cmd 的成对样本与统计
  _work/capture/live/live_summary.md     人读的覆盖率报告
"""
import json
import os
import collections

LIVE = r"<PROJECT>"
BANK = r"<PROJECT>"


def serial_of(rec):
    try:
        return rec["tree"]["1"][0]["3"][0]
    except Exception:
        return None


def main():
    path = os.path.join(LIVE, "stream.jsonl")
    recs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]

    # 按 (conn, dir, cmd, serial) 索引
    reqs = []
    rsps = collections.defaultdict(list)
    for r in recs:
        s = serial_of(r)
        if r["dir"] == "c2s":
            reqs.append((r["conn"], r["cmd"], s, r))
        else:
            rsps[(r["conn"], r["cmd"], s)].append(r)

    pairs = []
    paired_rsp = set()
    for conn, cmd, s, req in reqs:
        key = (conn, cmd + 100000, s)
        cand = rsps.get(key)
        if cand:
            rsp = cand[0]
            paired_rsp.add((conn, cmd + 100000, s))
            pairs.append((cmd, req, rsp))
        else:
            pairs.append((cmd, req, None))

    cat = {}
    for cmd, req, rsp in pairs:
        c = cat.setdefault(str(cmd), {
            "cmd": cmd, "count": 0, "req_len": [], "rsp_len": [],
            "samples": [],
        })
        c["count"] += 1
        c["req_len"].append(req["len"])
        if rsp is not None:
            c["rsp_len"].append(rsp["len"])
        if len(c["samples"]) < 2:
            c["samples"].append({
                "req_tree": req["tree"], "req_hex": req["hex"][:300],
                "rsp_tree": None if rsp is None else rsp["tree"],
                "rsp_hex": None if rsp is None else rsp["hex"][:300],
            })
    for c in cat.values():
        c["req_len"] = [min(c["req_len"]), max(c["req_len"])]
        c["rsp_len"] = [min(c["rsp_len"]), max(c["rsp_len"])] if c["rsp_len"] else None

    json.dump(cat, open(os.path.join(LIVE, "live_catalog.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # 覆盖率
    bank = json.load(open(BANK, encoding="utf-8")) if os.path.exists(BANK) else {}
    bank_req = {int(k) for k in bank}
    have = {int(k) for k in cat}
    both = sorted(have & bank_req)
    new_only = sorted(have - bank_req)
    miss = sorted(bank_req - have)
    paired = sum(1 for c in cat.values() if c["samples"] and c["samples"][0]["rsp_tree"] is not None)

    lines = []
    lines.append("# 实时抓包协议统计\n")
    lines.append("- 帧总数：**%d**" % len(recs))
    lines.append("- 请求 cmd：**%d**，其中成对（有应答）：**%d**" % (len(have), paired))
    lines.append("- 旧回放库覆盖：**%d**" % len(bank_req))
    lines.append("- 本次新增（库里没有的）：**%d**" % len(new_only))
    lines.append("- 合计知识覆盖：**%d**\n" % (len(have | bank_req)))
    lines.append("## 新增 cmd（本次抓到、回放库没有）\n")
    lines.append("| cmd | 次数 | 请求长度 | 应答长度 |")
    lines.append("|---|---|---|---|")
    for k in new_only:
        c = cat[str(k)]
        lines.append("| %d | %d | %s | %s |" % (k, c["count"], c["req_len"], c["rsp_len"]))
    lines.append("\n## 全部 cmd\n")
    lines.append("| cmd | 次数 | 请求 | 应答 |")
    lines.append("|---|---|---|---|")
    for k in sorted(have):
        c = cat[str(k)]
        lines.append("| %d | %d | %s | %s |" % (k, c["count"], c["req_len"], c["rsp_len"]))
    open(os.path.join(LIVE, "live_summary.md"), "w", encoding="utf-8").write("\n".join(lines))

    print("成对 %d / 请求 %d" % (paired, len(have)))
    print("新增 %d：%s" % (len(new_only), new_only))
    print("旧库仍未覆盖 %d：%s" % (len(miss), miss[:20]))
    print("总知识覆盖 %d" % len(have | bank_req))


if __name__ == "__main__":
    main()
