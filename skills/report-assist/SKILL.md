---
name: report-assist
description: 帮助用户基于历史样例 few-shot 生成日报/周报/月报，并通过 SMTP 发送邮件。触发场景：用户说"写日报/周报/月报"、"生成报告"、"发周报"等，或显式使用 /daily /weekly /monthly /send-report 之一。
---

# Report Assist

基于工作目录下 `reports/` 的样例 + 日报素材，生成报告并发邮件。核心理念：**few-shot 学样例 + 工作目录闭环**。

## 何时触发

- 用户自然语言：「写日报」「写周报」「写本月月报」「发本周周报」「帮我写报告」等
- Slash command：`/daily`、`/weekly`、`/monthly`、`/send-report`

## 首次使用（跨平台自检）

skill 可能运行在不同 Agent（Claude Code / CodeBuddy / Cursor / 等）+ 不同 OS（macOS / Linux / Windows）+ 不同 Python 可用性组合下。**每个 session 第一次调脚本前**，按 `references/runtime-bootstrap.md` 做四步自检：

1. 探测 Python 命令 `<PY>`（`python3` / `python` / `py`，第一个成功的）
2. 确认 SKILL_DIR（SKILL.md 所在目录；Agent 通常会告知）
3. 验证依赖 `<PY> -c "import openpyxl, pptx, yaml"`；缺的问用户是否 pip install
4. 无 Python 或装依赖失败 → 走降级模式（只写 markdown，不做 xlsx/pptx/邮件）

详情与具体命令见 `references/runtime-bootstrap.md`。**SKILL_DIR 一旦确定，在整个 session 内复用。**

## 工作目录定位

1. 检查当前目录是否有 `reports/` 子文件夹
2. 没有 → 向上查找最近的 `reports/`
3. 都没有 → 询问用户："在当前目录 `<cwd>` 创建 `reports/` 工作区？(Y/n)"

## 偏好记录与读取

`reports/preferences.md` 是用户的报告写作偏好清单（可视化、可手编辑、应该提交到 git）。
内容是若干段 markdown bullet，形如：

```markdown
# 报告写作偏好

skill 每次生成报告/邮件前读取此文件作为额外指令。可手动编辑。

## 通用
- 标题保持 10 字以内
- 不用感叹号

## 日报
- 不写具体时间，只写做了什么

## 周报
- 章节按重要性排序而非时间

## 月报

## 邮件
- 称呼用"Hi xx"不用"Dear xx"
```

### 何时读取

**每次** daily / weekly / monthly / 发邮件 流程开始时，**第一件事**就是读 `reports/preferences.md`（不存在 → 跳过；这一步只读、无需用户确认）。把"通用"段 + 当前 type 段的所有 bullet 作为额外指令拼进生成上下文，整个本次流程都要遵守这些偏好。

### 何时记录

**只在用户明确表达"未来都这样做"语气**时考虑保存。信号词："以后都"、"我习惯"、"不要……"、"永远"、"请记住"、"下次也这样"、"每次都"。

捕捉到这种信号 → 在当前流程**收尾前**插一步询问：

> "我注意到你提到一个偏好：「<原话或概括>」。要保存到 preferences.md 吗？  
> Y → 选分类 (通用/日报/周报/月报/邮件)，追加到对应段  
> N → 本次按偏好走，但不持久化"

- Y → 读 preferences.md（不存在则新建标准骨架），找到对应 `## <分类>` 段，**追加**一行 `- <偏好原话或概括>` ；段不存在就先 `## <分类>` 建段；写完显示新增的那一行让用户确认
- N → 跳过，不留痕

**绝不**在用户没明确"未来"意图时就保存——避免一次性吐槽变成永久规则。

### 偏好与样例风格的边界

- `templates/<type>/sample.md` + `.report-style-cache.md`：**结构性**风格——章节有哪些、用什么标题层级、bullet 还是段落。从样例自动学。
- `preferences.md`：**叙事性**偏好——用词、口气、长度、排序、不写啥。靠用户对话累积。

