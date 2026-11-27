"""① 기획 + ② 대본: LLM에게 주제를 주고 장면 단위 JSON 대본을 받는다.

핵심은 '자유 글'이 아니라 '구조화된 JSON'을 받는 것이다.
장면마다 내레이션(text)과 스톡 영상 검색어(keyword)를 같이 받아야
뒤 단계(음성·영상 수집·자막)가 사람 손 없이 이어진다.
"""
import json
import os
import re

import requests

from .util import log

PROMPT = """너는 틱톡/쇼츠 기획자다. 아래 주제로 세로형 짧은 영상 대본을 만든다.

주제: {topic}

규칙:
- 장면 {scenes}개, 전체 낭독 시간 약 {seconds}초 (한국어 1초 ≈ 6~7자)
- 첫 장면은 3초 안에 시선을 끄는 질문이나 놀라운 사실로 시작
- 마지막 장면은 짧은 마무리 + 팔로우 유도
- keyword는 Pexels 스톡 영상 검색용 **영어** 2~3단어 (구체적인 사물·장면)
- 사실이 불확실한 수치는 쓰지 않는다

아래 JSON만 출력한다. 설명이나 코드블록 없이.
{{
  "title": "영상 제목 (30자 이내)",
  "caption": "게시글 본문 1~2문장",
  "hashtags": ["#태그1", "#태그2", "#태그3"],
  "scenes": [
    {{"text": "내레이션 문장", "keyword": "english search words"}}
  ]
}}"""


def _call_openai(prompt: str) -> str:
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
        json={
            "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            "messages": [{"role": "user", "content": prompt}],
            # JSON 모드: 응답이 반드시 JSON 객체가 되도록 강제
            "response_format": {"type": "json_object"},
        },
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _call_anthropic(prompt: str) -> str:
    resp = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
        },
        json={
            "model": os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5"),
            "max_tokens": 2000,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=120,
    )
    resp.raise_for_status()
    return "".join(b.get("text", "") for b in resp.json()["content"])


def _demo_script(topic: str) -> dict:
    """API 키 없이도 파이프라인 전체를 돌려 볼 수 있게 하는 고정 대본."""
    return {
        "title": f"{topic} — 30초 정리",
        "caption": f"{topic}에 대해 30초 만에 알아봅니다. (데모 대본)",
        "hashtags": ["#쇼츠", "#자동화", "#데모"],
        "scenes": [
            {"text": "매일 아침 마시는 커피, 언제 마시는 게 가장 좋을까요?", "keyword": "coffee morning"},
            {"text": "일어나자마자 마시기보다 한두 시간 뒤가 좋다는 의견이 많습니다.", "keyword": "alarm clock wake up"},
            {"text": "오후 늦게 마시면 잠들기 어려울 수 있어요.", "keyword": "night bed insomnia"},
            {"text": "물도 함께 마셔 주면 더 좋습니다.", "keyword": "glass of water"},
            {"text": "여러분은 하루에 몇 잔 드시나요? 댓글로 알려 주세요!", "keyword": "people cafe talking"},
        ],
    }


def _parse_json(raw: str) -> dict:
    # 모델이 ```json 코드블록으로 감싸 보내는 경우가 있어 첫 { ~ 마지막 } 만 잘라낸다
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        raise ValueError(f"JSON을 찾을 수 없습니다: {raw[:200]}")
    data = json.loads(match.group(0))
    if not data.get("scenes"):
        raise ValueError("scenes가 비어 있습니다.")
    return data


def _provider() -> str:
    provider = os.environ.get("LLM_PROVIDER", "").lower()
    if provider:
        return provider
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    return "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "demo"


def broaden_keyword(text: str, keyword: str) -> str:
    """스톡 영상 검색 결과가 없을 때 더 일반적인 영어 검색어를 받는다.
    LLM을 못 쓰면 첫 단어만 남겨 범위를 넓힌다 ('korean street food' → 'korean')."""
    fallback = keyword.split()[0] if keyword.split() else "background"
    provider = _provider()
    if provider == "demo":
        return fallback
    prompt = (f"스톡 영상 사이트에서 '{keyword}'로 검색했지만 결과가 없었다.\n"
              f"장면 내레이션: {text}\n"
              "이 장면에 어울리면서 더 흔하고 일반적인 영어 검색어(1~2단어)를 하나만 출력하라. 다른 말은 쓰지 마라.")
    try:
        raw = _call_openai_text(prompt) if provider == "openai" else _call_anthropic(prompt)
        word = raw.strip().strip('"\'.').splitlines()[0][:40]
        return word or fallback
    except Exception:
        return fallback


def _call_openai_text(prompt: str) -> str:
    # 검색어처럼 짧은 글을 받을 때는 JSON 모드를 쓰지 않는다
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
        json={"model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
              "messages": [{"role": "user", "content": prompt}]},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def make_script(topic: str, scenes: int = 6, seconds: int = 40, demo: bool = False) -> dict:
    provider = "demo" if demo else _provider()

    if provider == "demo":
        log("기획", "API 키가 없어 데모 대본을 사용합니다 (주제는 제목에만 반영).")
        return _demo_script(topic)

    log("기획", f"{provider}로 대본 생성 중...")
    prompt = PROMPT.format(topic=topic, scenes=scenes, seconds=seconds)
    raw = _call_openai(prompt) if provider == "openai" else _call_anthropic(prompt)
    return _parse_json(raw)
