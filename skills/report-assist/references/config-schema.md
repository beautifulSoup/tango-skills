# `.report-config.json` 字段说明

工作目录配置文件，存于 `reports/.report-config.json`。**必须**被 `.gitignore` 包含。

## 完整示例

```json
{
  "smtp": {
    "host": "smtp.gmail.com",
    "port": 465,
    "use_ssl": true,
    "username": "you@example.com",
    "password": "app-specific-password",
    "from_name": "你的显示名"
  },
  "recipients": {
    "daily":   { "send_email": false, "to": [], "cc": [] },
    "weekly":  { "send_email": true,  "to": ["boss@example.com"], "cc": ["team@example.com"] },
    "monthly": { "send_email": true,  "to": ["boss@example.com", "vp@example.com"], "cc": [] }
  },
  "week": {
    "iso_week": true,
    "first_day": "monday"
  }
}
```

## 字段说明

### `smtp`

| 字段 | 类型 | 说明 |
|---|---|---|
| `host` | string | SMTP 服务器地址 |
| `port` | int | SMTP 端口（SSL 通常 465，STARTTLS 通常 587） |
| `use_ssl` | bool | true 用 `SMTP_SSL`；false 用 `SMTP` + `STARTTLS` |
| `username` | string | 登录用户名（一般是邮箱地址） |
| `password` | string | 登录密码（强烈推荐用 **App Password**，不是邮箱主密码） |
| `from_name` | string | 显示在收件人邮箱的发件人名 |

### `recipients`

按报告类型分组。每个 type 下：

| 字段 | 类型 | 说明 |
|---|---|---|
| `send_email` | bool | 该 type 是否走邮件分支。`true` → 报告生成后询问是否发邮件（仍走预览+确认）；`false` → 跳过邮件步骤；**字段缺失** → skill 首次询问用户偏好并写回 |
| `to` | string[] | 主送列表。`send_email: true` 时至少 1 个 |
| `cc` | string[] | 抄送列表，可空 |

支持的 type：`daily` / `weekly` / `monthly`。

> 安全提醒：`send_email: true` **不是**「自动发送」。它只决定流程是否进入邮件分支，实际发送前永远会展示完整预览并要求二次确认。

### `week`

| 字段 | 默认 | 说明 |
|---|---|---|
| `iso_week` | true | 是否用 ISO 周编号 |
| `first_day` | "monday" | 一周第一天 |

当前实现固定按 ISO 周（周一为第一天），该段保留以备未来支持其他规则。

## 邮箱后缀 → SMTP 自动推断

首次创建配置时，skill 根据邮箱后缀自动推断 SMTP：

| 后缀 | host | port | use_ssl |
|---|---|---|---|
| gmail.com | smtp.gmail.com | 465 | true |
| outlook.com / hotmail.com | smtp.office365.com | 587 | false |
| qq.com / foxmail.com | smtp.qq.com | 465 | true |
| 163.com | smtp.163.com | 465 | true |
| 126.com | smtp.126.com | 465 | true |
| 其他 | （需用户手填） | — | — |

预设映射维护在 `scripts/config.py` 的 `SMTP_PRESETS`。
