"""자막 타이밍 정렬: Whisper 단어 타임스탬프로 자막 조각이 실제로 들리는 시각을 구한다.

자막 '글자'는 대본 원문을 그대로 쓰고, Whisper에서는 '시각'만 가져온다.
Whisper는 한국어를 종종 틀리게 받아 적기 때문에(예: "3초" → "삼 초") 인식 결과를 그대로
자막으로 쓰면 오타가 생긴다. 대신 대본과 인식 결과를 글자 단위로 서열 정렬(difflib)한다.

  대본  : 오후늦게마시면잠들기 | 어려울수있어요
  인식  : 오후늦게마시면잠들기   어려울수있어요comparabletoafront這麼   ← 끝은 Whisper가 지어낸 말
  짝지어진 글자만 쓰므로 지어낸 말·잘못 들은 글자는 시각 계산에서 빠진다.
  자막 조각의 시작 = 조각 안에서 짝지어진 첫 글자의 시작 시각, 끝 = 마지막 글자의 끝 시각.

openai-whisper가 없거나, 인식 결과가 비거나, 대본과 절반도 맞지 않으면 None을 돌려주고
editor.py가 글자 수 비율로 대체한다.
"""
import difflib
import json
import os
from pathlib import Path

from .util import log, run

GAP = 0.5        # 장면 음성을 이어 붙일 때 사이에 넣는 무음(초). 장면 경계에서 단어가 섞이지 않게 한다
TAIL = 0.3       # 마지막 조각이 말 끝난 직후 바로 사라지지 않도록 남겨 두는 시간(초)
MIN_MATCH = 0.5  # 대본 글자 중 이 비율 이상이 인식 결과와 짝지어져야 Whisper 시각을 믿는다


def _norm(text: str) -> str:
    """공백·문장부호를 빼고 글자만 남긴다(한글 음절은 isalnum이 True)."""
    return "".join(ch for ch in text if ch.isalnum())


def _char_timeline(words: list[dict]) -> list[tuple[float, float]]:
    """인식된 단어의 시간 구간을 글자 수로 균등 분할해 글자별 (시작, 끝) 목록을 만든다."""
    timeline = []
    for w in words:
        chars = _norm(w["word"])
        if not chars:
            continue
        step = max(w["end"] - w["start"], 0.0) / len(chars)
        timeline += [(w["start"] + step * k, w["start"] + step * (k + 1)) for k in range(len(chars))]
    return timeline


def _map_chunks(chunks: list[str], recognized: str, timeline: list[tuple[float, float]],
                adur: float) -> list[tuple[float, float]] | None:
    script = "".join(_norm(c) for c in chunks)
    if not script or not timeline:
        return None
    # 대본 글자 ↔ 인식 글자를 서열 정렬한다. 인식 결과에만 있는 글자(Whisper가 지어낸 말,
    # 잘못 들은 글자)는 짝이 없어서 시각 계산에서 자연스럽게 빠진다.
    matcher = difflib.SequenceMatcher(None, script, recognized, autojunk=False)
    pair = {}
    for block in matcher.get_matching_blocks():
        for k in range(block.size):
            pair[block.a + k] = block.b + k
    if len(pair) < len(script) * MIN_MATCH:
        return None  # 거의 못 맞췄다면 인식이 엉뚱한 것이므로 글자 수 비율이 낫다

    times, a = [], 0
    for c in chunks:
        b = a + len(_norm(c))
        hit = [pair[k] for k in range(a, b) if k in pair]
        times.append([timeline[hit[0]][0], timeline[hit[-1]][1]] if hit else None)
        a = b
    # 짝이 하나도 없는 조각(통째로 잘못 들은 경우)은 앞뒤 조각 사이에 끼워 넣는다
    for j, t in enumerate(times):
        if t is None:
            prev_end = times[j - 1][1] if j > 0 else 0.0
            nxt = next((x[0] for x in times[j + 1:] if x), adur)
            times[j] = [prev_end, max(prev_end, nxt)]
    # 조각 사이 짧은 숨(쉼)에 자막이 깜빡이지 않도록 다음 조각 시작까지 이어 둔다
    for j in range(len(times) - 1):
        times[j][1] = max(times[j][1], times[j + 1][0])
    times[-1][1] = min(adur, times[-1][1] + TAIL)
    return [(round(s, 3), round(e, 3)) for s, e in times]


