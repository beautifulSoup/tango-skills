# tango-skills

Tango 的个人 Claude Code skill 集合，按 [Claude Code plugin](https://docs.claude.com/en/docs/claude-code/plugins) 形式组织。

## 已收录的 skill

| Skill | 一句话说明 |
|---|---|
| [`report-assist`](#report-assist) | 让 AI 学你过去的报告风格继续写日报/周报/月报，按需通过 SMTP 发邮件 |

## report-assist

让 AI 学你过去的报告风格继续写日报 / 周报 / 月报，并按需通过 SMTP 发送邮件。

**能做什么**

- 自动从 `templates/<type>/` 学样例（结构、章节、口气）
- 周报扫本周日报、月报扫本月周报作为素材
- xlsx 附件转 markdown 喂给模型；样例有 .pptx 时克隆模板生成 PPT
- 报告生成和发邮件**严格解耦**——写完只落盘，发邮件需显式触发

**触发方式**

- 自然语言：「写日报」「写本周周报」「发本周周报」
- Slash command：`/daily` `/weekly` `/monthly` `/send-report`

**典型示例**

```
你：写日报，今天做了 A、B、C
skill：（学样例 → 检查缺章节 → 询问明日计划 → dry-run）
你：Y
skill：已写到 reports/daily/2026/04/2026-04-26.md
```

完整说明（首次配置 / 工作目录结构 / 偏好系统 / 邮件模板导出）见 [`skills/report-assist/README.md`](skills/report-assist/README.md)。

## 安装

### 方式一：作为 plugin 整体安装（推荐）

把本仓库注册为 marketplace，一次拿到所有 skill：

```
/plugin marketplace add https://github.com/beautifulSoup/tango-skills.git
/plugin install tango-skills@tango-skills
```

之后 Claude Code 会自动扫描 `skills/*/SKILL.md` 并按 `description` 字段触发。

> 注：`/plugin marketplace add` 用 HTTPS URL，**不用 SSH 形式**（`git@github.com:...` 会被解析坏）。`/plugin install <plugin>@<marketplace>` 中两个名字都叫 `tango-skills` 是巧合，前者是 plugin 名、后者是 marketplace 名。

### 方式二：只安装某一个 skill

用 [`npx skills`](https://github.com/vercel-labs/skills)（vercel-labs 出的 skill CLI）按 skill 名安装单个：

```bash
npx skills add beautifulSoup/tango-skills --skill report-assist
```

把 `report-assist` 替换成 [已收录的 skill](#已收录的-skill) 表格里的任一名字即可。

常用 flag：

- `--list` 列出仓库里所有可装的 skill：`npx skills add beautifulSoup/tango-skills --list`
- `-g` / `--global` 装到全局而不是当前项目
- `-a claude-code` 显式指定 agent 目标
- `-y` 跳过确认
