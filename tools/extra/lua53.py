"""Lua 5.3 字节码解析器（用于星落的 Base*.lua 配置表）

已支持：
  - 头部校验（\x1bLua / 0x53 / LUAC_DATA）
  - 递归解析所有 function prototype
  - 提取常量表（字符串 / 整数 / 浮点）与指令流
  - 按 OP_SETTABLE / OP_SETFIELD 重建「表字段赋值」序列（表构造器的常见形态）

用法：
  python lua53.py <file.lua> [--dump-consts] [--dump-fields]
"""

import struct
import sys

MAGIC = b"\x1bLua"
LUAC_DATA = b"\x19\x93\r\n\x1a\n"


class Reader:
    def __init__(self, b):
        self.b = b
        self.i = 0

    def u8(self):
        v = self.b[self.i]
        self.i += 1
        return v

    def u32(self):
        v = struct.unpack_from("<I", self.b, self.i)[0]
        self.i += 4
        return v

    def u64(self):
        v = struct.unpack_from("<Q", self.b, self.i)[0]
        self.i += 8
        return v

    def i64(self):
        v = struct.unpack_from("<q", self.b, self.i)[0]
        self.i += 8
        return v

    def f64(self):
        v = struct.unpack_from("<d", self.b, self.i)[0]
        self.i += 8
        return v

    def bytes(self):
        n = self.u8()
        v = self.b[self.i:self.i + n]
        self.i += n
        return v

    def string(self):
        n = self.u8()
        if n == 0:
            return ""
        if n == 0xFF:
            n = self.u64()
        v = self.b[self.i:self.i + n - 1]
        self.i += n
        return v.decode("utf-8", "replace")


class Proto:
    __slots__ = ("linedefined", "lastlinedefined", "numparams", "is_vararg", "maxstacksize",
                 "code", "k", "upvalues", "protos", "name")

    def __repr__(self):
        return f"<Proto {self.name or '?'} consts={len(self.k)} code={len(self.code)}>"


def load_number(r):
    """Lua 5.3 编码：高 4 位是类型标记"""
    b0 = r.b[r.i]
    if b0 == 0xFF:      # LUAC_NUM 常量，int64
        r.i += 1
        return r.i64()
    if b0 & 0x0F == 0x00:  # float
        r.i += 1
        return r.f64()
    # 整数：变长，最高位继续标志
    r.i += 1
    x = b0 & 0x7F
    shift = 7
    while b0 & 0x80:
        b0 = r.u8()
        x |= (b0 & 0x7F) << shift
        shift += 7
    if x & (1 << 63):
        x -= 1 << 64
    return x


def load_function(r, parent_name=None):
    p = Proto()
    p.name = parent_name
    p.linedefined = r.u32()
    p.lastlinedefined = r.u32()
    p.numparams = r.u8()
    p.is_vararg = r.u8()
    p.maxstacksize = r.u8()
    n = r.u32()
    p.code = [r.u32() for _ in range(n)]
    n = r.u32()
    p.k = []
    for _ in range(n):
        t = r.u8()
        if t == 0:      # nil
            p.k.append(None)
        elif t == 1:    # boolean
            p.k.append(bool(r.u8()))
        elif t == 3:    # number
            p.k.append(load_number(r))
        elif t == 4:    # short string
            p.k.append(r.string())
        elif t == 0x14:  # long string
            p.k.append(r.string())
        else:
            raise ValueError(f"未知常量类型 {t:#x} @{r.i}")
    n = r.u32()
    p.upvalues = []
    for _ in range(n):
        instack = r.u8()
        idx = r.u8()
        kind = r.u8()
        p.upvalues.append((instack, idx, kind))
    n = r.u32()
    p.protos = [load_function(r) for _ in range(n)]
    n = r.u32()
    for _ in range(n):
        r.u32()  # lineinfo
    n = r.u32()
    for _ in range(n):
        r.string()  # locvars
    n = r.u32()
    for _ in range(n):
        r.string()  # upvalue names
    return p


def load_chunk(path):
    b = open(path, "rb").read()
    r = Reader(b)
    assert b[:4] == MAGIC, "不是 Lua 字节码"
    r.i = 4
    version = r.u8()
    assert version == 0x53, f"不是 Lua 5.3（0x{version:02x}）"
    r.u8()      # format
    r.i += 6    # LUAC_DATA
    r.u8()      # sizeof(int)
    r.u8()      # sizeof(size_t)
    r.u8()      # sizeof(Instruction)
    r.u8()      # sizeof(lua_Integer)
    r.u8()      # sizeof(lua_Number)
    r.u64()     # LUAC_INT
    r.f64()     # LUAC_NUM
    main = load_function(r)
    return b, main


# ---------------- 指令解码 ----------------
OPNAMES = [
    "MOVE", "LOADK", "LOADKX", "LOADBOOL", "LOADNIL", "GETUPVAL", "GETTABUP", "GETTABLE",
    "SETTABUP", "SETUPVAL", "SETTABLE", "NEWTABLE", "SELF", "ADD", "SUB", "MUL", "MOD",
    "POW", "DIV", "IDIV", "BAND", "BOR", "BXOR", "SHL", "SHR", "UNM", "BNOT", "NOT",
    "LEN", "CONCAT", "JMP", "EQ", "LT", "LE", "TEST", "TESTSET", "CALL", "TAILCALL",
    "RETURN", "FORLOOP", "FORPREP", "TFORCALL", "TFORLOOP", "SETLIST", "CLOSURE", "VARARG",
    "EXTRAARG",
]


def decode(ins):
    op = ins & 0x3F
    a = (ins >> 6) & 0xFF
    b = (ins >> 14) & 0x1FF
    c = (ins >> 23) & 0x1FF
    bk = (ins >> 14) & 0x1FF
    return op, a, b, c, bk


def walk(proto):
    yield proto
    for p in proto.protos:
        yield from walk(p)


def dump_consts(main):
    out = []
    for p in walk(main):
        out.extend([k for k in p.k if isinstance(k, str)])
    return out


def dump_fields(main):
    """重建「字符串键 → 紧随其后的常量值」序列，用于还原配置表记录"""
    rows = []
    for p in walk(main):
        for ins in p.code:
            op, a, b, c, bk = decode(ins)
            if op == 10:   # SETTABLE: R(A)[RK(B)] = RK(C)
                key = p.k[b] if b & 0x100 else None
                val_i = c
                if val_i & 0x100:
                    vi = val_i & 0xFF
                    val = p.k[vi] if vi < len(p.k) else None
                else:
                    val = None
                if isinstance(key, str):
                    rows.append((key, val))
            elif op == 9:  # SETTABUP
                pass
    return rows


if __name__ == "__main__":
    path = sys.argv[1]
    b, main = load_chunk(path)
    print(f"文件 {path}  大小 {len(b)} 字节")
    if "--dump-consts" in sys.argv:
        for s in dump_consts(main):
            print(repr(s))
    if "--dump-fields" in sys.argv:
        for k, v in dump_fields(main):
            print(f"{k} = {v!r}")
    if len(sys.argv) == 2:
        print("prototype 数:", sum(1 for _ in walk(main)))
        print("常量示例:", dump_consts(main)[:20])
