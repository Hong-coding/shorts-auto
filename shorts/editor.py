"""⑤ 편집: 장면 클립 + 음성 → 이어 붙이기 → 자막 입히기 → (BGM 섞기) → final.mp4

전부 FFmpeg 명령으로 처리한다. 사람이 프리미어에서 하던 일을 단계별로 옮긴 것:
  1) 장면 클립 만들기   : 소스 영상을 1080x1920으로 꽉 채워 자르고(crop), 음성 길이만큼 자름
  2) 이어 붙이기        : concat demuxer (재인코딩 없이 빠르게)
  3) 자막              : 장면 문장을 짧게 쪼개고 Whisper로 시각을 맞춰(align.py) ASS 파일 생성 → ass 필터로 굽기
  4) BGM               : assets/bgm.mp3가 있으면 작게 깔아서 내레이션과 섞기
"""
from pathlib import Path

from . import align
from .util import ROOT, log, run

W, H, FPS = 1080, 1920, 30
PAD = 0.3  # 장면 사이 숨 고르기(초)


def _scene_clip(i: int, source: dict, audio: Path, dur: float, workdir: Path) -> Path:
    out = workdir / f"scene_{i:02d}.mp4"
    if "path" in source:
        # -stream_loop -1: 소스가 음성보다 짧으면 반복 재생
        video_in = ["-stream_loop", "-1", "-i", str(source["path"])]
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1"
    else:
        video_in = ["-f", "lavfi", "-i", f"color=c={source['color']}:s={W}x{H}:r={FPS}"]
        vf = "setsar=1"
    run(["ffmpeg", "-y", *video_in, "-i", str(audio),
         "-t", f"{dur:.3f}", "-vf", vf,
         # apad: 음성이 끝난 뒤 PAD만큼 무음을 채워 영상 길이와 맞춘다
         "-af", "apad", "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", str(out)])
    return out


def _chunks(text: str, limit: int = 14) -> list[str]:
    """화면에 한 번에 보일 자막 조각으로 자른다(어절 기준, 약 limit자)."""
    parts, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > limit:
            parts.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        parts.append(cur)
    return parts


def _ts(sec: float) -> str:
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _ratio_times(chunks: list[str], adur: float) -> list[tuple[float, float]]:
    """Whisper를 못 쓸 때의 대체: 장면 음성 길이를 글자 수 비율로 나눈다."""
    total = sum(len(c) for c in chunks) or 1
    times, cur = [], 0.0
    for c in chunks:
        d = adur * len(c) / total
        times.append((cur, cur + d))
        cur += d
    return times


def _write_ass(scenes: list[dict], audio_durs: list[float], path: Path) -> None:
    """장면별 자막 조각의 시각을 Whisper로 정렬하고(align.py), 안 되면 글자 수 비율로 정한다."""
    scene_chunks = [_chunks(s["text"]) for s in scenes]
    audio_paths = [path.parent / f"audio_{i:02d}.mp3" for i in range(len(scenes))]
    timings = align.chunk_timings(scene_chunks, [s["text"] for s in scenes],
                                  audio_paths, audio_durs, path.parent)

    lines, t, aligned = [], 0.0, 0
    for i, (chunks, adur) in enumerate(zip(scene_chunks, audio_durs)):
        times = timings[i] if timings and timings[i] else None
        aligned += times is not None
        for c, (s, e) in zip(chunks, times or _ratio_times(chunks, adur)):
            lines.append(f"Dialogue: 0,{_ts(t + s)},{_ts(t + e)},Default,,0,0,0,,{c}")
        t += adur + PAD
    if timings:
        log("자막", f"Whisper 정렬 {aligned}/{len(scenes)}개 장면 (나머지는 글자 수 비율)")

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Malgun Gothic,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,6,2,2,60,60,520,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def render(scenes: list[dict], sources: list[dict], audio_durs: list[float], workdir: Path) -> Path:
    # 1) 장면 클립
    clips = []
    for i, (src, adur) in enumerate(zip(sources, audio_durs)):
        clips.append(_scene_clip(i, src, workdir / f"audio_{i:02d}.mp3", adur + PAD, workdir))
        log("편집", f"장면 {i + 1}/{len(scenes)} 클립 생성")

    # 2) 이어 붙이기 (모든 클립 코덱·해상도가 같으므로 -c copy 가능)
    (workdir / "concat.txt").write_text(
        "".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt",
         "-c", "copy", "joined.mp4"], cwd=workdir)

    # 3) 자막 + 4) BGM
    _write_ass(scenes, audio_durs, workdir / "subs.ass")
    bgm = ROOT / "assets" / "bgm.mp3"
    # Windows 경로의 드라이브 콜론(C:)이 필터 문법과 충돌하므로 cwd를 작업 폴더로 두고 상대 경로를 쓴다
    cmd = ["ffmpeg", "-y", "-i", "joined.mp4"]
    if bgm.exists():
        cmd += ["-stream_loop", "-1", "-i", str(bgm),
                "-filter_complex",
                "[0:v]ass=subs.ass[v];[1:a]volume=0.12[b];[0:a][b]amix=inputs=2:duration=first[a]",
                "-map", "[v]", "-map", "[a]"]
        log("편집", "assets/bgm.mp3를 배경음으로 섞습니다.")
    else:
        cmd += ["-vf", "ass=subs.ass", "-map", "0:v", "-map", "0:a"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "final.mp4"]
    run(cmd, cwd=workdir)
    return workdir / "final.mp4"
