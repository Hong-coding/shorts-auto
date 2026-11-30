"""⑤ 편집: 장면 클립 + 음성 → 장면 전환으로 잇기 → 자막 입히기 → (BGM 섞기) → final.mp4

전부 FFmpeg 명령으로 처리한다. 사람이 프리미어에서 하던 일을 단계별로 옮긴 것:
  1) 장면 클립 만들기   : 소스 영상을 1080x1920으로 꽉 채워 자르고(crop), 천천히 확대·이동(Ken Burns),
                          음성 길이만큼 자름. 소스가 없으면 움직이는 그라데이션 배경
  2) 잇기 + 자막 + BGM  : xfade로 장면 전환을 넣어 잇고, ass 필터로 자막을 굽고, BGM을 섞어 한 번에 인코딩
  자막 시각은 Whisper로 맞춘다(align.py).
"""
import time
from pathlib import Path

from . import align
from .util import ROOT, log, run

W, H, FPS = 1080, 1920, 30
PAD = 0.3            # 장면 끝 숨 고르기(초). 장면 전환은 이 무음 구간 위에서 일어난다
TRANSITION_SEC = 0.25  # 장면 전환 길이. PAD보다 짧아야 다음 장면의 말이 전환 중에 시작되지 않는다
ZOOM = 0.10          # Ken Burns 확대 폭(1.0 → 1.1배)

# 장면마다 돌아가며 쓰는 움직임. 같은 움직임이 연속되면 단조로워서 번갈아 쓴다
MOTIONS = ["zoom_in", "pan_up", "zoom_out", "pan_down"]

# 그라데이션 배경의 어두운 짝 색(FALLBACK_COLORS와 같은 순서가 아니어도 된다)
DARK = "0x0a1424"


def _frames(sec: float) -> int:
    return max(1, round(sec * FPS))


def scene_starts(durs: list[float], transition: float) -> list[float]:
    """최종 영상에서 각 장면이 시작하는 시각. 전환마다 앞 장면과 transition초씩 겹친다."""
    starts, t = [], 0.0
    for d in durs:
        starts.append(round(t, 3))
        t += d - transition
    return starts


def _kenburns(motion: str, frames: int) -> str:
    """zoompan 필터 문자열. d=1이면 입력 프레임 하나당 출력 프레임 하나라 영상 소스에도 쓸 수 있다.
    on = 출력 프레임 번호(0부터), p = 진행률(0→1)."""
    p = f"on/{max(frames - 1, 1)}"
    center_x = "iw/2-iw/zoom/2"
    center_y = "ih/2-ih/zoom/2"
    if motion == "zoom_in":
        z, x, y = f"1+{ZOOM}*{p}", center_x, center_y
    elif motion == "zoom_out":
        z, x, y = f"1+{ZOOM}*(1-{p})", center_x, center_y
    elif motion == "pan_up":      # 확대한 상태로 아래에서 위로 훑기
        z, x, y = f"1+{ZOOM}", center_x, f"(ih-ih/zoom)*(1-{p})"
    else:                         # pan_down: 위에서 아래로 훑기
        z, x, y = f"1+{ZOOM}", center_x, f"(ih-ih/zoom)*{p}"
    return f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS}"


