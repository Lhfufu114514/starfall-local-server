"""生成 星落 角色id↔中文名 对照表（最终版）

原理：spine `.skel` 里保留了美术侧的中文命名（例：cardspine_10098_1.skel 内含「列蒂西雅」）。
按文件名取 id，清洗工序词后按 spine 类型加权投票（cardspine 权重 2，其余 1）。
输出到 D:\\星落资源\\05_索引\\
"""
import os
import re
import json
import collections

TEXT_ROOT = r"<PROJECT>"
OUT = r"<EXPORT>"

CJK = re.compile(rb"(?:[\xe4-\xe9][\x80-\xbf]{2}){1,10}")
NAME_RE = re.compile(r"^[\u4e00-\u9fa5A-Za-z][\u4e00-\u9fa5A-Za-z0-9·]{1,11}$")
FILE_RE = re.compile(r"^(cardspine|battlespine|npcspine|dialoghead|maincs)_(\w+)")
KIND = {"cardspine": 5, "battlespine": 5, "npcspine": 8, "dialoghead": 8, "maincs": 5}

NOISE = set("""立绘 小人 新项目 新建文件夹 皮肤 表情 剧情 卡面 动作 待机 战斗 怪物 场景 界面 特效 默认 新 测试 临时 副本 素材
动画 背景 头像 半身 全身 默认皮肤 普通 修改 调整 新版 不知道 待定 未命名 无 空 备用 废弃 已完成 完成 草稿
活动封面 活动 封面 图层 裙摆 手臂 躯干 头发 眼睛 其他资源 活动背景 期活动封面 罗亚活动封面 身体 脸部 嘴 眉毛 腿 脚
衣服 武器 披风 尾巴 耳朵 角 翅膀 坐骑 宠物 道具 合体 精一 精二 一阶 二阶 三阶 法师 战士 骑士 刺客 射手 辅助 坦克
男 女 小孩 老人 路人 士兵 商人 卫兵 侍女 管家 首领 魔王 女神 神明 召唤物 分身 替身 影子""".split())
SUF = ["皮肤", "立绘", "小人", "卡面", "表情", "动作", "待机", "战斗", "头像", "半身", "全身",
       "剧情", "新项目", "新建文件夹", "活动封面", "封面", "图层", "一阶", "二阶", "三阶", "精一", "精二"]
BAD = ["外包", "项目", "工作", "拆分", "制作", "导入", "提交", "工程", "版本", "抽卡", "重置",
       "阶段", "二进制", "角标", "通行证", "未上传", "男主", "女主", "主角", "文件夹", "资源",
       "其他", "其它", "美术", "设计", "策划", "程序", "测试", "角色"]

# 人工补录：能读出但被"通用词过滤"或只出现一次的
MANUAL = {
    "10027": "姬玛", "10034": "蒂娜", "10053": "希尔", "10056": "罗亚",
    "10059": "蒙娜", "10069": "阿斯特莉亚", "10080": "柯莱特尔", "10118": "莎尔拉",
}


def clean(t):
    for s in SUF:
        if t.endswith(s) and len(t) > len(s) + 1:
            t = t[: -len(s)]
    return t


