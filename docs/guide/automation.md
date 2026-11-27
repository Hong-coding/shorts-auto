# 매일 자동 실행

## 주제 목록에서 하나씩 만들기

주제를 한 줄에 하나씩 적은 `topics.txt`를 만들고, 배치 파일로 첫 줄을 주제로 씁니다.

```bat
:: run_daily.bat — topics.txt의 첫 줄을 주제로 영상을 만들고, 쓴 주제는 목록에서 뺍니다
@echo off
cd /d D:\workspace\shorts-auto
set /p TOPIC=<topics.txt
if "%TOPIC%"=="" exit /b 0
.venv\Scripts\python -m shorts "%TOPIC%" >> output\run.log 2>&1
more +1 topics.txt > topics.tmp && move /y topics.tmp topics.txt >nul
```

## Windows 작업 스케줄러에 등록

매일 오전 7시에 실행하는 예시입니다.

```bat
schtasks /create /tn "shorts-auto daily" /tr "D:\workspace\shorts-auto\run_daily.bat" /sc daily /st 07:00
```

등록 확인과 삭제는 다음과 같습니다.

```bat
schtasks /query /tn "shorts-auto daily"
schtasks /delete /tn "shorts-auto daily" /f
```

::: warning PC가 켜져 있어야 합니다
작업 스케줄러는 PC가 켜져 있고 로그인되어 있을 때 실행됩니다. 절전 상태에서도 실행하려면 작업 속성에서 "작업을 실행하기 위해 컴퓨터의 절전 모드 종료"를 켭니다.
:::

## 주제까지 자동으로

주제 자체도 LLM에게 "오늘 올릴 쇼츠 주제 5개를 추천해 줘"로 받아 `topics.txt`에 채우면 기획까지 자동이 됩니다.

다만 완전 자동은 영상이 비슷해지기 쉽고, 틀린 정보가 그대로 게시될 위험이 있습니다.
**주제 선정과 최종 확인에 사람이 한 번 개입하는 구성**을 권합니다.
