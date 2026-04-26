# CLAUDE.md — 在本仓库开发 skill 时的指令

> **北极星**：skill 的真实质量 = 换一个 LLM、换一台机器、换一个 Agent 平台都能跑完主流程。

本文件在你于 `tango-skills/` 目录下做任何 skill 开发工作（新增 / 修改 / 调试 skill）时自动加载。请严格遵守。

## TL;DR

按顺序：

1. **梳理工作流步骤** —— 调用 `superpowers:brainstorming` 时，**第一步必须帮用户把 skill 的工作流步骤画清楚**。步骤不清楚不进入 MVP / 边界讨论
2. **写 plan** —— `superpowers:writing-plans`，拆 10–15 个独立任务，每个任务 spec + tests-first + 影响文件 + 依赖
3. **SDD 实现** —— `superpowers:subagent-driven-development` 或 `superpowers:executing-plans`
4. **真实环境跑一遍** —— 单元测试全绿 ≠ LLM 能正确用。必须在真实数据 / 真实路径（含中文空格）/ 真实 shell 上跑过每个主流程
5. **每个真实环境 bug 都要追根溯源**：改代码 / 改 SKILL.md / 加 references / 加 memory，**不要堆砌代码**
6. **声称完成前** —— `superpowers:verification-before-completion`

本仓库严格走 superpowers 套件：brainstorming → writing-plans → subagent-driven-development / executing-plans → TDD → code-reviewer → verification-before-completion。每阶段调用对应 skill。

---

## 6 阶段流程

### Phase 1：Brainstorm（理解意图）

调用 `superpowers:brainstorming`。哪怕用户说"我知道我要什么"也要走一遍。

**Step 0（前提）：和用户一起把 skill 的工作流步骤梳理清楚。**

不是问"你想要什么功能"，是问"你想让 LLM 在用户说 X 的时候，按什么顺序执行哪些步骤、每一步输入是什么、输出是什么、谁触发下一步"。**步骤画不清楚就停在这里**——不进入 MVP 边界、不进入风险分析、更不进入 plan。

理由：skill 的本质是把一个工作流**标准化**给 LLM 执行。工作流模糊，后面所有产出都会模糊。

Step 0 通过后，再继续：

- 一句话定位 skill 的触发场景（用户说什么话会用到它）
- MVP 边界（这个版本做什么、明确不做什么）
- 关键风险（数据丢失？发出无法撤回的副作用？跨平台？）

### Phase 2：Plan（拆解执行）

调用 `superpowers:writing-plans`。把建设拆成 10–15 个独立任务。每个任务必须有：

- **Spec**：1–3 段描述要做的事和验收标准
- **Tests-first** 任务标记
- **影响的文件清单**
- **依赖**（前置任务编号）

经验值：

- 第一个任务通常是骨架（目录结构 + SKILL.md 草稿）
- 中间是各 script 模块 + 对应 tests
- 倒数第二个是 SKILL.md 完善（把所有 script 的用法串起来）
- 最后一个是端到端 smoke test

### Phase 3：SDD 执行

按 plan 调用 `superpowers:subagent-driven-development`（独立可并行）或 `superpowers:executing-plans`（顺序 + 用户 checkpoint）。具体的 implementer / reviewer subagent 节奏由该 skill 自己规定，不在此重复。

本仓库特有约定：

- commit message 用前缀 `feat(<skill-name>):` / `fix(<skill-name>):` / `test(<skill-name>):` / `docs(<skill-name>):`，便于多 skill 共存时筛查
- 每个 script 模块单独一个 commit
- **如果一个任务的 review 反复来回 >3 次，说明 spec 不清楚，回 Phase 2 补 plan，不要硬推**

### Phase 4：Real-world smoke test（真实环境跑一遍）

**这一步绝不能跳过**。单元测试全绿不代表 LLM 能正确使用 skill。让用户（或你自己）在真实环境跑每个主流程一次：

- 真实数据
- 真实路径（含中文、空格、特殊字符）
- 真实 shell（mac/zsh、Linux/bash、Windows/cmd 或 PowerShell）

实际跑出来的问题分类：

1. **Shell 转义**：LLM 写 `python -c "<含 markdown 的内容>"`，shell 元字符（`**` `*` `?` `(`）把命令切碎
2. **路径**：LLM 硬编码 `~/.claude/skills/<name>` 或假设 `/tmp` 存在（Windows 没有）
3. **API 误用**：函数返回 tuple，LLM 当 dict 取下标
4. **跨平台**：LLM 假设有 `python3`、`bash`、`grep`，Windows 全无
5. **语义错误**：流程步骤设计本身错（例：周报把"明日计划"当作"下周计划"）

每个 bug 必须**追根溯源**：

- 是 SKILL.md 描述不清？→ 改 SKILL.md
- 是 script 接口设计有歧义？→ 改 script 或加 docstring
- 是用户的偏好/流程理解？→ 加 memory entry
- 是真 bug？→ 改代码 + 加测试