两者都要遵守，冲突时偏好优先（用户口头说的更新）。

## 核心流程

### 写日报（`/daily` 或 "写日报"）

1. **配置检查**：调 `python3 scripts/config.py` 验证 `.report-config.json` 是否存在；不存在 → 走"首次引导"
2. **检查当天日报**：`daily/YYYY/MM/YYYY-MM-DD.md` 是否已存在；存在 → 询问 `(1) 追加 (2) 重写 (3) 看一下`
3. **学样例**（优先用缓存）：
   - 调 `style_cache.is_cache_valid(reports_dir, "daily", samples_dir)`
   - 缓存有效 → 用缓存里的 `## 日报结构` 段
   - 缓存无效 → 调 `scan_reports.scan_samples(reports_dir, "daily")` → 读样例 → 分析章节结构 → 调 `style_cache.save_cache(...)` 写回
   - 无样例 → 询问用户提供 → 拒绝则询问口头描述结构 → 也拒绝则用通用结构（章节：今日完成 / 明日计划）
4. **采集内容**：用户输入"今天做了 X、Y、Z"，自由风格
5. **逐章节检查空缺**：缺哪章追问哪章（"明日计划是？(回车跳过)"）
6. **dry-run 预览**：组装好报告 → 完整展示 → 询问 `(Y/edit/n)`
   - Y → 写到 `daily/YYYY/MM/YYYY-MM-DD.md`
   - edit → 用户说改哪里 → 修改后再次预览
   - n → 取消
7. **完成**：告知文件路径。**邮件不在本流程发送**，需要发时单独说「发今天日报」或用 `/send-report daily`。

### 写周报（`/weekly` 或 "写周报"）

1. 调 `scan_reports.current_iso_week()` 拿本周日期范围 + 标签（如 `2026-W17`）
2. 已存在 `weekly/YYYY/YYYY-WNN/report.md` → 询问 `(1) 追加 (2) 重写 (3) 看一下`
3. 调 `scan_reports.scan_daily_in_range(...)` 拿本周日报清单
   - 一份没有 → 询问"无日报，要直接对话采集吗？"
4. 调 `scan_reports.scan_attachments(weekly/YYYY/YYYY-WNN/attachments/)` 检查素材
   - 每个 .xlsx → 调 `xlsx_to_md.xlsx_to_markdown(p)` 转 markdown 作为上下文
   - 图片 / 其他 → 列入"附件清单"
5. 走"学样例"流程（同日报）→ 分析周报章节结构
6. **采集**：日报里的**所有内容都归本周**——不管字面写的是"今日完成"、"今日计划"、"明日计划"、还是别的什么，全部聚到周报的"本周完成 / 本周工作"等章节里。**绝不**从日报里任何部分推断下周内容。
7. **下周工作计划必须现场问用户**——这是周报独立章节，日报里**没有**这种信息（日报只记录已发生或当天意图的工作）。在 dry-run 预览前明确询问："下周计划做什么？(列要点即可，回车跳过则该段标注'待定')"
8. **dry-run 预览** → 用户确认 → 写 `weekly/YYYY/YYYY-WNN/report.md`
9. **如样例有 .pptx**：走"PPT 生成"流程
10. **完成**：告知文件路径（含 .pptx 路径，如有）。**邮件不在本流程发送**，需要发时单独说「发本周周报」或用 `/send-report weekly`。

### 写月报（`/monthly` 或 "写月报"）

跟周报基本一样，但素材从 `weekly/YYYY/2026-W*/report.md` 取（用 `scan_reports.scan_weekly_in_month(year, month)`）。同样以「告知文件路径、不发邮件」收尾，发邮件需用户显式触发。

### 报告生成与发邮件解耦

**绝不**在报告生成流程里自动追问/直接走发邮件分支。理由：用户希望写完后**自己再读一遍 / 改一改 / 隔一段时间**再发，避免一气呵成的失误。

