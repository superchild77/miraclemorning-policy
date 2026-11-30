# Remotion 쇼츠 템플릿

`scenes.json`(→ /yt-editor 스킬 산출물)을 1080×1920 / 30fps MP4로 렌더링합니다.

```bash
npm install
npm run validate -- ../episodes/<에피소드>/scenes.json   # 스키마·길이·파일 존재 검사
npm run studio                                            # 브라우저 미리보기 (샘플 데이터)
npx remotion render ShortVideo out/ep.mp4 --props=../episodes/<에피소드>/scenes.json
```

- B-roll·내레이션·BGM 파일은 `public/`에 넣고 scenes.json에는 파일명만 적습니다.
- **폰트**: 현재는 시스템 한글 폰트로 대체됩니다. brand.md의 Pretendard를 쓰려면
  `Pretendard-ExtraBold.woff2` 등을 `public/fonts/`에 넣고 `@remotion/fonts`의 `loadFont()`로 불러오세요(OFL 라이선스).
- 라이선스: Remotion은 개인·직원 3명 이하 회사는 무료, 그 이상은 회사 라이선스가 필요합니다(remotion.dev/license 확인).
