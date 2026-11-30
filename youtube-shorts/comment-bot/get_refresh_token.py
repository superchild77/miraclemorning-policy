"""최초 1회, 대표님 PC에서 실행해 YT_REFRESH_TOKEN을 발급받습니다.

준비: Google Cloud 콘솔에서 'OAuth 클라이언트 ID(데스크톱 앱)'를 만들고
      client_secret.json으로 이 폴더에 저장 (절대 커밋 금지 — .gitignore에 등록됨)
실행: pip install google-auth-oauthlib && python get_refresh_token.py
      → 브라우저가 열리면 **채널 소유 구글 계정(브랜드 계정이면 해당 채널)** 선택
"""
import json
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]
secret = Path(__file__).with_name("client_secret.json")

flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
client = json.loads(secret.read_text())["installed"]

print("\n아래 3개 값을 GitHub 저장소 > Settings > Secrets and variables > Actions 에 등록하세요.\n")
print("YT_CLIENT_ID     =", client["client_id"])
print("YT_CLIENT_SECRET =", client["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)
print("\n이 출력은 비밀번호와 같습니다. 채팅·메신저에 붙여넣지 마세요.")
