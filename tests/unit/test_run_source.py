"""用离线 Git 输出验证工作区状态和文件摘要的口径。"""

import subprocess
from hashlib import sha256
from pathlib import Path

import pytest

from docqa.run_source import capture_source


@pytest.fixture
def source_project(tmp_path: Path) -> Path:
    (tmp_path / ".git").mkdir()
    (tmp_path / "docqa").mkdir()
    (tmp_path / "docqa/model.py").write_bytes(b"one = 1\n")
    (tmp_path / "compose.yaml").write_bytes(b"services: {}\n")
    (tmp_path / "samples").mkdir()
    for name in ("1.pdf", "2.pdf"):
        (tmp_path / "samples" / name).write_bytes(b"excluded sample")
    return tmp_path


def _stub_git(monkeypatch: pytest.MonkeyPatch, status: bytes, tracked: bytes) -> None:
    def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess:
        assert command[:2] == ["git", "--no-optional-locks"]
        assert "-z" in command and kwargs["check"] is True
        if command[2] == "status":
            assert "--porcelain=v1" in command and "--no-renames" in command
            return subprocess.CompletedProcess(command, 0, stdout=status)
        assert command[2] == "ls-files"
        return subprocess.CompletedProcess(command, 0, stdout=tracked)

    monkeypatch.setattr(subprocess, "run", fake_run)


@pytest.mark.parametrize(("git_status", "tracked_changes", "indexed"), [
    (b"", [], False),
    (b" M docqa/model.py\0", ["docqa/model.py"], False),
    (b" M compose.yaml\0", ["compose.yaml"], False),
    (b"M  docqa/model.py\0", ["docqa/model.py"], True),
    (b"M  docs/guide.md\0", [], True),
    (b" M docs/guide.md\0", [], False),
], ids=["samples-only", "unstaged-code", "unstaged-config", "staged-code", "staged-doc", "unstaged-doc"])
def test_worktree_status(
    source_project: Path, monkeypatch: pytest.MonkeyPatch,
    git_status: bytes, tracked_changes: list[str], indexed: bool,
) -> None:
    _stub_git(monkeypatch, git_status + b"?? samples/1.pdf\0?? samples/2.pdf\0", b"compose.yaml\0docqa/model.py\0")
    source = capture_source(source_project)
    assert source["workspace_status"] == ("DIRTY" if indexed or tracked_changes else "CLEAN")
    assert source["tracked_execution_changes"] == tracked_changes
    assert source["index_changed"] is indexed
    assert source["untracked_execution_files"] == []
    assert source["execution_file_sha256"] == {
        "compose.yaml": sha256(b"services: {}\n").hexdigest(),
        "docqa/model.py": sha256(b"one = 1\n").hexdigest(),
    }


def test_hashes_find_untracked_execution_file_even_if_ignored(
    source_project: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    (source_project / "tests").mkdir()
    code = b"case = 2\n"
    (source_project / "tests/test_中文 名.py").write_bytes(code)
    (source_project / ".env").write_bytes(b"example=excluded")
    _stub_git(monkeypatch, b"?? samples/1.pdf\0", b"compose.yaml\0docqa/model.py\0")
    source = capture_source(source_project)
    assert source["workspace_status"] == "DIRTY"
    assert source["untracked_execution_files"] == ["tests/test_中文 名.py"]
    assert source["execution_file_sha256"]["tests/test_中文 名.py"] == sha256(code).hexdigest()
    assert ".env" not in source["execution_file_sha256"]


@pytest.mark.parametrize("failure", ["missing-command", "timeout", "invalid-status"])
def test_unknown_git_keeps_actual_hashes(
    source_project: Path, monkeypatch: pytest.MonkeyPatch, failure: str,
) -> None:
    def failed(command: list[str], **kwargs: object) -> subprocess.CompletedProcess:
        if failure == "missing-command":
            raise FileNotFoundError("git")
        if failure == "timeout":
            raise subprocess.TimeoutExpired(command, 5)
        return subprocess.CompletedProcess(command, 0, stdout=b"incomplete status")

    monkeypatch.setattr(subprocess, "run", failed)
    source = capture_source(source_project)
    assert source["workspace_status"] == "UNKNOWN"
    assert source["tracked_execution_changes"] is source["index_changed"] is source["untracked_execution_files"] is None
    assert source["execution_file_sha256"]["docqa/model.py"] == sha256(b"one = 1\n").hexdigest()
