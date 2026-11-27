"""③ 음성: 장면별 내레이션을 mp3로 만든다.

edge-tts(Microsoft Edge 낭독 음성)는 키 없이 쓸 수 있어 시작용으로 적합하다.
비공식 엔드포인트라 언제든 막힐 수 있으므로, 실패하면 무음으로 대체해
파이프라인이 끝까지 돌도록 한다. 상업용이면 OpenAI TTS·ElevenLabs 등 유료 API로 교체를 권한다.
"""
import asyncio
from pathlib import Path

from .util import log, media_duration, run


async def _edge_tts(text: str, voice: str, rate: str, out: Path) -> None:
    import edge_tts  # 설치가 안 되어 있어도 무음 대체가 가능하도록 지연 import

    await edge_tts.Communicate(text, voice, rate=rate).save(str(out))


def _silence(seconds: float, out: Path) -> None:
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
         "-t", f"{seconds:.2f}", "-q:a", "9", str(out)])


def synthesize(scenes: list[dict], workdir: Path, voice: str, rate: str) -> list[float]:
    """장면마다 audio_XX.mp3를 만들고 각 길이(초)를 돌려준다."""
    durations = []
    for i, scene in enumerate(scenes):
        out = workdir / f"audio_{i:02d}.mp3"
        try:
            asyncio.run(_edge_tts(scene["text"], voice, rate, out))
        except Exception as e:  # 네트워크 차단·모듈 미설치 등
            est = max(2.0, len(scene["text"]) * 0.15)
            log("음성", f"장면 {i + 1} TTS 실패 → 무음 {est:.1f}초로 대체 ({type(e).__name__})")
            _silence(est, out)
        durations.append(media_duration(out))
    log("음성", f"{len(scenes)}개 장면, 총 {sum(durations):.1f}초")
    return durations
