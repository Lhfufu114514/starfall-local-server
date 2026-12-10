import json
import os
import base64

base = r"<PROJECT>"
cat = json.load(open(os.path.join(base, "rpc_catalog.json"), encoding="utf-8"))


def brief(t, maxitems=4, strlen=110, depth=0):
    if depth > 6:
        return "..."
    if not isinstance(t, dict):
        return repr(t)[:strlen]
    parts = []
    for k in sorted([x for x in t if x != "hex"], key=lambda x: int(x)):
        for v in t[k][:maxitems]:
            if isinstance(v, dict):
                parts.append(str(k) + ":{" + brief(v, maxitems, strlen, depth + 1) + "}")
            else:
                parts.append(str(k) + ":" + repr(v)[:strlen])
    if "hex" in t:
        parts.append("hex=" + str(len(t["hex"]) // 2) + "B")
    return " ".join(parts)


def walk(t, path="", out=None):
    out = [] if out is None else out
    if isinstance(t, dict):
        for k, vs in t.items():
            for v in vs:
                if isinstance(v, dict):
                    walk(v, path + "." + str(k), out)
                elif isinstance(v, str) and v.startswith("eyJ"):
                    out.append((path + "." + str(k), v))
    return out


CMDS = ["1002", "1116", "101002", "101105", "101106", "101107", "101114",
        "101119", "101120", "101123", "101133", "101301", "1120", "1501",
        "1133", "10001", "10801"]

for cmd in CMDS:
    e = cat.get(cmd)
    if not e:
        continue
    print("=" * 90)
    print("cmd %s count=%d dirs=%s lens=%s" % (cmd, e["count"], ",".join(e["dirs"]), e["lens"]))
    for s in e["samples"][:1]:
        print("  [%s len=%d]" % (s["dir"], s["len"]))
        print("   " + brief(s["tree"])[:900])
        for p, j in walk(s["tree"]):
            try:
                body = j.split(".")[1]
                body += "=" * (-len(body) % 4)
                print("    JWT@" + p + ": " + base64.urlsafe_b64decode(body).decode("utf-8", "replace"))
            except Exception as ex:
                print("    JWT decode fail: " + str(ex))
