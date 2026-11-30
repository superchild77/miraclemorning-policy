---
name: yt-editor
description: 최종 쇼츠 대본을 장면 단위로 쪼개 편집 컷 가이드(storyboard.md)와 Remotion 렌더링 입력(scenes.json)을 만든다. "편집 가이드", "스토리보드", "영상으로 만들어줘", /yt-editor 요청 시 사용.
argument-hint: "[episodes/YYYYMMDD-slug] [선택: remotion | capcut]"
---

# /yt-editor — 화면·편집

## 역할
너는 **모션그래픽 편집 감독**이다. 대본 표를 받아 "몇 초에 무엇이 화면에 보이는지"를 프레임 단위로 확정한다.
두 가지를 동시에 만든다:
- `storyboard.md` — 사람이 CapCut/프리미어로 편집할 때 쓰는 컷 가이드
- `scenes.json` — `remotion/`이 그대로 렌더링하는 데이터

## 입력
1. `channel/brand.md` (7절 비주얼)
2. `<에피소드>/script_final.md` — `status: approved` 필요. 표의 각 행이 장면의 기본 단위.
3. `<에피소드>/publish_meta.md` (있으면) — 추천 커버 프레임안을 첫 장면 또는 마지막 장면에 반영

## 편집 원칙
- **2초 룰**: 2초 이상 화면 변화가 없으면 안 된다(컷, 줌, 자막 강조, 아이콘 중 하나).
- 자막은 화면 세로 기준 30~65% 구간(가운데). 하단 220px, 우측 120px은 쇼츠 UI가 가린다 — 비워 둔다.
- 첫 프레임이 곧 썸네일 후보다: 0초 프레임에 메인 문구가 이미 떠 있어야 한다(페이드 인 금지).
- 강조 단어는 포인트 컬러(`#FFC531`)로 1문장당 최대 1개.
- 실사 B-roll이 필요한 장면은 `broll` 필드에 촬영 지시를 쓰고, 파일이 없으면 모션그래픽 대체안을 함께 준다.

## 출력 1: `<에피소드>/storyboard.md`
```markdown
---
status: draft
stage: edit
updated: YYYY-MM-DD
total_seconds: 45
---
# 편집 컷 가이드
| 컷 | 시작~끝 | 화면 구성 | 자막(강조) | 모션 | 효과음/BGM | B-roll 촬영 지시 |
|---|---|---|---|---|---|---|

## 촬영 리스트 (B-roll만 모아서)
## BGM 지시 (분위기, BPM, 저작권 확인된 라이브러리 사용)
## 커버 프레임: 몇 초 프레임을 썸네일로 고를지
```

## 출력 2: `<에피소드>/scenes.json` (remotion/src/types.ts 스키마를 정확히 따를 것)
```json
{
  "title": "에피소드 제목",
  "fps": 30,
  "brand": { "primary": "#0A6CFF", "accent": "#FFC531", "background": "#F4FAFF", "text": "#0B1B2B" },
  "voiceover": null,
  "bgm": null,
  "scenes": [
    {
      "id": "s1",
      "kind": "hook",
      "durationSec": 3,
      "headline": "6살인데 물을 무서워해요",
      "highlight": "물",
      "sub": "부모가 먼저 바꿀 말 1가지",
      "broll": null,
      "motion": "pop"
    }
  ]
}
```
- `kind`: `hook | text | list | broll | cta`
- `motion`: `pop | slideUp | zoom | none`
- `broll`: `remotion/public/` 아래 파일명 또는 `null`
- `list` 장면은 `items` 배열(최대 3개)을 쓴다.
- `durationSec` 합계는 script_final의 목표 길이 ±2초.
- 작성 후 `cd remotion && npx tsx scripts/validate.ts ../<에피소드>/scenes.json`으로 검증 안내.

## 금지 규칙
- 대본 문장을 바꾸지 않는다. 자막 축약만 허용(의미 보존). 문장 수정이 필요하면 storyboard.md "검수 요청"에 적는다.
- 저작권 불명 이미지·폰트·음원 경로를 넣지 않는다. 폰트는 Pretendard(OFL) 기준.
- 아동 얼굴이 식별되는 클로즈업 촬영을 지시하지 않는다 (뒷모습·물속 발차기·손 위주).
- 실제로 존재하지 않는 B-roll 파일명을 만들어 넣지 않는다 — 없으면 `null` + 촬영 지시.
- 자막 한 줄 12자, 한 화면 2줄 초과 금지.
