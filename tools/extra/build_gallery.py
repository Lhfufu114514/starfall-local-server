# -*- coding: utf-8 -*-
import os, html
root = r"<PROJECT>"
sets = [("卡面渲染", "卡面立绘（cardspine）"), ("立绘渲染", "战斗 Q 版立绘（battlespine）"), ("其他渲染", "CG / 活动封面 / 对话头像 / NPC / 主界面背景")]
out = []
out.append('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">')
out.append('<title>星落 角色立绘总览</title><style>')
out.append('body{background:#171a20;color:#dfe6f0;font-family:"Segoe UI",system-ui,sans-serif;margin:0;padding:24px}')
out.append('h1{font-size:20px;margin:0 0 6px}h2{font-size:15px;margin:32px 0 12px;color:#9fb3cc;border-left:3px solid #4f8cff;padding-left:10px}')
out.append('.sub{color:#7d8ea6;font-size:12px;margin-bottom:18px}')
out.append('.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:14px}')
out.append('.card{background:#1e232b;border:1px solid #2a3140;border-radius:10px;overflow:hidden}')
out.append('.card img{display:block;width:100%;height:230px;object-fit:contain;background:linear-gradient(180deg,#232a34,#1a1f27)}')
out.append('.nm{padding:7px 9px;font-size:11px;color:#90a2ba;word-break:break-all}')
out.append('</style></head><body><h1>星落 · 角色立绘总览</h1>')
total = 0
for d, title in sets:
    p = os.path.join(root, d)
    if not os.path.isdir(p):
        continue
    files = sorted(f for f in os.listdir(p) if f.lower().endswith(".png"))
    total += len(files)
    out.append(f'<h2>{html.escape(title)}<span class="sub"> — {len(files)} 张</span></h2><div class="grid">')
    for f in files:
        out.append(f'<div class="card"><a href="{d}/{f}" target="_blank"><img loading="lazy" src="{d}/{f}" alt="{f}"></a><div class="nm">{f[:-4]}</div></div>')
    out.append('</div>')
out.append(f'<p class="sub" style="margin-top:28px">共 {total} 张 · 由 spine-canvas 4.0.31 从 .skel/.atlas + 图集离屏渲染</p></body></html>')
html_path = os.path.join(root, "渲染总览.html")
with open(html_path, "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print("wrote", html_path, os.path.getsize(html_path), "bytes, images:", total)
