"""SMTP 发送：build_message / send_email（含 dry-run）。"""
from __future__ import annotations

import mimetypes
import re
import smtplib
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_TOTAL_ATTACHMENT_BYTES = 25 * 1024 * 1024  # 25 MB


def _validate_emails(addrs: list[str], label: str) -> None:
    bad = [a for a in addrs if not EMAIL_RE.match(a)]
    if bad:
        raise ValueError(f"{label} 含 invalid 邮箱地址: {bad}")


def _check_attachment_size(attachments: list[Path]) -> None:
    total = sum(p.stat().st_size for p in attachments if p.exists())
    if total > MAX_TOTAL_ATTACHMENT_BYTES:
        mb = total / 1024 / 1024
        raise ValueError(
            f"附件总大小 {mb:.1f} MB 超过 25 MB 限制，请精简附件后重试"
        )


def build_message(
    from_addr: str,
    from_name: str,
    to: list[str],
    cc: list[str],
    subject: str,
    body: str,
    attachments: list[Path],
) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = f"{from_name} <{from_addr}>" if from_name else from_addr
    msg["To"] = ", ".join(to)
    if cc:
        msg["Cc"] = ", ".join(cc)
    msg["Subject"] = subject
    msg.set_content(body)
    for p in attachments:
        ctype, encoding = mimetypes.guess_type(p.name)
        if ctype is None or encoding is not None:
            ctype = "application/octet-stream"
        maintype, subtype = ctype.split("/", 1)
        with open(p, "rb") as fp:
            msg.add_attachment(
                fp.read(),
                maintype=maintype,
                subtype=subtype,
                filename=p.name,
            )
    return msg


def _format_preview(msg: EmailMessage, attachments: list[Path]) -> str:
    lines = [
        f"To: {msg['To']}",
        f"Cc: {msg.get('Cc', '')}",
        f"Subject: {msg['Subject']}",
        "─" * 40,
        msg.get_body(preferencelist=("plain",)).get_content().rstrip(),
        "─" * 40,
        "附件: " + (", ".join(p.name for p in attachments) if attachments else "无"),
    ]
    return "\n".join(lines)


def send_email(
    config: dict,
    to: list[str],
    cc: list[str],
    subject: str,
    body: str,
    attachments: list[Path],
    dry_run: bool = False,
) -> dict:
    """发送邮件。dry_run=True 时只构造预览不连 SMTP。"""
    smtp_cfg = config["smtp"]
    _validate_emails(to, "To")
    _validate_emails(cc, "Cc")
    _check_attachment_size(attachments)

    msg = build_message(
        from_addr=smtp_cfg["username"],
        from_name=smtp_cfg.get("from_name", ""),
        to=to,
        cc=cc,
        subject=subject,
        body=body,
        attachments=attachments,
    )

    if dry_run:
        return {
            "dry_run": True,
            "preview": _format_preview(msg, attachments),
        }

    host = smtp_cfg["host"]
    port = smtp_cfg["port"]
    use_ssl = smtp_cfg.get("use_ssl", True)
    if use_ssl:
        with smtplib.SMTP_SSL(host, port) as s:
            s.login(smtp_cfg["username"], smtp_cfg["password"])
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, port) as s:
            s.starttls()
            s.login(smtp_cfg["username"], smtp_cfg["password"])
            s.send_message(msg)

    return {
        "dry_run": False,
        "sent_at": datetime.now().isoformat(timespec="seconds"),
        "to": to,
        "cc": cc,
        "subject": subject,
    }
