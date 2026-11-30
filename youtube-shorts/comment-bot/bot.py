"""유튜브 댓글 키워드 자동 답장 봇.

매시 20분에 실행(GitHub Actions 또는 cron)되어 최근 댓글 중 지정 키워드가 있는 최상위 댓글에
변주된 답글을 1회만 단다.

중복 방지(2중):
  1) 채널 계정이 이미 답글을 단 스레드는 건너뜀 — 서버 상태 기준이라 실행 환경이 바뀌어도 안전
  2) state.json에 처리한 댓글 ID 기록 (서버/PC에서 돌릴 때 API 호출 절약용, 없어도 동작)

필요 환경 변수: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]
HERE = Path(__file__).resolve().parent
log = logging.getLogger("comment-bot")


# ---------- 설정 / 상태 ----------

def load_config(path: Path) -> dict:
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    for rule in cfg["rules"]:
        if len(rule["replies"]) < 3:
            raise ValueError(f"규칙 '{rule['name']}': 답글 문구는 최소 3개 이상 변주하세요(스팸 판정 회피).")
    return cfg


def load_state(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"replied": {}, "last_reply_text": {}}


def save_state(path: Path, state: dict) -> None:
    # 30일 지난 기록은 정리
    cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    state["replied"] = {k: v for k, v in state["replied"].items() if v >= cutoff}
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def youtube_client():
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES,
    )
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


# ---------- 매칭 ----------

def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text).lower()


def match_rule(text: str, cfg: dict) -> dict | None:
    for pat in cfg.get("exclude_patterns", []):
        if re.search(pat, text, re.IGNORECASE):
            return None
    norm = normalize(text)
    for rule in cfg["rules"]:
        if not rule.get("enabled", True):
            continue
        if any(normalize(k) in norm for k in rule["keywords"]):
            return rule
    return None


def build_reply(rule: dict, author: str, state: dict) -> str:
    last = state["last_reply_text"].get(rule["name"])
    choices = [r for r in rule["replies"] if r != last] or rule["replies"]
    template = random.choice(choices)
    state["last_reply_text"][rule["name"]] = template
    name = author.lstrip("@").strip()[:20] or "시청자"
    return template.format(name=name, link=rule.get("link", ""))


# ---------- YouTube API ----------

def iter_recent_threads(yt, cfg: dict, since: datetime):
    """최근 댓글 스레드를 최신순으로 순회 (1페이지 = 쿼터 1유닛)."""
    params = dict(part="snippet,replies", order="time", maxResults=100, textFormat="plainText")
    targets = [{"videoId": v} for v in cfg.get("video_ids") or []] or [
        {"allThreadsRelatedToChannelId": cfg["channel_id"]}
    ]
    for target in targets:
        page_token = None
        while True:
            resp = yt.commentThreads().list(**params, **target, pageToken=page_token).execute()
            for item in resp.get("items", []):
                published = datetime.fromisoformat(
                    item["snippet"]["topLevelComment"]["snippet"]["publishedAt"].replace("Z", "+00:00")
                )
                if published < since:
                    break
                yield item
            else:
                page_token = resp.get("nextPageToken")
                if page_token:
                    continue
            break


def channel_already_replied(yt, thread: dict, channel_id: str) -> bool:
    total = thread["snippet"].get("totalReplyCount", 0)
    if total == 0:
        return False
    included = thread.get("replies", {}).get("comments", [])
    if any(c["snippet"].get("authorChannelId", {}).get("value") == channel_id for c in included):
        return True
    if total <= len(included):
        return False
    # 답글이 많아 일부만 포함된 경우 전체 조회 (1유닛/페이지)
    page_token = None
    while True:
        resp = yt.comments().list(
            part="snippet", parentId=thread["id"], maxResults=100, pageToken=page_token, textFormat="plainText"
        ).execute()
        if any(c["snippet"].get("authorChannelId", {}).get("value") == channel_id for c in resp.get("items", [])):
            return True
        page_token = resp.get("nextPageToken")
        if not page_token:
            return False


def post_reply(yt, parent_id: str, text: str) -> str:
    resp = yt.comments().insert(
        part="snippet", body={"snippet": {"parentId": parent_id, "textOriginal": text}}
    ).execute()
    return resp["id"]


# ---------- 메인 ----------

def run(cfg: dict, state: dict, force_dry: bool) -> int:
    dry = force_dry or cfg.get("dry_run", True)
    limits = cfg["limits"]
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=cfg.get("lookback_hours", 6))
    min_age = now - timedelta(days=limits.get("max_comment_age_days", 7))
    since = max(since, min_age)

    today = now.date().isoformat()
    sent_today = sum(1 for v in state["replied"].values() if v.startswith(today))
    budget = min(limits["max_replies_per_run"], limits["max_replies_per_day"] - sent_today)
    if budget <= 0:
        log.info("오늘 답글 한도 도달 (%d개). 종료.", sent_today)
        return 0

    yt = youtube_client()
    channel_id = cfg["channel_id"]
    sent = 0

    for thread in iter_recent_threads(yt, cfg, since):
        if sent >= budget:
            log.info("이번 실행 한도(%d) 도달.", budget)
            break
        top = thread["snippet"]["topLevelComment"]
        tid = thread["id"]
        sn = top["snippet"]
        if tid in state["replied"]:
            continue
        if sn.get("authorChannelId", {}).get("value") == channel_id:
            continue  # 내 댓글
        rule = match_rule(sn.get("textOriginal") or sn.get("textDisplay", ""), cfg)
        if not rule:
            continue
        if channel_already_replied(yt, thread, channel_id):
            state["replied"][tid] = now.isoformat()  # 사람이 이미 답했거나 이전 실행이 답함
            continue

        reply = build_reply(rule, sn.get("authorDisplayName", ""), state)
        # 개인정보 최소화: 댓글 본문은 로그에 남기지 않음
        log.info("[%s] thread=%s video=%s rule=%s", "DRY" if dry else "SEND", tid, sn.get("videoId"), rule["name"])
        if not dry:
            try:
                post_reply(yt, tid, reply)
            except HttpError as e:
                log.error("답글 실패 thread=%s status=%s", tid, getattr(e.resp, "status", "?"))
                if getattr(e.resp, "status", 0) in (403, 429):
                    log.error("권한/쿼터 문제로 중단합니다.")
                    break
                continue
            state["replied"][tid] = now.isoformat()
            sent += 1
            if sent < budget:
                time.sleep(random.uniform(*limits["delay_seconds"]))
        else:
            sent += 1

    log.info("완료: %s %d개", "가상 답글" if dry else "답글", sent)
    return sent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config.yaml"))
    ap.add_argument("--state", default=str(HERE / "state.json"))
    ap.add_argument("--dry-run", action="store_true", help="config와 무관하게 발송하지 않음")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cfg = load_config(Path(args.config))
    state_path = Path(args.state)
    state = load_state(state_path)
    try:
        run(cfg, state, args.dry_run)
    finally:
        save_state(state_path, state)


if __name__ == "__main__":
    try:
        main()
    except KeyError as e:
        sys.exit(f"환경 변수 누락: {e}")
