# 邮件样例格式约定

skill 在 `reports/templates/emails/<type>/` 下读取邮件样例，从中学习 Subject 模板、称呼、署名、附件位置等。

## 文件命名

任意 `.md` 或 `.txt` 文件均可，建议命名清晰：
- `templates/emails/weekly/sample-W15.md`
- `templates/emails/monthly/sample-2026-03.md`

## 文件结构

每个样例文件采用 RFC 822 简化格式：**首行写 Subject，空行后是邮件正文**。

```
Subject: 周报 - 2026 第 15 周

Hi 老板，

本周完成了 X、Y、Z，详见附件。

Best,
Tester
```

约定要点：
- 首行必须以 `Subject:` 开头
- Subject 与正文之间**必须有一行空行**
- 正文是纯文本（不需要 markdown 也不会渲染 HTML）
- 占位变量可以用大括号风格写（如 `{year}` / `{week}`），但不会被自动替换——它们只是给 Claude 看的"模板暗示"，Claude 会自己生成对应内容

## 多份样例如何被使用

skill 默认读取 `templates/emails/<type>/` 下最近修改的最多 3 份样例。Claude 会综合它们的共同点（典型称呼、署名、附件位置）作为风格基线。

## 提取的风格特征会缓存

读完样例后，skill 会把分析结果写入 `reports/.report-style-cache.md` 的 `## 邮件 - <type>` 段，下次直接用，避免重复读样例。