def main():
    votes = collections.defaultdict(collections.Counter)
    df = collections.Counter()
    for root, ds, fs in os.walk(TEXT_ROOT):
        for f in fs:
            if not f.endswith(".skel"):
                continue
            m = FILE_RE.match(f)
            if not m:
                continue
            kind, ident = m.group(1), m.group(2)
            need = KIND.get(kind)
            if not need:
                continue
            mm = re.match(r"^(\d{%d})(?:\D|$)" % need, ident)
            if not mm:
                continue
            cid = mm.group(1)
            try:
                data = open(os.path.join(root, f), "rb").read()
            except Exception:
                continue
            toks = set()
            for x in CJK.finditer(data):
                try:
                    t = clean(x.group().decode("utf-8"))
                except Exception:
                    continue
                if not t or t in NOISE or not NAME_RE.match(t) or len(t) < 2:
                    continue
                if any(b in t for b in BAD):
                    continue
                toks.add(t)
            for t in toks:
                votes[(cid, t)][kind] += 2 if kind == "cardspine" else 1
                df[t] += 1

    best = collections.defaultdict(list)
    for (cid, t), c in votes.items():
        if df[t] > 6:
            continue
        best[cid].append((sum(c.values()), len(t), t, dict(c)))

    chars, npcs, monsters = [], [], []
    for cid, lst in best.items():
        lst.sort(key=lambda x: (-x[0], x[1]))
        score, _, t, kinds = lst[0]
        rec = {"id": cid, "name": t, "score": score, "kinds": kinds,
               "alts": [x[2] for x in lst[1:4]]}
        if len(cid) == 8:
            npcs.append(rec)
        elif cid.startswith("10"):
            chars.append(rec)
        else:
            monsters.append(rec)

    have = {r["id"] for r in chars}
    for cid, name in MANUAL.items():
        if cid not in have:
            chars.append({"id": cid, "name": name, "score": 0, "kinds": {"manual": 1}, "alts": []})
    chars.sort(key=lambda x: x["id"])
    npcs.sort(key=lambda x: x["id"])
    monsters.sort(key=lambda x: x["id"])

    # 卡面套数
    card_sets = collections.Counter()
    for root, ds, fs in os.walk(TEXT_ROOT):
        for f in fs:
            if f.startswith("cardspine_") and f.endswith(".atlas"):
                mm = re.match(r"^cardspine_(\d{5})", f)
                if mm:
                    card_sets[mm.group(1)] += 1

    os.makedirs(OUT, exist_ok=True)
    json.dump({"characters": chars, "npcs": npcs, "monsters": monsters},
              open(os.path.join(OUT, "角色id对照表.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    with open(os.path.join(OUT, "角色id对照表.csv"), "w", encoding="utf-8-sig", newline="") as f:
        f.write("角色id,名称,置信度,来源,其他候选,卡面套数\n")
        for r in chars:
            f.write("%s,%s,%d,%s,%s,%d\n" % (
                r["id"], r["name"], r["score"],
                "/".join("%s:%d" % (k, v) for k, v in r["kinds"].items()),
                "|".join(r["alts"]), card_sets.get(r["id"], 0)))

    with open(os.path.join(OUT, "卡面id名称对照.csv"), "w", encoding="utf-8-sig", newline="") as f:
        f.write("角色id,名称,卡面套数\n")
        m = {r["id"]: r["name"] for r in chars}
        for cid in sorted(card_sets):
            f.write("%s,%s,%d\n" % (cid, m.get(cid, ""), card_sets[cid]))

    with open(os.path.join(OUT, "角色id对照表.md"), "w", encoding="utf-8") as f:
        f.write("# 星落 角色 id ↔ 中文名\n\n")
        f.write("> 来源：spine `.skel` 里保留的美术命名（例：`cardspine_10098_1.skel` 内含「列蒂西雅」）。\n")
        f.write("> 按文件名取 id，清洗「立绘/小人/皮肤/表情/一阶…」等工序词，按 spine 类型加权投票（cardspine 权重 2）。\n")
        f.write("> 生成脚本：`D:\\星落抢救计划\\_work\\tools\\build_id_name_final.py`。**共 %d 个角色**。\n\n" % len(chars))
        f.write("| id | 名称 | 置信度 | 其他候选 | 卡面套数 |\n|---|---|---|---|---|\n")
        for r in chars:
            f.write("| %s | %s | %d | %s | %d |\n" % (
                r["id"], r["name"], r["score"], "、".join(r["alts"]), card_sets.get(r["id"], 0)))
        if npcs:
            f.write("\n## 附一：NPC / 对话立绘 id（8 位）\n\n| id | 名称 |\n|---|---|\n")
            for r in npcs:
                f.write("| %s | %s |\n" % (r["id"], r["name"]))
        if monsters:
            f.write("\n## 附二：怪物 / 敌人 id（20xxx 开头，来自 battlespine）\n\n| id | 名称 | 其他候选 |\n|---|---|---|\n")
            for r in monsters:
                f.write("| %s | %s | %s |\n" % (r["id"], r["name"], "、".join(r["alts"])))

    missing = [c for c in sorted(card_sets) if c not in {r["id"] for r in chars}]
    print("角色:", len(chars), "NPC:", len(npcs), "怪物:", len(monsters), "有卡面的 id:", len(card_sets))
    print("仍无名字的卡面 id:", missing)


if __name__ == "__main__":
    main()
