"""记录一次运行所用的源码、配置和 Git 工作区状态。"""

import subprocess
from hashlib import sha256
from pathlib import Path

_EXECUTION_FILES = {
    "run_tests.py", "conftest.py", "docqa/report_template.html", "requirements.txt", "compose.yaml",
    "pytest.toml", ".pytest.toml", "pytest.ini", ".pytest.ini", "pyproject.toml", "tox.ini", "setup.cfg",
}
_CODE_DIRS = ("docqa", "tests")


def _is_execution_file(path: str) -> bool:
    return path in _EXECUTION_FILES or (path.startswith(("docqa/", "tests/")) and path.endswith(".py"))


def _execution_hashes(project: Path) -> dict[str, str] | None:
    """只读取执行范围内的文件，元数据中保存相对路径和摘要。"""
    hashes = {}
    try:
        files = {project / name for name in _EXECUTION_FILES}
        for folder in _CODE_DIRS:
            files.update((project / folder).rglob("*.py"))
        for path in sorted(files):
            if path.is_file():
                if not path.resolve(strict=True).is_relative_to(project):
                    return None
                hashes[path.relative_to(project).as_posix()] = sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None
    return hashes


def _git_records(project: Path, *arguments: str) -> list[str]:
    result = subprocess.run(
        ["git", "--no-optional-locks", *arguments], cwd=project, capture_output=True, check=True, timeout=5,
    )
    data = result.stdout.decode("utf-8")
    if data and not data.endswith("\0"):
        raise ValueError("Git 记录未以 NUL 结束")
    return data.split("\0")[:-1]


def capture_source(project: Path) -> dict:
    """在运行前拍摄快照，Git 不可用时仍可保留执行文件摘要。"""
    project = project.resolve()
    hashes = _execution_hashes(project)
    source = {
        "workspace_status": "UNKNOWN", "tracked_execution_changes": None, "index_changed": None,
        "untracked_execution_files": None, "execution_file_sha256": hashes,
    }
    # 导出的副本可能嵌套在另一个仓库里，只接受项目自身的 Git 元数据。
    if not (project / ".git").exists():
        return source
    try:
        records = _git_records(project, "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all")
        if any(len(entry) < 4 or entry[2] != " " for entry in records):
            return source
        indexed = set(_git_records(project, "ls-files", "--cached", "-z"))
    except (OSError, subprocess.SubprocessError, ValueError):
        return source

    # 用 Git 已跟踪清单对比实际运行文件，连被 ignore 的 Python 文件也能识别。
    statuses = [(entry[:2], entry[3:]) for entry in records if not entry.startswith("?? ")]
    tracked_changes = sorted(path for _, path in statuses if _is_execution_file(path))
    index_changed = any(code[0] != " " for code, _ in statuses)
    untracked = sorted(hashes.keys() - indexed) if hashes is not None else None
    if tracked_changes or index_changed or untracked:
        source["workspace_status"] = "DIRTY"
    elif untracked is not None:
        source["workspace_status"] = "CLEAN"
    source.update(
        tracked_execution_changes=tracked_changes, index_changed=index_changed, untracked_execution_files=untracked,
    )
    return source
