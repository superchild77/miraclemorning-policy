import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Series,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import type { Badge as BadgeProps, Brand, EpisodeProps, Motion, Scene } from "./types";

// 쇼츠 UI(하단 제목·우측 버튼)에 가리는 영역은 비워 둡니다.
const SAFE = { top: 160, bottom: 260, left: 70, right: 150 };
const FONT = "'Pretendard', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif";

const useMotion = (motion: Motion = "pop") => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  // 첫 장면 0프레임이 썸네일 후보이므로 opacity는 항상 1에서 시작합니다(페이드 인 없음).
  const s = spring({ frame, fps, config: { damping: 14, stiffness: 180 } });
  switch (motion) {
    case "pop":
      return { transform: `scale(${interpolate(s, [0, 1], [0.92, 1])})` };
    case "slideUp":
      return { transform: `translateY(${interpolate(s, [0, 1], [60, 0])}px)` };
    case "zoom":
      return { transform: `scale(${interpolate(frame, [0, 90], [1, 1.08], { extrapolateRight: "clamp" })})` };
    default:
      return {};
  }
};

// 어두운 배경: 강조 단어를 포인트 컬러 글자로 / 밝은 배경: 형광펜처럼 포인트 컬러 밑칠 (대비 확보)
const Highlighted: React.FC<{ text: string; word?: string | null; color: string; marker?: boolean }> = ({
  text,
  word,
  color,
  marker,
}) => {
  if (!word || !text.includes(word)) return <>{text}</>;
  const [before, ...rest] = text.split(word);
  return (
    <>
      {before}
      {marker ? (
        <span style={{ background: `linear-gradient(transparent 55%, ${color} 55%)`, padding: "0 4px" }}>{word}</span>
      ) : (
        <span style={{ color }}>{word}</span>
      )}
      {rest.join(word)}
    </>
  );
};

const Background: React.FC<{ scene: Scene; brand: Brand }> = ({ scene, brand }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const durationInFrames = Math.max(1, Math.round(scene.durationSec * fps)); // 장면 길이 기준
  // 사진 장면: 천천히 확대(켄 번즈)해 정지 사진에도 움직임을 줌
  const kenBurns = `scale(${interpolate(frame, [0, durationInFrames], [1.0, 1.12], { extrapolateRight: "clamp" })})`;
  if (scene.broll) {
    const src = staticFile(scene.broll);
    const isVideo = /\.(mp4|mov|webm)$/i.test(scene.broll);
    return (
      <AbsoluteFill>
        {isVideo ? (
          <OffthreadVideo src={src} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
        ) : (
          <Img src={src} style={{ width: "100%", height: "100%", objectFit: "cover", transform: kenBurns }} />
        )}
        <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.15), rgba(0,0,0,.55))" }} />
      </AbsoluteFill>
    );
  }
  const bg = scene.kind === "hook" || scene.kind === "cta" ? brand.primary : brand.background;
  return <AbsoluteFill style={{ backgroundColor: bg }} />;
};

const SceneView: React.FC<{ scene: Scene; brand: Brand }> = ({ scene, brand }) => {
  const style = useMotion(scene.motion);
  const dark = Boolean(scene.broll) || scene.kind === "hook" || scene.kind === "cta";
  const fg = dark ? "#FFFFFF" : brand.text;

  return (
    <AbsoluteFill style={{ fontFamily: FONT }}>
      <Background scene={scene} brand={brand} />
      <AbsoluteFill
        style={{
          padding: `${SAFE.top}px ${SAFE.right}px ${SAFE.bottom}px ${SAFE.left}px`,
          justifyContent: "center",
          gap: 36,
          ...style,
        }}
      >
        <div style={{ fontSize: scene.kind === "hook" ? 96 : 80, fontWeight: 800, lineHeight: 1.25, color: fg, wordBreak: "keep-all" }}>
          <Highlighted text={scene.headline} word={scene.highlight} color={brand.accent} marker={!dark} />
        </div>

        {scene.kind === "list" && scene.items && (
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            {scene.items.slice(0, 3).map((item, i) => (
              <div key={i} style={{ fontSize: 56, fontWeight: 600, color: fg, display: "flex", gap: 20 }}>
                <span style={{ color: brand.accent }}>{i + 1}</span>
                <span style={{ wordBreak: "keep-all" }}>{item}</span>
              </div>
            ))}
          </div>
        )}

        {scene.sub && (
          <div style={{ fontSize: 52, fontWeight: 500, color: fg, opacity: 0.9, wordBreak: "keep-all" }}>{scene.sub}</div>
        )}

        {scene.kind === "cta" && (
          <div
            style={{
              alignSelf: "flex-start",
              background: brand.accent,
              color: brand.text,
              fontSize: 54,
              fontWeight: 800,
              padding: "18px 36px",
              borderRadius: 20,
            }}
          >
            댓글로 남겨주세요 ↓
          </div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Badge: React.FC<BadgeProps> = ({ text, background, color }) => (
  <div
    style={{
      position: "absolute",
      top: 90,
      left: SAFE.left,
      background,
      color: color ?? "#22211D",
      fontFamily: FONT,
      fontSize: 40,
      fontWeight: 800,
      padding: "12px 26px",
      borderRadius: 14,
    }}
  >
    {text}
  </div>
);

export const ShortVideo: React.FC<EpisodeProps> = ({ scenes, brand, fps, voiceover, bgm, badge }) => (
  <AbsoluteFill>
    <Series>
      {scenes.map((scene) => (
        <Series.Sequence key={scene.id} durationInFrames={Math.max(1, Math.round(scene.durationSec * fps))}>
          <SceneView scene={scene} brand={brand} />
        </Series.Sequence>
      ))}
    </Series>
    {badge && <Badge {...badge} />}
    {voiceover && <Audio src={staticFile(voiceover)} />}
    {bgm && <Audio src={staticFile(bgm)} volume={0.12} />}
  </AbsoluteFill>
);