def _scene_clip(i: int, source: dict, audio: Path, dur: float, workdir: Path, motion: bool) -> Path:
    out = workdir / f"scene_{i:02d}.mp4"
    frames = _frames(dur)
    if "path" in source:
        # -stream_loop -1: 소스가 음성보다 짧으면 반복 재생
        video_in = ["-stream_loop", "-1", "-i", str(source["path"])]
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
        if motion:
            # zoompan은 자르는 위치를 정수 픽셀로 반올림해 확대가 계단처럼 떨린다.
            # 2배로 키운 뒤 처리하면 반올림 오차가 절반이 되어 움직임이 부드러워진다
            vf += f",scale={W * 2}:{H * 2}," + _kenburns(MOTIONS[i % len(MOTIONS)], frames)
        vf += ",setsar=1"
    elif motion:
        # 단색은 확대해도 달라 보이지 않으므로, 색이 천천히 흐르는 그라데이션으로 대신한다
        video_in = ["-f", "lavfi", "-i",
                    f"gradients=s={W}x{H}:r={FPS}:c0={source['color']}:c1={DARK}:"
                    f"nb_colors=2:speed=0.015:seed={i + 1}"]
        vf = "setsar=1"
    else:
        video_in = ["-f", "lavfi", "-i", f"color=c={source['color']}:s={W}x{H}:r={FPS}"]
        vf = "setsar=1"
    run(["ffmpeg", "-y", *video_in, "-i", str(audio),
         "-frames:v", str(frames), "-vf", vf,
         # apad + -t: 음성이 끝난 뒤 무음을 채워 영상 길이와 정확히 맞춘다
         "-af", "apad", "-t", f"{frames / FPS:.3f}", "-map", "0:v", "-map", "1:a",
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


def _write_ass(scenes: list[dict], audio_durs: list[float], starts: list[float], path: Path) -> None:
    """장면별 자막 조각의 시각을 Whisper로 정렬하고(align.py), 안 되면 글자 수 비율로 정한다.
    starts는 최종 영상에서 각 장면이 시작하는 시각(장면 전환으로 겹치는 만큼 당겨진 값)."""
    scene_chunks = [_chunks(s["text"]) for s in scenes]
    audio_paths = [path.parent / f"audio_{i:02d}.mp3" for i in range(len(scenes))]
    timings = align.chunk_timings(scene_chunks, [s["text"] for s in scenes],
                                  audio_paths, audio_durs, path.parent)

    lines, aligned = [], 0
    for i, (chunks, adur, t) in enumerate(zip(scene_chunks, audio_durs, starts)):
        times = timings[i] if timings and timings[i] else None
        aligned += times is not None
        for c, (s, e) in zip(chunks, times or _ratio_times(chunks, adur)):
            lines.append(f"Dialogue: 0,{_ts(t + s)},{_ts(t + e)},Default,,0,0,0,,{c}")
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


def _join_graph(n: int, durs: list[float], transition: str, tsec: float) -> list[str]:
    """장면 n개를 잇는 filter_complex 조각들. 마지막 출력 라벨은 [vj], [aj].

    영상: xfade를 사슬로 이어 장면 사이를 tsec초 겹친다.
    오디오: 겹치는 tsec초는 앞 장면 끝의 무음(PAD)이므로 그만큼 잘라 내고 이어 붙인다.
            acrossfade를 쓰면 다음 장면 첫 음절이 페이드 인되어 작게 들리므로 쓰지 않는다."""
    parts = []
    if n == 1 or tsec <= 0:
        v_in = "".join(f"[{i}:v]" for i in range(n))
        parts.append(f"{v_in}concat=n={n}:v=1:a=0[vj]")
    else:
        starts = scene_starts(durs, tsec)
        prev = "[0:v]"
        for i in range(1, n):
            label = "[vj]" if i == n - 1 else f"[x{i}]"
            # offset: 앞 장면들이 이어진 영상에서 전환이 시작되는 시각 = 이번 장면의 시작 시각
            parts.append(f"{prev}[{i}:v]xfade=transition={transition}:duration={tsec}:"
                         f"offset={starts[i]:.3f}{label}")
            prev = label
    for i in range(n):
        keep = durs[i] - (tsec if i < n - 1 else 0)
        parts.append(f"[{i}:a]atrim=0:{keep:.3f},asetpts=PTS-STARTPTS[a{i}]")
    parts.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[aj]")
    return parts


def render(scenes: list[dict], sources: list[dict], audio_durs: list[float], workdir: Path,
           motion: bool = True, transition: str = "fade") -> Path:
    tsec = TRANSITION_SEC if transition != "none" and len(scenes) > 1 else 0.0

    # 1) 장면 클립. 길이는 프레임 단위로 맞춰 두어야 xfade 오프셋과 자막 시각이 어긋나지 않는다
    t0 = time.time()
    clips, durs = [], []
    for i, (src, adur) in enumerate(zip(sources, audio_durs)):
        dur = _frames(adur + PAD) / FPS
        clips.append(_scene_clip(i, src, workdir / f"audio_{i:02d}.mp3", dur, workdir, motion))
        durs.append(dur)
        log("편집", f"장면 {i + 1}/{len(scenes)} 클립 생성")

    # 2) 자막 파일 (장면 전환으로 당겨진 장면 시작 시각 기준)
    log("편집", f"장면 클립 {time.time() - t0:.1f}초")
    t0 = time.time()
    starts = scene_starts(durs, tsec)
    _write_ass(scenes, audio_durs, starts, workdir / "subs.ass")
    log("자막", f"{time.time() - t0:.1f}초")
    t0 = time.time()

    # 3) 잇기 + 자막 + BGM을 filter_complex 하나로 처리해 최종 인코딩을 한 번만 한다
    graph = _join_graph(len(clips), durs, transition, tsec)
    # Windows 경로의 드라이브 콜론(C:)이 필터 문법과 충돌하므로 cwd를 작업 폴더로 두고 상대 경로를 쓴다
    graph.append("[vj]ass=subs.ass[v]")
    cmd = ["ffmpeg", "-y"]
    for c in clips:
        cmd += ["-i", c.name]
    bgm = ROOT / "assets" / "bgm.mp3"
    if bgm.exists():
        cmd += ["-stream_loop", "-1", "-i", str(bgm)]
        graph.append(f"[{len(clips)}:a]volume=0.12[b];[aj][b]amix=inputs=2:duration=first[a]")
        audio_label = "[a]"
        log("편집", "assets/bgm.mp3를 배경음으로 섞습니다.")
    else:
        audio_label = "[aj]"
    if tsec:
        log("편집", f"장면 전환 '{transition}' {tsec}초, 움직임 {'켬' if motion else '끔'}")
    cmd += ["-filter_complex", ";".join(graph), "-map", "[v]", "-map", audio_label,
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "final.mp4"]
    run(cmd, cwd=workdir)
    log("편집", f"최종 인코딩 {time.time() - t0:.1f}초")
    return workdir / "final.mp4"
