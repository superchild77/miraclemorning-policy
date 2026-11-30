"""최근 N일 내 조회수가 급등한 쇼츠를 키워드별로 수집해 마크다운 표로 저장합니다.

/yt-source-finder 스킬이 이 결과(trend_raw.md)를 근거로 소재를 고릅니다.

사용:
  export YT_API_KEY=...   # Google Cloud 콘솔 > API 키 (YouTube Data API v3만 허용하도록 제한 권장)
  python tools/trend_scan.py --days 14 --out episodes/20261201-x/trend_raw.md
  python tools/trend_scan.py -k "아이 물 공포" -k "생존수영"

쿼터: 키워드 1개당 search 100유닛 + videos/channels 2유닛. 기본 키워드 6개 ≈ 612유닛 (하루 한도 10,000).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from googleapiclient.discovery import build

DEFAULT_KEYWORDS = ["아이 수영", "물 공포 아이", "생존수영", "어린이 수영 강습", "아이 체력", "물놀이 안전"]
MAX_SHORTS_SECONDS = 180


def iso_duration_seconds(d: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d)
    if not m:
        return 0
    days, h, mi, s = (int(x or 0) for x in m.groups())
    return days * 86400 + h * 3600 + mi * 60 + s


def scan(yt, keyword: str, days: int, per_keyword: int) -> list[dict]:
    after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    search = yt.search().list(
        part="id", q=keyword, type="video", order="viewCount", publishedAfter=after,
        videoDuration="short", regionCode="KR", relevanceLanguage="ko", maxResults=per_keyword,
    ).execute()
    ids = [i["id"]["videoId"] for i in search.get("items", [])]
    if not ids:
        return []
    vids = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()["items"]
    ch_ids = sorted({v["snippet"]["channelId"] for v in vids})
    chans = yt.channels().list(part="statistics", id=",".join(ch_ids)).execute()["items"]
    subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0) or 0) for c in chans}
    hidden = {c["id"] for c in chans if c["statistics"].get("hiddenSubscriberCount")}

    now = datetime.now(timezone.utc)
    rows = []
    for v in vids:
        if iso_duration_seconds(v["contentDetails"]["duration"]) > MAX_SHORTS_SECONDS:
            continue
        sn, st = v["snippet"], v["statistics"]
        views = int(st.get("viewCount", 0))
        published = datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
        age_days = max((now - published).total_seconds() / 86400, 0.5)
        ch_subs = subs.get(sn["channelId"], 0)
        rows.append({
            "keyword": keyword,
            "title": sn["title"].replace("|", "/"),
            "channel": sn["channelTitle"].replace("|", "/"),
            "subs": None if sn["channelId"] in hidden else ch_subs,
            "views": views,
            "age": age_days,
            "per_day": views / age_days,
            "ratio": (views / ch_subs) if ch_subs and sn["channelId"] not in hidden else None,
            "likes": int(st.get("likeCount", 0) or 0),
            "comments": int(st.get("commentCount", 0) or 0),
            "url": f"https://www.youtube.com/shorts/{v['id']}",
        })
    return rows


def to_markdown(rows: list[dict], days: int) -> str:
    rows = sorted(rows, key=lambda r: (r["ratio"] or 0, r["per_day"]), reverse=True)
    out = [
        f"# 트렌드 원자료 (최근 {days}일, 생성 {datetime.now():%Y-%m-%d %H:%M})",
        "",
        "정렬: 구독자 대비 배수 → 일평균 조회수. 배수 3배 이상 = 알고리즘 확산 신호.",
        "",
        "| 키워드 | 제목 | 채널 | 구독자 | 조회수 | 경과일 | 일평균 | 구독 대비 | 댓글 | 링크 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        subs = "비공개" if r["subs"] is None else f"{r['subs']:,}"
        ratio = "-" if r["ratio"] is None else f"{r['ratio']:.1f}x"
        out.append(
            f"| {r['keyword']} | {r['title']} | {r['channel']} | {subs} | {r['views']:,} | {r['age']:.1f} | "
            f"{r['per_day']:,.0f} | {ratio} | {r['comments']:,} | {r['url']} |"
        )
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", "--keyword", action="append", help="검색 키워드 (여러 번 지정 가능)")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--per-keyword", type=int, default=25)
    ap.add_argument("--out", help="저장할 .md 경로 (생략 시 화면 출력)")
    args = ap.parse_args()

    key = os.environ.get("YT_API_KEY")
    if not key:
        sys.exit("YT_API_KEY 환경 변수가 필요합니다.")
    yt = build("youtube", "v3", developerKey=key, cache_discovery=False)

    rows: list[dict] = []
    seen: set[str] = set()
    for kw in args.keyword or DEFAULT_KEYWORDS:
        for r in scan(yt, kw, args.days, args.per_keyword):
            if r["url"] not in seen:
                seen.add(r["url"])
                rows.append(r)

    md = to_markdown(rows, args.days)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(md, encoding="utf-8")
        print(f"{len(rows)}개 영상 → {args.out}")
    else:
        print(md)


if __name__ == "__main__":
    main()