**判断标准**：smoke test + 后续迭代占整个建设时间 < 20%，几乎肯定漏测了某些场景。

### Phase 5：长尾迭代（memory + docs 防御）

每个真实环境 bug 转化为以下之一，**不要堆砌代码**：

- **代码修复 + 测试**：是真 bug
- **SKILL.md 加一条 ⚠️ 警告**：是 LLM 易犯错的 API 使用
- **references/ 加一节**：是流程或概念需要解释
- **memory entry**：是用户特定偏好或项目特定规则

memory entry 必须写**为什么**，不只是规则本身：

```markdown
---
name: <规则名>
description: <一句话>
type: feedback
---
<规则正文>

**Why:** <用户给的理由 / 上次踩坑的真实场景>
**How to apply:** <什么时候触发 / 边界条件>
```

### Phase 6：声称完成（verification）

调用 `superpowers:verification-before-completion`。要全部满足：

- [ ] 所有计划的 task 已实现且 commit
- [ ] 单元测试 100% 通过
- [ ] SKILL.md 自包含：另一个 LLM 不看代码只读 SKILL.md 能正确使用所有主流程
- [ ] `references/runtime-bootstrap.md` 存在并覆盖跨平台 / 无 Python 降级
- [ ] API cheatsheet 含所有对外函数的真实返回示例
- [ ] LLM 防御 7 条全部在文档里有体现
- [ ] **真实环境跑过每个主流程至少 1 次**，发现的问题已转化为代码 / 文档 / memory
- [ ] commit message 规范统一

---

## Skill 文件结构与代码约定

```
skills/<skill-name>/
├── SKILL.md                    # LLM 入口，YAML frontmatter + 流程描述
├── scripts/                    # Python 模块（非 CLI），暴露函数供 LLM 通过 import 调用
│   ├── __init__.py
│   ├── <feature>.py
│   └── ...
├── references/                 # 深度文档，按需 Read
│   ├── runtime-bootstrap.md    # 跨平台启动指南（必备）
│   ├── config-schema.md        # 配置文件 schema
│   └── <topic>.md
└── tests/
    ├── test_<feature>.py
    └── fixtures/               # 测试资源，含合成 edge case
```

### SKILL.md frontmatter

```yaml
---
name: <skill-name>          # kebab-case，与目录名一致
description: <一句话描述 + 触发场景，LLM 用它判断是否调用此 skill>
---
```

`description` 字段决定 skill 是否被触发。写**用户会用到的关键词** + **触发场景**，不要写实现细节。

### SKILL.md 主体应该包含

- 触发场景列举
- 每个主流程的 step-by-step
- **API cheatsheet**：每个 script 函数的签名、返回类型、典型用法
- 已知限制与陷阱
- 指向 references/ 的入口

### SKILL.md 不该包含

- 完整 schema 定义（拆到 references/）
- 长篇背景说明（拆到 references/）
- 跨平台启动细节（拆到 `references/runtime-bootstrap.md`）

LLM 加载 SKILL.md 是固定开销，越短越好；references/ 是按需读取，可以详细。

### references/ 拆分原则

满足以下任一条件就从 SKILL.md 抽到 references/：

- 长度 > 30 行
- 不是每次使用都需要（schema 详解、错误码表、跨平台细节）
- 包含大量代码示例
- 是给"安装/配置 skill 的人"看的，不是给"使用 skill 的 LLM"看的

SKILL.md 在拆出去的位置留一行指针：`详见 references/xxx.md`。

### scripts/ 设计原则

- **函数返回 Python 对象**（list/dict/tuple/NamedTuple），不是 stringly-typed CLI 输出
- **不在模块顶层做 IO**（不要 import 时读文件、连数据库）
- **路径全部 `pathlib.Path`**，不拼字符串
- **打开文件强制 `encoding="utf-8"`**（Windows 默认 cp936 会乱码中文）
- **失败抛异常**，不要返回 `None` / `False` 让调用方猜
- 复杂入参（嵌套 dict / 长 markdown body）通过函数参数传，不要走环境变量或临时文件中转

### tests/ 必备覆盖

- **空输入**（空文件、空目录、空字符串）
- **特殊字符**（中文、`|`、换行、emoji、shell 元字符）
- **编码**（UTF-8 / cp936 / BOM）
- **路径含空格和中文**
- **fixture 含合成 edge case**（不要只测真实数据，造一些极端样本进 fixtures/）

---

## LLM 专属防御 7 条

以下每一条都是真实环境踩出来的坑，全部要在 SKILL.md / references/ 里**显式写明**禁止或要求。

### 1. 跨平台启动 bootstrap

写一份 `references/runtime-bootstrap.md`，强制 LLM 第一次使用时按步骤过：

