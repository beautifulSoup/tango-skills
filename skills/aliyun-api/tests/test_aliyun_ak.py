import importlib.util
from pathlib import Path
import stat
import subprocess
from types import SimpleNamespace


MODULE_PATH = Path(__file__).parents[1] / "scripts" / "aliyun_ak.py"
SPEC = importlib.util.spec_from_file_location("aliyun_ak", MODULE_PATH)
aliyun_ak = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(aliyun_ak)


def test_create_and_load_private_credential_file(tmp_path):
    path = tmp_path / ".aliyun_ak"
    aliyun_ak.ensure_ak_file(path)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600

    path.write_text(
        "ALIBABA_CLOUD_ACCESS_KEY_ID=test-id\n"
        "ALIBABA_CLOUD_ACCESS_KEY_SECRET=test-secret\n",
        encoding="utf-8",
    )
    assert aliyun_ak.load_credentials(path) == {
        "ALIBABA_CLOUD_ACCESS_KEY_ID": "test-id",
        "ALIBABA_CLOUD_ACCESS_KEY_SECRET": "test-secret",
    }


def test_run_passes_credentials_only_through_environment(tmp_path, monkeypatch):
    path = tmp_path / ".aliyun_ak"
    path.write_text(
        "ALIBABA_CLOUD_ACCESS_KEY_ID=test-id\n"
        "ALIBABA_CLOUD_ACCESS_KEY_SECRET=test-secret\n",
        encoding="utf-8",
    )
    captured = {}

    def fake_run(command, **kwargs):
        captured.update(command=command, environment=kwargs["env"])
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(aliyun_ak.subprocess, "run", fake_run)
    assert aliyun_ak.run_aliyun(["ecs", "DescribeInstances"], path) == 0
    assert captured["command"] == ["aliyun", "ecs", "DescribeInstances"]
    assert "test-secret" not in captured["command"]
    assert captured["environment"]["ALIBABA_CLOUD_ACCESS_KEY_SECRET"] == "test-secret"
    assert captured["environment"]["ALIBABA_CLOUD_IGNORE_PROFILE"] == "TRUE"


def test_windows_file_is_hidden_and_acl_is_restricted(tmp_path, monkeypatch):
    path = tmp_path / ".aliyun_ak"
    path.write_text("", encoding="utf-8")
    calls = []

    class Kernel32:
        @staticmethod
        def GetFileAttributesW(_path):
            return 0x20

        @staticmethod
        def SetFileAttributesW(_path, attributes):
            calls.append(("attributes", attributes))
            return 1

    def fake_run(command, **_kwargs):
        calls.append(command)
        if command[0] == "whoami":
            return subprocess.CompletedProcess(command, 0, '"DESKTOP\\user","S-1-5-21-123"\n')
        return subprocess.CompletedProcess(command, 0, "")

    monkeypatch.setattr(aliyun_ak.os, "name", "nt")
    monkeypatch.setattr(
        aliyun_ak.ctypes, "windll", SimpleNamespace(kernel32=Kernel32()), raising=False
    )
    monkeypatch.setattr(aliyun_ak.subprocess, "run", fake_run)

    aliyun_ak.secure_ak_file(path)
    assert ("attributes", 0x22) in calls
    assert calls[-1] == [
        "icacls",
        str(path),
        "/inheritance:r",
        "/grant:r",
        "*S-1-5-21-123:F",
    ]
