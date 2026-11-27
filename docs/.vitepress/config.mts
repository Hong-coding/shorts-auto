import { defineConfig } from 'vitepress'

// GitHub Pages(프로젝트 페이지)는 /저장소이름/ 아래에서 서비스되므로 base를 환경 변수로 받습니다.
const base = process.env.WIKI_BASE ?? '/'

export default defineConfig({
  lang: 'ko-KR',
  title: 'shorts-auto 위키',
  description: '주제 한 줄로 쇼츠 영상을 자동 생성하는 파이프라인 — 구조·사용법·작업 내역',
  base,
  cleanUrls: true,
  lastUpdated: true,
  head: [['link', { rel: 'icon', href: `${base}favicon.svg` }]],
  markdown: { lineNumbers: true },
  themeConfig: {
    logo: '/favicon.svg',
    nav: [
      { text: '빠른 시작', link: '/guide/quickstart' },
      { text: '파이프라인', link: '/pipeline/' },
      { text: '작업 내역', link: '/log/worklog' },
      { text: 'GitHub', link: 'https://github.com/Hong-coding/shorts-auto' },
    ],
    sidebar: [
      {
        text: '시작하기',
        items: [
          { text: '프로젝트 개요', link: '/guide/overview' },
          { text: '빠른 시작', link: '/guide/quickstart' },
          { text: '설정(.env)과 옵션', link: '/guide/configuration' },
        ],
      },
      {
        text: '파이프라인',
        items: [
          { text: '전체 구조', link: '/pipeline/' },
          { text: '①② 기획·대본 (planner)', link: '/pipeline/planner' },
          { text: '③ 음성 (tts)', link: '/pipeline/tts' },
          { text: '④ 소스 수집 (footage)', link: '/pipeline/footage' },
          { text: '⑤ 편집·자막 (editor)', link: '/pipeline/editor' },
          { text: '⑥ 업로드', link: '/pipeline/upload' },
        ],
      },
      {
        text: '운영',
        items: [
          { text: '매일 자동 실행', link: '/guide/automation' },
          { text: '테스트', link: '/guide/testing' },
          { text: '문제 해결', link: '/guide/troubleshooting' },
          { text: '저작권·정책 주의 사항', link: '/guide/cautions' },
        ],
      },
      {
        text: '기록',
        items: [
          { text: '작업 내역', link: '/log/worklog' },
          { text: '로드맵', link: '/log/roadmap' },
        ],
      },
    ],
    outline: { level: [2, 3], label: '이 페이지 목차' },
    search: { provider: 'local' },
    editLink: {
      pattern: 'https://github.com/Hong-coding/shorts-auto/edit/main/docs/:path',
      text: 'GitHub에서 이 페이지 고치기',
    },
    lastUpdated: { text: '마지막 수정' },
    docFooter: { prev: '이전', next: '다음' },
    darkModeSwitchLabel: '다크 모드',
    sidebarMenuLabel: '메뉴',
    returnToTopLabel: '맨 위로',
  },
})
