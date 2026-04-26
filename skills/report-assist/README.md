# report-assist

基于历史样例 few-shot 生成日报 / 周报 / 月报，并按需通过 SMTP 发送邮件。核心理念：**让 AI 学着你过去写的报告风格继续写，不强加模板**。

## 它能做什么

- 在你说"写日报 / 写周报 / 写月报"时，自动从工作目录的样例里学结构和风格
- 周报会扫本周日报作为素材；月报会扫本月周报作为素材
- xlsx 附件自动转 markdown 喂给模型作为数据上下文
- 如果样例目录有 .pptx 模板，可以克隆模板并替换文本生成 PPT
- 报告生成和邮件发送**严格解耦**——写完只落盘不发邮件，发邮件需要你显式触发

## 触发方式

**自然语言**：

- 「写日报」「写周报」「写本月月报」「帮我写报告」
- 「发本周周报」「把昨天日报发了」

**Slash command**：

- `/daily` `/weekly` `/monthly`
- `/send-report [type] [时段]`

## 首次使用

1. **依赖**：需要 Python 3 + `openpyxl` / `python-pptx` / `PyYAML` 三个包。

   **不用手动装**——skill 第一次跑时会自检，发现缺包会询问你是否安装，你确认后它自己执行 `pip install`。如果你偏好提前装：

   ```bash
   python3 -m pip install --user openpyxl python-pptx PyYAML
   ```

   没 Python 或拒绝装依赖也能用，但只能写 markdown，xlsx 解析 / PPT 生成 / 发邮件都不可用。

2. **建工作目录**：第一次说"写日报"时，skill 会问你是否在当前目录创建 `reports/` 工作区。同意后会引导你填邮箱（如果用 Gmail / QQ / 163 等常见邮箱后缀，SMTP 配置会自动推断）。

3. **放样例**（可选但强烈推荐）：把过去手写的**一份**报告丢到对应 `templates/<type>/` 目录里就够了，skill 会从中学结构和章节风格。多份样例 skill 也能处理，但参照对象太多反而容易写出"四不像"——一份典型样例最稳。没样例也能跑，会问你口头描述结构或退化到通用模板。

   **邮件样例**：直接从邮箱客户端把过去发过的报告邮件**导出**（Outlook 拖出 `.eml`、Mac Mail "存储为... → 纯文本"、Gmail "显示原始邮件" 后拷贝），放到 `templates/emails/<type>/` 下。skill 要求的最简格式只有两行 + 正文：

   ```
   Subject: 周报 - 2026 第 15 周

   Hi 老板，

   本周完成了 X、Y、Z，详见附件。

   Best,
   Tester
   ```

   导出的邮件如果有完整邮件头（From / To / Date 等），保留 Subject 和正文、其他可删可不删——skill 只关心首行 `Subject:` + 空行 + 正文。详见 [`references/email-format.md`](references/email-format.md)。

## 工作目录结构

```
reports/
├── .report-config.json          # SMTP + 收件人配置（gitignore 掉，含密码）
├── .report-style-cache.md       # 自动学到的样例风格缓存
├── preferences.md               # 你的写作偏好清单（可手编辑，应提交 git）
├── templates/                   # 你提供的样例（报告 + 邮件），skill 会 few-shot 学
│   ├── daily/                   # 一份日报样例
│   ├── weekly/                  # 一份周报样例（可附 .pptx 模板）
│   ├── monthly/
│   └── emails/
│       ├── daily/               # 日报邮件样例
│       ├── weekly/              # 周报邮件样例
│       └── monthly/
├── daily/YYYY/MM/YYYY-MM-DD.md
├── weekly/YYYY/YYYY-WNN/
│   ├── report.md
│   └── attachments/             # 本周辅助资料（详见下一节）
└── monthly/YYYY/YYYY-MM.md
```

## 辅助资料 / 附件

写报告时如果手头有跟本周相关的素材——数据表、截图、参考文档、会议纪要——把它们丢到 `weekly/YYYY/YYYY-WNN/attachments/` 目录里，skill 会自动扫描并按类型使用：

| 类型 | skill 怎么用 |
|---|---|
| `.xlsx` | 自动转 markdown 喂给模型作为**数据上下文**，生成报告时可引用具体数字 |
| 图片（`.png` / `.jpg` 等） | 列入"附件清单"。**走发邮件流程时会作为邮件附件一并发送** |
| 其他文件（`.pdf` / `.docx` / `.md` / `.txt` 等） | 同上，仅作为邮件附件——**当前版本不会提取文字内容作为上下文**。需要让 skill 参考其内容的话，自己复制相关段落贴到对话里 |

**目录不需要预先建**——skill 没找到就直接跳过这步。需要时自己 `mkdir` 即可。

**日报 / 月报怎么办？** 日报一般是当天速记，需要数据直接在对话里贴；月报目前没固定附件目录约定，把素材塞到对应周的 `attachments/` 里、或者直接对话给 skill 看都行。

## 典型流程示例

**写日报**：

```
你：写日报，今天做了 A、B、C
skill：（学样例 → 检查是否有缺章节 → 询问明日计划 → dry-run 预览给你看）
你：Y
skill：已写到 reports/daily/2026/04/2026-04-26.md
```

注意：写完不会自动发邮件。要发的话——

```
你：把今天日报发了
skill：（找文件 → 检查邮件配置开关 → 学邮件样例 → 组装预览 → 你确认 → 发送）
```

**写周报**：

```
你：写本周周报
skill：（拿本周日报 → 扫附件目录的 xlsx 转 markdown → 学样例 → 询问下周计划 → dry-run）
```

> ⚠️ 周报的"下周计划"**永远会现场问你**，不会从日报里推断——日报只记录已发生的事，没有未来计划。

## 写作偏好系统

`reports/preferences.md` 是个手写偏好清单，比如：

```markdown
## 通用
- 标题保持 10 字以内
- 不用感叹号

## 日报
- 不写具体时间，只写做了什么
```

每次生成报告前 skill 会读这份文件，把对应分类的 bullet 拼进生成上下文。你也可以在对话中说"以后日报都不要写时间"——skill 检测到"以后都"这种"未来意图"信号词时，会问要不要存进 preferences.md。**只有你明确表达未来意图时才会问保存**，避免一次性吐槽变成永久规则。

## 副作用守门

凡是写文件 / 发邮件 / 装依赖的操作都需要你显式确认。只读操作（扫目录、解析 xlsx、读 pptx 结构、显示预览）不需要。

## 配置说明

完整配置字段见 [`references/config-schema.md`](references/config-schema.md)。
邮件样例约定见 [`references/email-format.md`](references/email-format.md)。

## 完整流程细节

LLM 视角的完整执行步骤、API cheatsheet、跨平台启动 bootstrap 等内容见 [`SKILL.md`](SKILL.md)。