- **Step 1**：探测 Python 命令（`python3` → `python` → `py` 三个候选，第一个能跑通的即为 `<PY>`）
- **Step 2**：确定 `SKILL_DIR`（从 session 上下文 / 问用户 / 试常见默认位置）
- **Step 3**：检查并安装依赖（装前必须问用户确认）
- **Step 4**：无 Python 时的降级模式（标注哪些功能可用 / 不可用）
- **Step 5**：跨平台脚本调用姿势（统一 Write 临时文件 + 执行，禁止 heredoc / `-c` / 复杂 shell 拼接）
- **Step 6**：路径与编码原则（`pathlib.Path` / raw string / `encoding="utf-8"`）

### 2. 禁止硬编码路径

**任何字面路径**（`~/.claude/skills/<name>`、`C:\Users\xxx\...`）都不能写进生成的脚本和命令。必须用 Step 2 确定的 `SKILL_DIR` 实际值。

```
❌ python3 ~/.claude/skills/my-skill/scripts/foo.py
❌ sys.path.insert(0, "~/.claude/skills/my-skill")
✅ sys.path.insert(0, r"<Step 2 确定的 SKILL_DIR>")
```

不同 Agent（Claude Code / CodeBuddy / Cursor / Continue）skill 安装路径完全不同，硬编码必然在异机上失效。

### 3. scripts/ 是 module，不是 CLI

明确写在 SKILL.md：`scripts/*.py` 没有 `if __name__ == "__main__"` 块，**直接 `python3 <SKILL_DIR>/scripts/foo.py` 跑就是什么也不做地退出**。必须：

1. 用 Write 写一个临时 `.py` 文件
2. `sys.path.insert(0, r"<SKILL_DIR>")`
3. `from scripts.foo import bar`
4. 调用 + print 结果

如果某个函数确实适合 CLI 化（参数少、读类、输出能 JSON 序列化），**显式加 `if __name__ == "__main__"` + argparse**——但默认不要。

### 4. API cheatsheet（必备）

LLM 最容易犯的错是**对函数返回类型瞎猜**：明明返回 `tuple`，它当 `dict` 取下标 → `TypeError`。

在 SKILL.md 里给**每个**对外暴露的 script 函数列一张表：

| 函数 | 入参 | 返回类型 | 返回示例 | 典型用法 |
|---|---|---|---|---|
| `current_iso_week()` | 无 | `tuple[date, date, str]` | `(2026-04-20, 2026-04-26, "2026-W17")` | `start, end, label = current_iso_week()` |

**返回示例必须是真实可读的字面值**，不要写"返回 a tuple"——LLM 不会自动推断结构。

如果觉得 tuple 容易引发误解，重构成 NamedTuple 或 dataclass，让属性访问更清晰。

### 5. 禁止 `python -c` 传含 markdown / 多行 / 用户内容的字符串

含 `**` `*` `?` `(` 反引号、换行、中文等的字符串**绝不能**通过 `python -c "..."` 传——zsh 会把 `**` 当 glob 切碎命令，bash / cmd 各有不同的转义规则。

姿势按优先级：

1. **首选**：Write 工具写临时 `.py` 文件 → `<PY> /tmp/x.py`
2. **次选**：单引号 heredoc `<<'PYEOF' ... PYEOF`（仅 bash/zsh，不能用于 cmd/PowerShell）
3. **仅当代码完全无字符串内容时**才用 `python -c "..."`

### 6. 副作用步骤要解耦

凡是**不可撤回**的步骤（发邮件、推送、上传、删除）必须从生成步骤里**显式拆出**，单独触发。

- ❌ "生成 + 发送" 一气呵成
- ✅ "生成报告 → 用户复核 → 用户显式触发发送"

理由：LLM 偶尔会理解错意图，可撤回操作错了能改，不可撤回操作错了就是事故。skill 的流程设计应该把这种风险控制权留给用户。

### 7. 配置项要有显式开关

凡是有"默认行为可能不符合用户预期"的功能，加显式 `bool` 开关到配置文件，并在第一次遇到时**询问用户**而不是猜测默认值。

例：日报是否发邮件？默认无值时问用户，记录到 `.report-config.json` 的 `recipients[<type>].send_email`，下次直接读。

---

## 本仓库特有约定

- **目录**：`skills/<kebab-name>/`，`<kebab-name>` 必须等于 SKILL.md 内 `name` 字段
- **commit prefix**：`feat(<skill-name>):` / `fix(<skill-name>):` / `test(<skill-name>):` / `docs(<skill-name>):`（用 skill 名而不是泛 `skill`，便于多 skill 共存时区分）
- **跨 skill 共享代码**：暂不抽公共层，先复制；出现 ≥3 处重复时再讨论是否抽 `skills/_shared/`
- **plugin 元信息**：`.claude-plugin/plugin.json`，新增 skill 不需要在 plugin.json 中逐个声明（Claude Code 自动扫描 `skills/*/SKILL.md`）