报告生成只负责落盘 md/ppt 并提示文件路径，邮件分支只在以下情况进入：
- 用户显式说"发 X 报告"、"发今天日报"、"把上周周报发了"
- 用户用 slash command `/send-report [type] [当天/本周/上周/...]`

### PPT 生成（克隆 + 替换）

1. 调 `read_pptx.read_pptx_structure(sample.pptx)` 获取样例结构（图表/表格/图片清单）
2. **构造文本替换前必须先看清段落类型**：对每个要修改的 text_frame，先调
   `read_pptx.inspect_textframe_types(sample, slide_index, shape_name)`，把结果中的
   types（heading/bullet/numbered/empty/nobullet/plain）告知用户，并构造
   `texts: [{slide_index, shape_name?, paragraphs: [{type, text}, ...]}]` 的
   replacements 数组——**不要**把多段内容塞进一个 new_text 字符串（会丢段落格式）。
   只有"整段就一句话、改个标题"这种简单场景才用旧的 {match, new_text} 写法。

   **已知限制：** 模板段按"同 type 内首次出现的段落"为准。如果源 textframe 里有两种
   不同样式的 heading（例如配色不同的两种粗体段），生成结果会全部沿用第一段的样式。
   如需区分，目前只能让用户手工调样例 pptx 把次要样式段落删掉，或在替换后人工修。
3. 把图表清单 + xlsx 解析结果展示给用户："图表1 ← sales.xlsx [日期, 销售额]，确认映射？(Y/edit/skip)"
4. 用户确认后，构造 `replacements` 字典，调 `write_pptx.clone_and_replace(sample, output, replacements)`
5. **PPT 不二次预览**——已在 md dry-run 时确认过整体内容；用户嫌不满意可单独喊"重新生成 PPT"

### 发邮件（`/send-report` 或 "发本周周报"）

**只有用户显式触发才进这里**——报告生成流程不会自动跳到这里。

1. 解析"发什么"：自然语言识别 type + 时段（"本周"=本 ISO 周，"昨天"= today - 1）→ 定位文件
2. 找不到 → 询问"未找到 xxx，要先生成吗？"
3. 调 `config.load_config(reports_dir)` 拿 SMTP + 收件人配置
4. **检查 `recipients[<type>].send_email` 开关**：
   - 缺失 → 询问"你想以 `<type>` 类型发邮件吗？(Y/n)"，并把答案写回 `config.save_config(...)`；如果用户答 Y 但 `to` 为空，再收一次 to/cc
   - `false` → 提示"配置里 `<type>` 标记为不走邮件分支。仍要继续吗？(Y/n)"；Y 走下去，N 终止
   - `true` → 直接继续
5. 学邮件样例（cache key 是 `emails_<type>`）
6. Claude 组装邮件（subject/body/附件清单）
7. **强制预览**——展示完整 To/Cc/Subject/正文/附件 → 询问 `(Y/n/edit)`
8. Y → 调 `send_email.send_email(config, to, cc, subject, body, attachments, dry_run=False)`
9. 成功 → 显示发送结果 + 在报告目录写 `.sent.json` 记录

### 首次配置引导

`.report-config.json` 不存在时：
1. 询问 "在 `<cwd>/reports/` 创建工作区？(Y/n)"
2. 询问邮箱用户名 → 调 `config.infer_smtp(email)` 推断 SMTP
   - 推断成功 → 展示给用户："smtp.gmail.com:465 SSL，正确吗？(Y/n/edit)"
   - 推断失败（unknown 后缀）→ 询问用户手填 host/port/use_ssl
