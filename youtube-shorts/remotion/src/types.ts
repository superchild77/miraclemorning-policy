// scenes.json 스키마. /yt-editor 스킬은 이 형식을 정확히 따라야 합니다.

export type SceneKind = "hook" | "text" | "list" | "broll" | "cta";
export type Motion = "pop" | "slideUp" | "zoom" | "none";

export type Scene = {
  id: string;
  kind: SceneKind;
  durationSec: number;
  headline: string;
  highlight?: string | null; // headline 안에서 포인트 컬러로 칠할 단어
  sub?: string | null;
  items?: string[]; // kind === "list" 일 때 최대 3개
  broll?: string | null; // remotion/public/ 아래 파일명 (mp4/jpg/png)
  motion?: Motion;
};

export type Brand = {
  primary: string;
  accent: string;
  background: string;
  text: string;
};

export type Badge = {
  text: string; // 예: "미라클모닝 · Day 13"
  background: string; // 예: "#FFD43B"
  color?: string;
};

export type EpisodeProps = {
  title: string;
  badge?: Badge | null; // 화면 왼쪽 위 시리즈 표시 (전 장면 고정)
  fps: number;
  brand: Brand;
  voiceover?: string | null; // public/ 아래 mp3/wav
  bgm?: string | null;
  scenes: Scene[];
};
