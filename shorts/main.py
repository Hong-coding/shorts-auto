"""파이프라인 진입점: 주제 하나 → 업로드 직전의 9:16 mp4 + 게시 정보

사용법:
    python -m shorts "아침 커피 마시기 좋은 시간"
    python -m shorts "주제" --demo          # API 키 없이 전체 흐름만 확인
"""
import argparse
import json
import re
import time
from datetime import datetime

from . import editor, footage, planner, tts
from .util import ROOT, load_env, log


def main() -> None:
    parser = argparse.ArgumentParser(description="주제 → 쇼츠 영상 자동 생성 (업로드 직전까지)")
    parser.add_argument("topic", help="영상 주제")
    parser.add_argument("--scenes", type=int, default=6, help="장면 수 (기본 6)")
    parser.add_argument("--seconds", type=int, default=40, help="목표 길이(초, 기본 40)")
    parser.add_argument("--voice", default="ko-KR-SunHiNeural",
                        help="edge-tts 음성 (남성: ko-KR-InJoonNeural)")
    parser.add_argument("--rate", default="+10%", help="말하기 속도 (예: +0%%, +15%%)")
    parser.add_argument("--demo", action="store_true", help="LLM 대신 고정 데모 대본 사용")
    parser.add_argument("--no-motion", action="store_true",
                        help="Ken Burns 확대·이동과 그라데이션 배경 끄기 (처리 시간 단축)")
    parser.add_argument("--transition", default="fade",
                        help="장면 전환: fade, slideup, smoothleft, circleopen 등 FFmpeg xfade 효과 이름, 또는 none")
    args = parser.parse_args()

    load_env()
    started = last = time.time()

    def lap(step: str) -> None:
        # 단계별 소요 시간: 어느 단계가 느린지 바로 보이게 한다
        nonlocal last
        now = time.time()
        log(step, f"{now - last:.1f}초")
        last = now

    # 결과물은 실행마다 output/<시각>_<주제>/ 폴더에 모은다
    slug = re.sub(r"[^\w가-힣]+", "_", args.topic)[:30].strip("_")
    workdir = ROOT / "output" / f"{datetime.now():%Y%m%d_%H%M%S}_{slug}"
    workdir.mkdir(parents=True)

    # ①② 기획·대본
    script = planner.make_script(args.topic, args.scenes, args.seconds, args.demo)
    (workdir / "script.json").write_text(
        json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    log("기획", f"제목: {script['title']} / 장면 {len(script['scenes'])}개")
    lap("기획")

    # ③ 음성
    durs = tts.synthesize(script["scenes"], workdir, args.voice, args.rate)
    lap("음성")

    # ④ 소스 수집
    sources = footage.collect(script["scenes"], workdir)
    lap("소스")

    # ⑤ 편집
    final = editor.render(script["scenes"], sources, durs, workdir,
                          motion=not args.no_motion, transition=args.transition)

    # ⑥ 업로드는 사람이 확인 후 진행: 붙여넣을 게시 정보만 만든다
    (workdir / "upload.txt").write_text(
        f"{script['title']}\n\n{script.get('caption', '')}\n\n{' '.join(script.get('hashtags', []))}\n",
        encoding="utf-8")

    log("완료", f"{final}  ({time.time() - started:.0f}초 소요)")
    log("완료", f"게시 정보: {workdir / 'upload.txt'}")


if __name__ == "__main__":
    main()
