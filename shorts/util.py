"""공통 유틸: .env 로딩, 외부 명령(ffmpeg/ffprobe) 실행."""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env(path: Path = ROOT / ".env") -> None:
    """python-dotenv 의존성을 피하려고 KEY=VALUE 형식만 직접 읽는다.
    이미 설정된 환경변수가 있으면 덮어쓰지 않는다."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def run(cmd: list[str], cwd: Path | None = None) -> None:
    """ffmpeg 등을 실행하고, 실패하면 stderr 끝부분을 보여 준다."""
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"명령 실패: {' '.join(cmd[:3])} ...\n{result.stderr[-1500:]}")


def media_duration(path: Path) -> float:
    """ffprobe로 오디오/영상 길이(초)를 구한다."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def log(step: str, msg: str) -> None:
    print(f"[{step}] {msg}", flush=True)