def chunk_timings(scene_chunks: list[list[str]], scene_texts: list[str],
                  audio_paths: list[Path], audio_durs: list[float], workdir: Path) -> list | None:
    """장면마다 [(시작, 끝), ...](장면 시작 기준 초) 또는 None 목록을 돌려준다.
    Whisper를 아예 쓸 수 없으면 None 하나를 돌려준다."""
    if os.environ.get("SUBTITLE_TIMING", "whisper").lower() != "whisper":
        return None
    try:
        import whisper  # torch를 함께 불러와 무거우므로 필요할 때만 import
    except ImportError:
        log("자막", "openai-whisper가 없어 글자 수 비율로 타이밍을 정합니다.")
        return None

    name = os.environ.get("WHISPER_MODEL", "base")
    log("자막", f"Whisper({name}) 모델로 타이밍 정렬 중...")
    model = whisper.load_model(name)

    # Whisper는 입력을 30초 창 단위로 처리해서, 4초짜리 장면도 30초 분량의 계산을 한다.
    # 장면 음성을 사이에 무음(GAP)을 두고 한 파일로 이어 한 번에 인식한 뒤 장면별로 나눈다.
    lengths = [adur + GAP for adur in audio_durs]
    offsets = [sum(lengths[:i]) for i in range(len(lengths))]
    joined = workdir / "align_input.wav"
    inputs, graph = [], []
    for i, (path, length) in enumerate(zip(audio_paths, lengths)):
        inputs += ["-i", str(path)]
        # atrim+apad(whole_dur): 각 구간 길이를 정확히 맞춰야 장면 경계(offsets)가 어긋나지 않는다
        graph.append(f"[{i}:a]aresample=16000,atrim=0:{length:.3f},apad=whole_dur={length:.3f}[s{i}]")
    graph.append("".join(f"[s{i}]" for i in range(len(lengths))) + f"concat=n={len(lengths)}:v=0:a=1[out]")
    try:
        run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(graph),
             "-map", "[out]", "-ac", "1", str(joined)])
        out = model.transcribe(
            str(joined), language="ko", word_timestamps=True,
            fp16=False,                          # CPU에서는 fp16을 쓸 수 없어 경고가 나므로 끈다
            initial_prompt=" ".join(scene_texts),  # 대본을 힌트로 주면 인식이 정확해져 정렬도 좋아진다
            temperature=0,                       # 결과가 미심쩍을 때 온도를 올려 다시 돌리는 재시도를 끈다(느려짐 방지)
            condition_on_previous_text=False,
        )
        all_words = [w for seg in out.get("segments", []) for w in seg.get("words", [])]
    except Exception as e:
        log("자막", f"인식 실패 → 글자 수 비율 ({type(e).__name__})")
        return None

    result, debug = [], []
    for i, (chunks, adur) in enumerate(zip(scene_chunks, audio_durs)):
        # 단어의 가운데 시각이 들어가는 구간의 장면으로 나누고, 장면 시작 기준 시각으로 바꾼다
        lo, hi = offsets[i], offsets[i] + lengths[i]
        words = [{"word": w["word"], "start": max(w["start"] - lo, 0.0), "end": min(w["end"] - lo, adur)}
                 for w in all_words if lo <= (w["start"] + w["end"]) / 2 < hi]
        recognized = "".join(_norm(w["word"]) for w in words)
        times = _map_chunks(chunks, recognized, _char_timeline(words), adur)
        if times is None:
            log("자막", f"장면 {i + 1} 대본과 인식 결과가 맞지 않음 → 글자 수 비율")
        result.append(times)
        debug.append({"scene": i + 1, "recognized": "".join(w["word"] for w in words).strip(),
                      "chunks": [{"text": c, "start": s, "end": e}
                                 for c, (s, e) in zip(chunks, times or [])]})

    # 원문과 인식 결과를 나란히 남겨 두면 타이밍이 어긋날 때 원인을 찾기 쉽다
    (workdir / "align.json").write_text(json.dumps(debug, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
