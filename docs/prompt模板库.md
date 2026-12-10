# Prompt 模板库 v1

> 不同成员用不同模型（千问/GPT/GLM/DS）。**输出格式必须一致，否则产物无法合并。**
> 用法：把 `{...}` 换成实际内容，整段发给你的模型；回复必须是模板要求的格式。

---

## 模板 A：协议补抓/解析（协议组）

```
你是逆向工程助手。任务：从给定的 TCP 抓包文件里，找出命令 {CMD_REQ} 的请求与命令 {CMD_RSP} 的应答。

环境与已知事实：
- 帧格式：[u32 BE 长度][u32 BE 命令号][protobuf 消息]
- 业务消息外还有一层信封：{1:{1:命令号,3:序号}, 2:消息体}
- 抓包工具：本仓库 _work/tools/pbcap.py（已内置 SLL2 解析与 protobuf 递归解码）

输入：{PCAP_PATH}

输出（严格按此结构，不要多余解释）：
1. 命令对：req={CMD_REQ} rsp={CMD_RSP}
2. 帧列表：时间 / 方向 / 字节数 / 十六进制（不超过 200 字符的截断可接受）
3. 字段树：逐层列出 field 号 → 值（字符串直接给原文，bytes 给 hex）
4. 不确定项：明确列出「无法判断含义」的字段

禁止：推测没抓到的字段含义；把 NTF 当成 RSP。
```

---

## 模板 B：服务端 handler 实现（服务端组）

```
你是服务端开发。任务：为命令 {CMD} 实现最小可应答 handler。

已知：
- 帧格式与信封层见 docs/PROTOCOL.md
- 消息定义见 proto/starfall.proto（message {MSG_NAME}）
- 真实应答样本：captures/{SAMPLE_DIR}/

要求：
1. 用 Python 实现 handler，函数签名 `def {CMD}(env, msg, ctx) -> bytes`
2. 只填真实样本里出现过的字段；样本没有的字段留 TODO 注释
3. 序号等回写字段统一由框架改写，handler 内不要自己拼信封
4. 附一个最小单元测试：给定输入 hex，断言输出字段树

输出：代码 + 单元测试 + 一句话说明「哪些字段是猜的」。
```

---

## 模板 C：资源提取/整理（资源组）

```
你是资源工程助手。任务：从 {BUNDLE_PATH} 提取 {TARGET_TYPE}（texture/spine/audio/text）。

工具链：UnityPy 1.25.4；xasset 包有 32 字节自定义头，需先 data[32:] 再 UnityPy.load；
若报 UnityCN 加密，先 UnityPy.set_assetbundle_decrypt_key(b"...").

输出：
1. 提取清单：文件名 / 尺寸 / 类型 / 落在 artifacts/assets 的路径
2. 失败项：路径 + 报错原文
3. 命名严格遵循 docs/产物命名规范.md

禁止：把整个 bundle 复制进 git；产出超过 5 MB 改走发布包。
```

---

## 模板 D：文档/台账整理（文档组）

```
你是技术文档整理助手。任务：把 {SOURCE} 整理成 {TARGET_DOC}。

要求：
1. 只保留可验证的事实，每条事实后面用括号标注来源（文件名/issue 号/抓包帧）
2. 结论与依据分开写；不确定的写「待验证」，不要写成结论
3. 输出 Markdown，二三级标题不超过 4 层，表格优先于长段落

输出结构：
## 结论
## 依据
## 待验证
## 变更记录（日期 + 改了什么）
```
