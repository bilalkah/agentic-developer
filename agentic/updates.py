"""Cache read-only upstream revision checks outside the interactive session."""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

from .changeset import PathEscapeError, write_atomic
from .sources import UPSTREAM_APPROVAL

CHECK_INTERVAL = 24 * 60 * 60
_WORKER = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from agentic.updates import check_upstream
check_upstream(Path(sys.argv[2]), Path(sys.argv[3]))
"""


def check_for_start(source: Path, out) -> None:
    if os.environ.get("AGENTIC_OFFLINE") == "1":
        return
    catalog = source / UPSTREAM_APPROVAL
    if not catalog.is_file():
        return
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    cache = Path(base).expanduser().resolve() / "agentic-developer"
    try:
        snapshot = hashlib.sha256(catalog.read_bytes()).hexdigest()[:16]
        cache.mkdir(parents=True, exist_ok=True)
        result = cache / f"upstream-{snapshot}.json"
        stamp = cache / f"upstream-{snapshot}.check"
        with stamp.open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            _report_pending(result, out)
            lock.seek(0)
            last_check = float(lock.read() or "0")
            now = time.time()
            if 0 <= now - last_check < CHECK_INTERVAL:
                return
            lock.seek(0)
            lock.truncate()
            lock.write(str(now))
            lock.flush()
            # The provider takes over this process. A detached worker can
            # finish its bounded checks even after the native UI opens.
            subprocess.Popen(
                [sys.executable, "-I", "-S", "-B", "-c", _WORKER,
                 str(Path(__file__).resolve().parent.parent), str(catalog.resolve()), str(result)],
                cwd=cache, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True,
            )
    except (OSError, ValueError, PathEscapeError):
        pass  # Cache and network availability are optional.


def _report_pending(result: Path, out) -> None:
    try:
        pending = json.loads(result.read_text("utf-8"))
    except (OSError, ValueError):
        return
    if not isinstance(pending, dict) or not pending:
        return
    notice = result.with_suffix(".notice")
    content = json.dumps(pending, sort_keys=True) + "\n"
    if notice.is_file() and notice.read_text("utf-8") == content:
        return
    write_atomic(notice, content)
    print(f"Upstream revisions await review for {', '.join(sorted(pending))}. "
          "Continuing with approved skills.", file=out)


def _new_revision(repo: dict) -> str | None:
    match = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)\.git", repo["url"])
    if not match:
        return None
    ref = quote(repo["branch"], safe="")
    request = Request(
        f"https://api.github.com/repos/{match[1]}/git/ref/heads/{ref}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "agentic-developer"},
    )
    try:
        with urlopen(request, timeout=3) as response:
            revision = json.loads(response.read(16 * 1024))["object"]["sha"]
    except (OSError, HTTPException, ValueError, KeyError, TypeError):
        return None
    if (isinstance(revision, str) and re.fullmatch(r"[0-9a-f]{40}", revision)
            and revision != repo["revision"]):
        return revision
    return None


def check_upstream(catalog: Path, result: Path) -> None:
    """Record pending revisions only. The worker never downloads skill files."""
    repositories = json.loads(catalog.read_text("utf-8"))["repositories"]
    with ThreadPoolExecutor(max_workers=5) as workers:
        revisions = workers.map(_new_revision, repositories.values())
        pending = {name: revision for name, revision in zip(repositories, revisions) if revision}
    write_atomic(result, json.dumps(pending, sort_keys=True) + "\n")
