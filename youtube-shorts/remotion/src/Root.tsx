import React from "react";
import { Composition } from "remotion";
import { ShortVideo } from "./ShortVideo";
import sample from "./sample.scenes.json";
import type { EpisodeProps } from "./types";

// 렌더링: npx remotion render ShortVideo out/ep.mp4 --props=../episodes/<에피소드>/scenes.json
// --props가 없으면 sample.scenes.json으로 미리보기합니다.
export const RemotionRoot: React.FC = () => (
  <Composition
    id="ShortVideo"
    component={ShortVideo}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={30}
    defaultProps={sample as EpisodeProps}
    calculateMetadata={({ props }) => {
      const fps = props.fps || 30;
      const frames = props.scenes.reduce((sum, s) => sum + Math.max(1, Math.round(s.durationSec * fps)), 0);
      return { fps, durationInFrames: Math.max(1, frames) };
    }}
  />
);
