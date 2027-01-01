import hashlib
import json
import os
import re
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path


def now():
    return datetime.now(UTC).isoformat()


def digest(path: Path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _patiently(action):
    """Windows refuses to replace a file while another process reads it, and to open it during the replacement.

    Without the wait, asking for a job's state at the wrong moment made the worker record a finished job as failed.
    """
    deadline = time.monotonic() + 5
    while True:
        try:
            return action()
        except PermissionError:
            if os.name != "nt" or time.monotonic() > deadline:
                raise
            time.sleep(0.01)


def read_json(path: Path):
    return json.loads(_patiently(lambda: path.read_text(encoding="utf-8-sig")))


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    _patiently(lambda: os.replace(temporary, path))


def resolve(root: Path, value: str):
    path = Path(value).expanduser()
    return (path if path.is_absolute() else root / path).resolve()


def job_path(root: Path, job_id: str):
    if not re.fullmatch(r"j[a-f0-9]{24}", job_id):
        raise ValueError("Invalid job ID")
    return root / ".assets/jobs" / (job_id + ".json")


def new_revision(root: Path, name: str):
    revision = "r" + datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:8]
    path = root / ".assets/audio" / name / revision
    path.mkdir(parents=True, exist_ok=False)
    return path