3. 询问密码（提示用 App Password）
4. 按 type 询问：先问"`<type>` 报告要发邮件吗？(Y/n)"
   - Y → 收 to/cc，写 `{"send_email": true, "to": [...], "cc": [...]}`
   - N → 写 `{"send_email": false, "to": [], "cc": []}`，不收件人
   - 跳过 → 整段缺失，等首次写报告时再补（见上文 [邮件开关检查](#邮件开关检查)）
5. 调 `config.save_config(reports_dir, config)`
6. 调 `config.ensure_gitignore(reports_dir, [".report-config.json"])`

## 副作用守门

凡是写文件 / 发邮件 / 安装依赖的操作必须用户显式确认。仅以下是只读，无需确认：
- 扫目录、读样例、解析 xlsx、读 pptx 结构、计算日期范围、显示预览

## Python 脚本调用约定（跨平台统一）

**只用一种姿势：Write 工具写 Python 文件 + `<PY>` 执行**。不用 heredoc、不用 `-c "..."`、不依赖 shell env var——这些在 Mac/Linux/Windows 上行为各异。

⚠️ **两条强约束**（详见 `references/runtime-bootstrap.md`）：

1. **禁止硬编码路径** —— 别写 `~/.claude/skills/report-assist` 或 `C:\Users\xxx\...` 这种字面值。用 Step 2 里你**自己确定**的 SKILL_DIR 值。
2. **scripts 是 module 不是 CLI** —— 别写 `python3 <SKILL_DIR>/scripts/send_email.py`，必须 `sys.path.insert(0, ...)` 后 `from scripts.x import y`。

### 流程

1. 用 Write 工具写脚本到临时路径：
   - Mac/Linux: `/tmp/ra_<任务>.py`
   - Windows: `%TEMP%\ra_<任务>.py`（不确定时 `<PY> -c "import tempfile; print(tempfile.gettempdir())"` 问一下）
   
   脚本头固定：
   ```python
   import sys, os
   sys.path.insert(0, r"<SKILL_DIR>")       # raw string 防 Windows 反斜杠
   os.chdir(r"<用户 reports 父目录>")         # 让 Path('reports') 相对路径生效
   
   from scripts.scan_reports import current_iso_week
   start, end, label = current_iso_week()   # 返回形状见下方 API 速查
   print(label)
   ```

2. 执行：
   ```bash
   # Mac/Linux/Git Bash
   <PY> /tmp/ra_task.py
   
   # Windows cmd
   <PY> "%TEMP%\ra_task.py"
   
   # Windows PowerShell
   & <PY> "$env:TEMP\ra_task.py"
   ```

### 为什么不用 `-c` / heredoc / PYTHONPATH=

Write 工具写的是**文件内容**，不经 shell 解析，所以：
- markdown 的 `**` 不会被当 glob 元字符（zsh 会）
- 多行代码无需转义引号
- 路径分隔符由 Python 的 `pathlib` 跨平台处理
- 不用管 cmd / PowerShell / bash 的 env var 语法差异

见 `references/runtime-bootstrap.md` 有各 shell 的具体踩坑对比表。

### 一个例外：纯"无内容"的快速调用

**完全不含** markdown / 用户字符串 / ` * ` / ` ? ` / 反引号 / `$(...)` 时，可以 `-c` 一句搞定：

```bash
<PY> -c "import sys; sys.path.insert(0, r'<SKILL_DIR>'); from scripts.scan_reports import current_iso_week; print(current_iso_week())"
```

这种仅作**信息查询**（如打印日期范围、看 config）用，不碰任何用户内容。

## 脚本 API 速查（调脚本前先看一眼返回形状）

**真实踩坑：** 不要凭印象写 `result["label"]`——很多函数返回的是 tuple 不是 dict，
直接 `TypeError: tuple indices must be integers or slices, not str`。下面是每个公开
函数的签名和返回形状，照着用。

### `scripts.config`
| 函数 | 返回 | 用法 |
|---|---|---|
| `infer_smtp(email: str)` | `dict \| None` | `cfg = infer_smtp("a@gmail.com"); cfg["host"]`（可能 None） |
| `load_config(reports_dir: Path)` | `dict` | `cfg = load_config(Path("reports")); cfg["smtp"]["host"]` |
| `save_config(reports_dir, config)` | `None` | 仅写文件 |
| `ensure_gitignore(reports_dir, entries)` | `None` | 仅改 .gitignore |

### `scripts.style_cache`
| 函数 | 返回 | 用法 |
|---|---|---|
| `parse_frontmatter(content: str)` | `tuple (meta_dict, body_str)` | `meta, body = parse_frontmatter(text)` |
| `serialize_frontmatter(meta, body)` | `str` | `s = serialize_frontmatter({...}, "...")` |
| `load_cache(reports_dir)` | `tuple (meta_dict, body_str) \| None` | `result = load_cache(...); if result: meta, body = result` |
| `save_cache(reports_dir, meta, body)` | `None` | 仅写文件 |
| `is_cache_valid(reports_dir, report_type, samples_dir)` | `bool` | `if is_cache_valid(...): ...` |

### `scripts.scan_reports`
| 函数 | 返回 | 用法 |
|---|---|---|
| **`current_iso_week(today=None)`** | **`tuple (date, date, str)`** | **`start, end, label = current_iso_week()`** |
| `scan_daily_in_range(reports_dir, start, end)` | `list[Path]` | `for f in scan_daily_in_range(...): ...` |
| `scan_weekly_in_month(reports_dir, year, month)` | `list[Path]` | `files = scan_weekly_in_month(...)` |
| `scan_attachments(folder)` | `dict {"xlsx":[Path],"image":[Path],"other":[Path]}` | `att = scan_attachments(...); att["xlsx"]` |
| `scan_samples(reports_dir, report_type, max_count=3)` | `list[Path]` | `samples = scan_samples(...)` |

### `scripts.xlsx_to_md`
| 函数 | 返回 | 用法 |
|---|---|---|
| `xlsx_to_markdown(xlsx_path, max_rows=50)` | `str` | `md = xlsx_to_markdown(Path("a.xlsx"))` |

### `scripts.send_email`
| 函数 | 返回 | 用法 |
|---|---|---|
| `build_message(from_addr, from_name, to, cc, subject, body, attachments)` | `EmailMessage` | （内部用） |
| `send_email(config, to, cc, subject, body, attachments, dry_run=False)` | `dict` | dry-run: `{"dry_run": True, "preview": str}`；real: `{"dry_run": False, "sent_at": str, "to":..., "cc":..., "subject":...}` |

### `scripts.read_pptx`
| 函数 | 返回 | 用法 |
|---|---|---|
| `read_pptx_structure(pptx_path)` | `dict` | `{"slide_count": int, "charts": [...], "tables": [...], "pictures": [...], "text_placeholders": [...]}` |
| `inspect_textframe_types(pptx_path, slide_index, shape_name=None)` | `dict` | `{"shape_name": str, "types": [{"type":..., "example":..., "count":...}, ...]}` |

### `scripts.write_pptx`
| 函数 | 返回 | 用法 |
|---|---|---|
| `clone_and_replace(sample, output, replacements, inspect=False)` | `dict` | inspect: `{"written": False, "plan": [...]}`；real: `{"written": True, "plan": [...], "output": str}` |

> **保险姿势：** 调任何返回 dict 的函数前，可以先 `print(repr(result))` 看一眼实际形状再访问。tuple 永远只能 `r[0]`、`r[1]` 或解构 `a, b, c = r`，**不能 `r["x"]`**。

## 依赖检查

具体命令见 `references/runtime-bootstrap.md` Step 3。一句话版：

```bash
<PY> -c "import openpyxl, pptx, yaml"
```

失败 → 询问用户 `<PY> -m pip install --user openpyxl python-pptx PyYAML` 是否可以执行。注意这是改全局 Python 环境的副作用，必须显式确认。

无 Python 或用户拒绝装 → 走降级模式（见 runtime-bootstrap Step 4）：只写 markdown，不做 xlsx/pptx/邮件。

## 参考文档

- **跨平台运行时引导（首次必看）**：`references/runtime-bootstrap.md`
- 详细设计：`docs/superpowers/specs/2026-04-22-report-assist-design.md`
- 邮件样例约定：`references/email-format.md`
- 配置文件字段：`references/config-schema.md`
