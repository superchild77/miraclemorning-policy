// scenes.json 검증: npx tsx scripts/validate.ts ../episodes/<에피소드>/scenes.json
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import type { EpisodeProps } from "../src/types";

const KINDS = ["hook", "text", "list", "broll", "cta"];
const MOTIONS = ["pop", "slideUp", "zoom", "none"];
const MAX_LINE = 12; // 자막 한 줄 글자 수 (공백 제외)

const file = process.argv[2];
if (!file) {
  console.error("사용법: npx tsx scripts/validate.ts <scenes.json 경로>");
  process.exit(2);
}

const data = JSON.parse(readFileSync(file, "utf8")) as EpisodeProps;
const errors: string[] = [];
const warnings: string[] = [];
const len = (s: string) => s.replace(/\s/g, "").length;

if (!Array.isArray(data.scenes) || data.scenes.length === 0) errors.push("scenes가 비어 있습니다.");
if (!data.brand?.primary || !data.brand?.accent) errors.push("brand.primary / brand.accent가 필요합니다.");

const ids = new Set<string>();
let total = 0;
for (const [i, s] of (data.scenes ?? []).entries()) {
  const at = `scenes[${i}](${s.id})`;
  if (!s.id || ids.has(s.id)) errors.push(`${at}: id가 없거나 중복입니다.`);
  ids.add(s.id);
  if (!KINDS.includes(s.kind)) errors.push(`${at}: kind '${s.kind}'는 허용되지 않습니다.`);
  if (s.motion && !MOTIONS.includes(s.motion)) errors.push(`${at}: motion '${s.motion}'는 허용되지 않습니다.`);
  if (!(s.durationSec > 0)) errors.push(`${at}: durationSec는 0보다 커야 합니다.`);
  if (s.durationSec > 8) warnings.push(`${at}: ${s.durationSec}초 — 2초 룰(화면 변화) 확인 필요.`);
  if (!s.headline) errors.push(`${at}: headline이 비었습니다.`);
  if (s.headline && len(s.headline) > MAX_LINE * 2) warnings.push(`${at}: headline ${len(s.headline)}자 — 2줄(24자) 초과.`);
  if (s.highlight && !s.headline.includes(s.highlight)) warnings.push(`${at}: highlight '${s.highlight}'가 headline에 없습니다.`);
  if (s.kind === "list" && (!s.items || s.items.length === 0 || s.items.length > 3)) errors.push(`${at}: list 장면은 items 1~3개가 필요합니다.`);
  if (s.broll && !existsSync(join(__dirname, "..", "public", s.broll))) errors.push(`${at}: public/${s.broll} 파일이 없습니다.`);
  total += s.durationSec || 0;
}

if (data.scenes?.[0] && data.scenes[0].kind !== "hook") warnings.push("첫 장면이 hook이 아닙니다.");
if (data.scenes?.at(-1)?.kind !== "cta") warnings.push("마지막 장면이 cta가 아닙니다.");
if (total > 60) errors.push(`총 길이 ${total}초 — 60초를 넘습니다.`);
if (total < 15) warnings.push(`총 길이 ${total}초 — 너무 짧습니다.`);
for (const a of [data.voiceover, data.bgm]) {
  if (a && !existsSync(join(__dirname, "..", "public", a))) errors.push(`public/${a} 오디오 파일이 없습니다.`);
}

warnings.forEach((w) => console.warn("⚠️ ", w));
errors.forEach((e) => console.error("❌", e));
console.log(`장면 ${data.scenes?.length ?? 0}개, 총 ${total}초 — ${errors.length ? "실패" : "통과"}`);
process.exit(errors.length ? 1 : 0);
