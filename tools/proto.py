# 星落 protobuf 编解码（对 3,549 帧做过往返验证，全部一致）
# 用法：
#   from proto import dec, enc, get_path, set_path
#   d = dec(payload_bytes)            # {field_no: [int | bytes, ...]}
#   b = enc(d)                        # 字段按编号排序输出（不保留原始顺序）
#   set_path(payload, [(2,0),(2,0),(1,3),(3,0)], 999999999)   # 改第3条的第3个字段
# path 元素 = (field_no, index)，index 用于"同一个字段出现多次"的情况。


def rd(b, i):
    r = 0
    s = 0
    while True:
        x = b[i]
        i += 1
        r |= (x & 0x7F) << s
        s += 7
        if not x & 0x80:
            return r, i


def wr(v):
    o = bytearray()
    while True:
        x = v & 0x7F
        v >>= 7
        if v:
            o.append(x | 0x80)
        else:
            o.append(x)
            return bytes(o)


def dec(b):
    i = 0
    out = {}
    while i < len(b):
        k, i = rd(b, i)
        f = k >> 3
        wt = k & 7
        if wt == 0:
            v, i = rd(b, i)
        elif wt == 2:
            n, i = rd(b, i)
            v = b[i:i + n]
            i += n
        elif wt == 5:
            v = int.from_bytes(b[i:i + 4], "little")
            i += 4
        elif wt == 1:
            v = int.from_bytes(b[i:i + 8], "little")
            i += 8
        else:
            return out
        out.setdefault(f, []).append(v)
    return out


def enc(d):
    o = bytearray()
    for f in sorted(d):
        for v in d[f]:
            if isinstance(v, int):
                o += wr(f << 3) + wr(v)
            else:
                o += wr(f << 3 | 2) + wr(len(v)) + v
    return bytes(o)


def get_path(blob, path):
    """path = [(field, idx), ...]；返回叶子值，找不到返回 None"""
    cur = blob
    for f, idx in path:
        d = dec(cur)
        if f not in d or idx >= len(d[f]):
            return None
        cur = d[f][idx]
        if isinstance(cur, int):
            return cur
    return cur


def _set(blob, path, value):
    f, idx = path[0]
    d = dec(blob)
    if f not in d or idx >= len(d[f]):
        return blob, False
    if len(path) == 1:
        d[f][idx] = value
        return enc(d), True
    inner = d[f][idx]
    if isinstance(inner, int):
        return blob, False
    new_inner, ok = _set(inner, path[1:], value)
    if not ok:
        return blob, False
    d[f][idx] = new_inner
    return enc(d), True


def set_path(blob, path, value):
    return _set(blob, path, value)


def find_item_entry(wrap_blob, item_id):
    """在 101106 的 2.2 包裹里找到 item_id 对应的 entry 索引（entry 结构 {..,4:item_id}）"""
    d = dec(wrap_blob)
    for i, e in enumerate(d.get(1, [])):
        if isinstance(e, int):
            continue
        sub = dec(e)
        if sub.get(4, [None])[0] == item_id:
            return i, sub
    return None, None
