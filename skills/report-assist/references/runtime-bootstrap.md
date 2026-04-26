# 跨平台 / 跨 Agent 运行时引导

skill 会被不同 Agent（Claude Code / CodeBuddy / Cursor / Continue 等）加载，运行在不同 OS（macOS / Linux / Windows）上，且用户机器**不保证**有 Python。此文档给 LLM 一套兼容的初始化流程。

## Step 1：探测 Python 命令

按顺序试三条命令，**第一个成功的**即为可用命令，下文统称 `<PY>`：

```bash
python3 --version
python --version
py --version       # Windows py launcher
```

- Mac/Linux 通常是 `python3`
- Windows 通常是 `python` 或 `py`
- 三条都失败 → 无 Python 可用，走 [Step 4：降级模式](#step-4降级模式无-python)

要求最低版本 **Python 3.7+**（项目 pyproject 声明）。如果检测到 <3.7，同样走降级。

## Step 2：确定 SKILL_DIR

skill 目录是 `SKILL.md` 所在的父目录。Agent 加载 skill 时通常会告知 skill 路径——LLM 应从 session 上下文里拿到它。

**常见默认位置（仅作 fallback 猜测）：**

| Agent | OS | SKILL_DIR |
|---|---|---|
| Claude Code | Mac/Linux | `~/.claude/skills/report-assist` |
| Claude Code | Windows | `%USERPROFILE%\.claude\skills\report-assist` |
| CodeBuddy | - | 问用户，或查 CodeBuddy 的 skill 装载目录 |
| Cursor / Continue | - | 用户自己决定的路径，问用户 |
| Git 仓库里 checkout 的 skill（未安装）| - | `<repo>/skill` |

**验证路径存在：**

```bash
# Mac/Linux
ls -d "<SKILL_DIR>/SKILL.md"

# Windows cmd
dir "<SKILL_DIR>\SKILL.md"

# Windows PowerShell
Test-Path "<SKILL_DIR>\SKILL.md"
```

**SKILL_DIR 一旦确定，在整个 session 内保持不变**。建议 LLM 把它记在临时状态里，每次生成 Python 脚本时用。

### ⚠️ 禁止硬编码路径

**绝对不要**直接把字面路径（如 `~/.claude/skills/report-assist`、`C:\Users\xxx\.claude\...`）写进任何生成的脚本或命令。它们在别的 Agent / OS 上会失效。

- ❌ `python3 ~/.claude/skills/report-assist/scripts/scan_reports.py`
- ❌ `sys.path.insert(0, "~/.claude/skills/report-assist")`
- ❌ `open("~/.claude/skills/report-assist/references/email-format.md")`
- ✅ `sys.path.insert(0, r"<你在 Step 2 确定的 SKILL_DIR 实际值>")`
- ✅ `Path(r"<SKILL_DIR>") / "references" / "email-format.md"`

**SKILL_DIR 不知道怎么办？** 按优先级：

1. Agent 会告诉你 skill 被加载时的路径——搜一下 session 上下文
2. 问用户："这个 skill 装在哪个目录？"
3. 按上面的"常见默认位置"表逐个 `ls -d` / `Test-Path` 尝试，第一个存在的就是
4. 实在找不到 → 告诉用户 skill 路径丢失，建议重装或显式给路径

### ⚠️ scripts/ 下的文件是 module，不是 CLI

`scripts/*.py` 里的函数需要**被导入**才能调用，不能当脚本直接跑（没有 `if __name__ == "__main__"` 块，直接执行就是什么也不做地退出）：

- ❌ `python3 <SKILL_DIR>/scripts/scan_reports.py`
- ❌ `python <SKILL_DIR>/scripts/send_email.py --to boss@example.com ...`
- ✅ 写一个临时脚本，`sys.path.insert(0, r"<SKILL_DIR>")` 后 `from scripts.scan_reports import ...`

详见下方 Step 5。

## Step 3：安装 Python 依赖

skill 需要 3 个第三方包：

| 用途 | 包 | 需要场景 |
|---|---|---|
| xlsx 解析 | `openpyxl` | 周报附件含 .xlsx |
| pptx 读写 | `python-pptx` | 样例/生成是 .pptx |
| YAML 解析 | `PyYAML` | 读写 `.report-style-cache.md` frontmatter |

检查是否已装（返回 0 = 已装，非 0 = 缺）：

```bash
<PY> -c "import openpyxl, pptx, yaml"
```

缺的话安装：

```bash
# 首选：用户级（无需管理员/sudo）
<PY> -m pip install --user openpyxl python-pptx PyYAML

# 若目标机有 venv 或用户希望隔离
<PY> -m pip install openpyxl python-pptx PyYAML
```

Windows 若 `pip` 命令没挂到 PATH，用 `<PY> -m pip`（替代写法）。

**装依赖前必须问用户确认**——改全局 Python 环境是副作用。

## Step 4：降级模式（无 Python）

无 Python 时 skill 不能：
- 解析 xlsx 作数据上下文
- 生成 / 修改 pptx
- 通过 SMTP 发邮件
- 用 `config.py` 等辅助函数读写 `.report-config.json` 和 `.report-style-cache.md`（但 JSON / markdown 本身 LLM 仍能手工读写）

skill 仍可以做：
- 日报 / 周报 / 月报的 **markdown 正文撰写**（这是 LLM 的本职）
- 从 `daily/` 目录读日报汇总周报（用 shell `ls` / agent 的 Read 工具替代 `scan_reports.py`）
- 读样例 md 文件学结构（Read 工具）
- 写结果到 `reports/...`（Write 工具）
- 读写 preferences.md（Read / Write 工具）

告诉用户："检测到 Python 未安装。可以继续生成 markdown 报告，但**无法**解析 xlsx / 生成 ppt / 发邮件。需要这些功能请安装 Python 3.7+ 后重试：<https://www.python.org/downloads/>。是否继续（降级模式）？"

## Step 5：Python 脚本调用 —— 跨平台统一姿势

**只用一种姿势**：Write 工具写脚本 + `<PY>` 执行。**不要**用 heredoc、不要依赖 shell env var、不要用 `python -c "..."` 传多行内容。

### 临时文件位置

| OS | 路径 |
|---|---|
| Mac/Linux | `/tmp/ra_<任务名>.py` |
| Windows | `%TEMP%\ra_<任务名>.py` |

不确定时让 Python 自己回答：

```bash
<PY> -c "import tempfile; print(tempfile.gettempdir())"
```

### 脚本模板

```python
import sys
sys.path.insert(0, r"<SKILL_DIR 绝对路径>")  # raw string，防 Windows 反斜杠转义
# 如果要让 scripts 里相对 'reports' 的函数工作，先切到 reports 父目录：
import os
os.chdir(r"<用户 reports 父目录>")

from scripts.scan_reports import current_iso_week
start, end, label = current_iso_week()
print(f"{label}: {start} → {end}")
```

### 执行

```bash
# Mac/Linux
<PY> /tmp/ra_task.py

# Windows cmd
<PY> "%TEMP%\ra_task.py"

# Windows PowerShell
& <PY> "$env:TEMP\ra_task.py"
```

### 为什么一定要走这条路

| 其他姿势 | 踩坑点 |
|---|---|
| `python -c "..."` + markdown | zsh/bash 把 `**` 当 glob → command not found |
| heredoc `<<'PYEOF'` | Windows cmd/PowerShell 不支持 |
| `PYTHONPATH=... python3 ...` | Windows cmd 语法 `set PYTHONPATH=` 不同；PowerShell 又不一样 |
| `cd "<dir>" && ...` | PowerShell 的 `&&` 在 pwsh ≥ 7 才支持；老 PowerShell 要用 `;` |

Write 工具产出的是**文件内容**，不经 shell 解析——没有任何引号 / 元字符 / 换行 / 路径分隔符踩坑。

## Step 6：路径与字符串的跨平台原则

1. **代码里所有路径用 `pathlib.Path`**（`.report-config.json` 的 JSON 值里也是字符串，由 Python 消费时转 Path）。
2. **字面路径写 raw string**：`r"C:\Users\..."` 或 `Path(r"...")`。不要 `"C:\Users\..."`（`\U` 会被当 Unicode 转义）。
3. **目录分隔符不要手拼**：用 `Path(a) / b / c`，Python 自动选对分隔符。
4. **stdin/stdout 假定 UTF-8**：打开文件永远显式 `encoding="utf-8"`；Windows 默认 cp936 会导致中文乱码。
5. **grep/ls/rm 等 shell 工具**在 Windows cmd 不存在；用 Python 替代：
   - `ls` → `Path(dir).iterdir()`
   - `grep` → 读文件 + `.find()` / `re.search`
   - `rm` → `Path.unlink()` / `shutil.rmtree()`

## 自检清单（session 首次使用时跑一遍）

- [ ] `<PY> --version` 打印 `Python 3.7+`
- [ ] SKILL_DIR 路径存在且含 `SKILL.md`
- [ ] `<PY> -c "import openpyxl, pptx, yaml"` 无报错
- [ ] `<PY> -c "import sys; sys.path.insert(0, r'<SKILL_DIR>'); from scripts.scan_reports import current_iso_week; print(current_iso_week())"` 能输出 tuple

四项全过 → 进入标准流程；有失败 → 按上面对应 Step 处置。
