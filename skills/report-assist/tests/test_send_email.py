"""测试 send_email 模块。"""
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from scripts import send_email as se


# ---------- build_message ----------
def test_build_message_basic(tmp_path: Path):
    msg = se.build_message(
        from_addr="me@example.com",
        from_name="Me",
        to=["a@example.com"],
        cc=["b@example.com"],
        subject="hello",
        body="body text",
        attachments=[],
    )
    assert msg["Subject"] == "hello"
    assert msg["From"] == "Me <me@example.com>"
    assert msg["To"] == "a@example.com"
    assert msg["Cc"] == "b@example.com"
    assert "body text" in msg.get_body(preferencelist=("plain",)).get_content()


def test_build_message_multiple_recipients(tmp_path: Path):
    msg = se.build_message(
        from_addr="me@example.com", from_name="Me",
        to=["a@example.com", "b@example.com"],
        cc=[],
        subject="x", body="y", attachments=[],
    )
    assert "a@example.com" in msg["To"]
    assert "b@example.com" in msg["To"]


def test_build_message_with_attachment(tmp_path: Path):
    f = tmp_path / "report.md"
    f.write_text("# Hi")
    msg = se.build_message(
        from_addr="me@example.com", from_name="Me",
        to=["a@example.com"], cc=[],
        subject="x", body="y", attachments=[f],
    )
    attachments = list(msg.iter_attachments())
    assert len(attachments) == 1
    assert attachments[0].get_filename() == "report.md"


# ---------- send_email dry-run ----------
def test_dry_run_does_not_call_smtp(sample_config: dict, tmp_path: Path):
    with patch("scripts.send_email.smtplib.SMTP_SSL") as mock_smtp_ssl, \
         patch("scripts.send_email.smtplib.SMTP") as mock_smtp:
        result = se.send_email(
            sample_config,
            to=["a@example.com"], cc=[],
            subject="dry", body="dry-run body", attachments=[],
            dry_run=True,
        )
        mock_smtp_ssl.assert_not_called()
        mock_smtp.assert_not_called()
        assert result["dry_run"] is True
        assert "dry-run body" in result["preview"]


# ---------- send_email real (mocked SMTP) ----------
def test_send_email_calls_smtp_ssl(sample_config: dict):
    with patch("scripts.send_email.smtplib.SMTP_SSL") as mock_smtp_ssl:
        instance = MagicMock()
        mock_smtp_ssl.return_value.__enter__.return_value = instance
        result = se.send_email(
            sample_config,
            to=["a@example.com"], cc=[],
            subject="real", body="hi", attachments=[],
            dry_run=False,
        )
        mock_smtp_ssl.assert_called_once_with("smtp.gmail.com", 465)
        instance.login.assert_called_once_with("you@example.com", "app-pass")
        instance.send_message.assert_called_once()
        assert result["dry_run"] is False
        assert "sent_at" in result


def test_send_email_uses_starttls_when_not_ssl(sample_config: dict):
    sample_config["smtp"]["use_ssl"] = False
    sample_config["smtp"]["host"] = "smtp.office365.com"
    sample_config["smtp"]["port"] = 587
    with patch("scripts.send_email.smtplib.SMTP") as mock_smtp:
        instance = MagicMock()
        mock_smtp.return_value.__enter__.return_value = instance
        se.send_email(
            sample_config,
            to=["a@example.com"], cc=[],
            subject="x", body="y", attachments=[],
            dry_run=False,
        )
        mock_smtp.assert_called_once_with("smtp.office365.com", 587)
        instance.starttls.assert_called_once()


def test_send_email_validates_recipients(sample_config: dict):
    with pytest.raises(ValueError, match="invalid"):
        se.send_email(
            sample_config,
            to=["not-an-email"], cc=[],
            subject="x", body="y", attachments=[],
            dry_run=True,
        )


def test_send_email_warns_on_large_attachment(sample_config: dict, tmp_path: Path):
    big = tmp_path / "big.bin"
    big.write_bytes(b"\0" * (26 * 1024 * 1024))  # 26 MB
    with pytest.raises(ValueError, match="25"):
        se.send_email(
            sample_config,
            to=["a@example.com"], cc=[],
            subject="x", body="y", attachments=[big],
            dry_run=True,
        )
