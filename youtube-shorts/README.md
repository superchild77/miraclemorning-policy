# 유튜브 쇼츠 5-스킬 자동화 팀

기획 → 대본 → 검수 → 제목·썸네일 → 편집을 **5개의 Claude Code 스킬**이 파일을 주고받으며 분업하고,
업로드 후에는 **댓글 키워드 자동 답장 봇**이 매시 20분에 돌아가는 구조입니다.

> 기본값(요청서의 빈칸을 아래로 채웠습니다. `channel/brand.md`만 고치면 전체가 따라 바뀝니다)
> - 채널 주제/타깃: 키즈 수영·물놀이 안전·아이 체력 — **4~10세 자녀를 둔 30~40대 부모**
> - 사용 환경: Claude Code (이 폴더를 열고 실행)
> - 영상 스타일: 텍스트·모션그래픽 중심 + 짧은 실사 B-roll (Remotion 코드 렌더링)

---

## 1. 폴더 구조

```
youtube-shorts/
├── README.md                     ← 지금 이 문서 (구조·흐름·사용법)
├── CLAUDE.md                     ← 파이프라인 공통 규칙 (모든 스킬이 따름)
├── channel/
│   └── brand.md                  ← 채널 설정: 타깃·톤·CTA·금지 표현 (단일 진실 소스)
├── .claude/skills/
│   ├── yt-source-finder/SKILL.md ← 1. 소재 찾기
│   ├── yt-scriptwriter/SKILL.md  ← 2. 대본 쓰기
│   ├── yt-script-review/SKILL.md ← 3. 대본 검수
│   ├── yt-publisher/SKILL.md     ← 4. 제목·썸네일
│   └── yt-editor/SKILL.md        ← 5. 화면·편집
├── tools/
│   └── trend_scan.py             ← 최근 14일 급등 쇼츠 수치 수집 (YouTube Data API)
├── episodes/
│   └── 20261201-swim-fear/       ← 에피소드 1개 = 폴더 1개 (스킬 산출물이 여기 쌓임)
│       ├── trend_raw.md          ← trend_scan.py 결과
│       ├── source.md             ← ①
│       ├── script_draft.md       ← ②
│       ├── review.md             ← ③ 비평 기록
│       ├── script_final.md       ← ③ 최종본
│       ├── publish_meta.md       ← ④
│       ├── storyboard.md         ← ⑤ 편집 컷 가이드
│       └── scenes.json           ← ⑤ Remotion 입력
├── remotion/                     ← scenes.json → 1080×1920 MP4 렌더링 템플릿
└── comment-bot/                  ← 댓글 키워드 자동 답장 (Python + GitHub Actions)
```

## 2. 데이터 전달 흐름

```mermaid
flowchart LR
    B[(channel/brand.md)] -.모든 단계가 참조.-> S1 & S2 & S3 & S4 & S5
    T[tools/trend_scan.py] --> R[trend_raw.md]
    R --> S1[/yt-source-finder/]
    S1 --> F1[source.md]
    F1 --> S2[/yt-scriptwriter/]
    S2 --> F2[script_draft.md]
    F2 --> S3[/yt-script-review/]
    S3 --> F3[review.md + script_final.md]
    F3 --> S4[/yt-publisher/]
    F3 --> S5[/yt-editor/]
    S4 --> F4[publish_meta.md]
    S5 --> F5[storyboard.md + scenes.json]
    F5 --> RM[remotion render → out.mp4]
    RM --> UP((업로드))
    F4 --> UP
    UP --> CB[comment-bot 매시 20분]
    F4 -. 키워드/링크 .-> CB
```

**전달 규칙 (CLAUDE.md에 고정)**
- 스킬은 **오직 파일로만** 대화합니다. 앞 단계 산출물이 없으면 멈추고 어떤 스킬을 먼저 돌려야 하는지 알려줍니다.
- 모든 산출물 맨 위에 `status: draft | approved` 헤더가 있고, **사람이 `approved`로 바꾼 파일만** 다음 단계가 사용합니다 (대표님 검수 게이트).
- ③ 검수 뒤에는 ④와 ⑤를 병렬로 돌려도 됩니다.

## 3. 사용법 (Claude Code)

```bash
cd youtube-shorts
claude                                    # 이 폴더에서 실행해야 스킬이 로드됩니다

# 0) (선택) 수치 근거 수집 — API 키 필요, comment-bot/README.md 2-1 참고
python tools/trend_scan.py --days 14 --out episodes/20261201-swim-fear/trend_raw.md

# 1~5) 스킬 실행 — 인자는 에피소드 폴더
/yt-source-finder episodes/20261201-swim-fear
/yt-scriptwriter  episodes/20261201-swim-fear
/yt-script-review episodes/20261201-swim-fear
/yt-publisher     episodes/20261201-swim-fear
/yt-editor        episodes/20261201-swim-fear

# 렌더링
cd remotion && npm install
npx remotion render ShortVideo out/swim-fear.mp4 --props=../episodes/20261201-swim-fear/scenes.json
```

## 4. 댓글 자동 답장

`comment-bot/README.md`에 기술 스택 비교, 추천안(GitHub Actions + Python, 월 0원), 초기 세팅 순서가 있습니다.

## 5. ⚠️ 이 저장소에 대해

이 폴더는 **공개 저장소(`miraclemorning-policy`, GitHub Pages로 개인정보처리방침을 서비스 중)** 의
작업 브랜치에 들어 있습니다. 운영 전에 **비공개 저장소로 옮기는 것을 권장**합니다.
- main에 병합하면 대본·브랜드 전략이 Pages URL로 공개될 수 있습니다.
- 공개 저장소의 예약 워크플로는 60일간 활동이 없으면 자동 중지됩니다.
- 현재 방침 페이지는 "댓글 본문 미수집 / 메시지 발송 없음"이라고 적혀 있어, 댓글 봇 운영과 맞지 않습니다
  (자세한 내용은 `comment-bot/README.md` 6절).
