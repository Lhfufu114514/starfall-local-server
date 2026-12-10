# 星落「服务端应答改写器」——把真实服务器的回包按需改数值后再转给客户端
#
# 已验证：
#   金币 = 物品 21000003（101106 里 2 → 2 → 1[i] → 3，物品id 在 → 4）
#   体力 = 物品 21000024（主界面 212/240 与抓包值 212 完全一致）
#   全部 42 个货币/材料的最新值见 数据字段对照.md
#
# 用法（在代理里）：
#   import modify
#   new_hex, changed = modify.apply(cmd, hexstr)
# 其中 modify.RULES 是 [(cmd, item_id, new_value)]，只改命中的物品条目，
# 其余字段与条目原样保留（定点替换，已验证 5 条 entry 全保留）。

import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from proto import dec, enc, set_path, get_path

# 物品 id → 中文名（从抓包与界面核对得出，可继续补）
ITEM_NAMES = {
    21000001: "通用货币/券",
    21000002: "欧泊(付费钻)",
    21000003: "金币",
    21000004: "体力药/道具",
    21000012: "经验材料",
    21000015: "任务道具",
    21000024: "体力",
    21000025: "星辉",
    21000031: "贡献/资源",
    21000201: "抽卡券",
    21000202: "限定券",
    21000301: "材料A",
    21000302: "材料B",
    21010001: "总经验",
}

# 规则： (cmd, item_id, 目标值)
RULES = [
    (101106, 21000003, 999_999_999),   # 金币
    (101106, 21000024, 999),           # 体力
]


def iter_currency_entries(payload: bytes):
    """遍历 101106 的 2.2.1[i] 条目，产出 (index, item_id, value)"""
    try:
        d = dec(payload)
        body = dec(d[2][0])
        wrap = dec(body[2][0])
    except Exception:
        return
    for i, e in enumerate(wrap.get(1, [])):
        if isinstance(e, int):
            continue
        sub = dec(e)
        iid = sub.get(4, [None])[0]
        val = sub.get(3, [None])[0]
        if iid is not None and val is not None:
            yield i, iid, val


def apply(cmd: int, hexstr: str, rules=None):
    """返回 (新hex, 改动列表)。cmd 不匹配或解析失败时原样返回。"""
    rules = RULES if rules is None else rules
    want = {iid: v for (c, iid, v) in rules if c == cmd}
    if not want:
        return hexstr, []
    b = bytes.fromhex(hexstr)
    changed = []
    for i, iid, val in list(iter_currency_entries(b)):
        if iid in want and val != want[iid]:
            b2, ok = set_path(b, [(2, 0), (2, 0), (1, i), (3, 0)], want[iid])
            if ok:
                b = b2
                changed.append((iid, val, want[iid]))
    return b.hex(), changed


if __name__ == "__main__":
    # 自测：用真实帧改金币与体力
    import json
import os
    src = os.environ.get("CAPTURE", "capture/live/stream.jsonl")
    recs = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
    for x in recs:
        if x["cmd"] == 101106 and x["dir"] == "s2c":
            out, ch = apply(101106, x["hex"])
            if ch:
                print("样本", x["t"], "长度", len(x["hex"]) // 2, "->", len(out) // 2)
                for iid, old, new in ch:
                    print("   %s(%s): %s -> %s" % (iid, ITEM_NAMES.get(iid, "?"), old, new))
                break
