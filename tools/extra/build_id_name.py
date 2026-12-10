"""从 spine .skel 里嵌的中文（美术同学留的命名）还原 角色id -> 中文名

原理：星落的 skel 里保留了美术侧的中文命名（如 cardspine_10098_1.skel 里有「列蒂西雅」「立绘」），
按文件名里的数字拿到角色 id，再清洗掉「立绘/小人/新项目/皮肤/表情…」这类非名字词。
"""
import json
import os
import re
import collections

TEXT_ROOT = r"<PROJECT>"
OUT_DIR = r"<EXPORT>"

CJK = re.compile(rb"(?:[\xe4-\xe9][\x80-\xbf]{2}){1,10}")
NAME_RE = re.compile(r"^[\u4e00-\u9fa5A-Za-z][\u4e00-\u9fa5A-Za-z0-9·]{1,11}$")
FILE_RE = re.compile(r"^(cardspine|battlespine|npcspine|dialoghead|maincs)_(\w+)")
# 只认角色类 spine，且 id 长度要合理（角色 5 位、NPC 8 位）
KIND_ID = {"cardspine": 5, "battlespine": 5, "npcspine": 8, "dialoghead": 8, "maincs": 5}

NOISE = {
    "立绘", "小人", "新项目", "新建文件夹", "皮肤", "表情", "剧情", "卡面", "动作", "待机",
    "战斗", "怪物", "场景", "界面", "特效", "默认", "新", "测试", "临时", "副本", "素材",
    "动画", "背景", "头像", "半身", "全身", "默认皮肤", "普通", "修改", "调整", "新版",
    "不知道", "待定", "未命名", "无", "空", "备用", "废弃", "已完成", "完成", "草稿",
    "活动封面", "活动", "封面", "图层", "裙摆", "手臂", "躯干", "头发", "眼睛", "其他资源",
    "活动背景", "期活动封面", "罗亚活动封面", "身体", "脸部", "嘴", "眉毛", "腿", "脚",
    "衣服", "武器", "披风", "尾巴", "耳朵", "角", "翅膀", "坐骑", "宠物", "道具",
}
SUFFIXES = ["皮肤", "立绘", "小人", "卡面", "表情", "动作", "待机", "战斗", "头像", "半身", "全身",
            "剧情", "新项目", "新建文件夹", "活动封面", "封面", "图层"]

# 名字里不该出现的词（美术工序/来源备注）
BAD_CONTAINS = ["外包", "项目", "工作", "拆分", "制作", "导入", "提交", "工程", "版本", "抽卡",
                "重置", "阶段", "二进制", "角标", "通行证", "未上传", "男主", "女主", "主角",
                "文件夹", "资源", "其他", "其它", "美术", "设计", "策划", "程序", "测试"]


def clean(tok):
    t = tok.strip()
    for s in SUFFIXES:
        if t.endswith(s) and len(t) > len(s) + 1:
            t = t[: -len(s)]
    return t


def main():
    by_id = collections.defaultdict(collections.Counter)
    scan = 0
    for root, dirs, files in os.walk(TEXT_ROOT):
        for f in files:
            if not f.endswith(".skel"):
                continue
            m = FILE_RE.match(f)
            if not m:
                continue
            kind, ident = m.group(1), m.group(2)
            need = KIND_ID.get(kind)
            if not need:
                continue
            # 只保留纯数字 id（cardspine_10098_1 -> 10098）
            mm = re.match(r"^(\d{%d})(?:\D|$)" % need, ident)
            if not mm:
                continue
            cid = mm.group(1)
            scan += 1
            try:
                data = open(os.path.join(root, f), "rb").read()
            except Exception:
                continue
            for mm2 in CJK.finditer(data):
                try:
                    tok = mm2.group().decode("utf-8")
                except Exception:
                    continue
                if tok in NOISE:
                    continue
                t = clean(tok)
                if not t or t in NOISE or not NAME_RE.match(t):
                    continue
                if len(t) < 2:
                    continue
                by_id[cid][t] += 1

    rows = []
    ambiguous = []
    for cid, counter in sorted(by_id.items()):
        # 先过滤掉工序词，剩下的再按票数取
        good = [(k, v) for k, v in counter.items() if not any(b in k for b in BAD_CONTAINS)]
        pool = good if good else list(counter.items())
        pool.sort(key=lambda kv: (-kv[1], len(kv[0])))
        top = pool[:4]
        name = top[0][0]
        if len(top) > 1 and top[1][1] == top[0][1] and len(top[1][0]) <= len(name):
            name = top[1][0]
            top = [top[1], top[0]] + top[2:]
        if len(top) > 1 and top[1][1] == top[0][1]:
            ambiguous.append((cid, [x[0] for x in top[:3]]))
        rows.append({"id": cid, "name": name, "variants": [x[0] for x in top],
                     "votes": top[0][1], "clean": bool(good)})

    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump(rows, open(os.path.join(OUT_DIR, "角色id对照表.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    with open(os.path.join(OUT_DIR, "角色id对照表.csv"), "w", encoding="utf-8-sig", newline="") as f:
        f.write("角色id,名称,其他候选,证据数\n")
        for r in rows:
            f.write("%s,%s,%s,%d\n" % (r["id"], r["name"], "|".join(r["variants"][1:]), r["votes"]))

    with open(os.path.join(OUT_DIR, "角色id对照表.md"), "w", encoding="utf-8") as f:
        f.write("# 星落 角色 id ↔ 中文名 对照表\n\n")
        f.write("> 来源：spine `.skel` 文件里保留的美术命名（`cardspine_10098_1.skel` 内含「列蒂西雅」），\n")
        f.write("> 按文件名数字取 id，清洗「立绘/小人/皮肤/表情…」等非名字词后取众数。\n")
        f.write("> 生成脚本：`D:\\星落抢救计划\\_work\\tools\\build_id_name.py`\n\n")
        f.write("共 **%d** 个角色 id 有名字。\n\n" % len(rows))
        f.write("| 角色 id | 名称 | 其他候选（同名变体/皮肤） |\n|---|---|---|\n")
        for r in rows:
            others = "、".join(r["variants"][1:]) if len(r["variants"]) > 1 else ""
            f.write("| %s | %s | %s |\n" % (r["id"], r["name"], others))

    print("扫描 skel: %d, 得到 id: %d, 有歧义: %d" % (scan, len(rows), len(ambiguous)))
    print("写入:", OUT_DIR)
    for r in rows[:20]:
        print("  %s = %s %s" % (r["id"], r["name"], r["variants"][1:] or ""))


if __name__ == "__main__":
    main()
