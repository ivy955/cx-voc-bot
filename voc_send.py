from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import datetime
import holidays
import os
import time

SLACK_BOT_TOKEN = os.environ["SLACK_BOT_TOKEN"]
CHANNEL_ID = "C02CH01V8E4"

KST = datetime.timezone(datetime.timedelta(hours=9))
client = WebClient(token=SLACK_BOT_TOKEN)


def is_business_day(date):
    kr_holidays = holidays.KR()
    return date.weekday() < 5 and date not in kr_holidays


def wait_until_nine(now):
    """예약 실행일 때만 9시까지 대기 (수동 실행은 바로 진행)"""
    if os.environ.get("GITHUB_EVENT_NAME") != "schedule":
        return
    target = now.replace(hour=9, minute=0, second=0, microsecond=0)
    wait = (target - now).total_seconds()
    if wait > 0:
        print(f"⏳ 9시까지 {int(wait)}초 대기")
        time.sleep(wait)


def already_sent_today(now, date_str):
    """오늘 VOC 취합 메시지가 이미 있으면 True (수동 발송 포함)"""
    start = datetime.datetime(now.year, now.month, now.day, tzinfo=KST)
    try:
        result = client.conversations_history(
            channel=CHANNEL_ID,
            oldest=str(start.timestamp()),
            limit=200
        )
    except SlackApiError as e:
        print(f"⚠️ 중복 확인 실패: {e.response['error']} → 그대로 발송 진행")
        return False

    key = f"{date_str} VOC 취합"
    for msg in result.get("messages", []):
        if key in msg.get("text", ""):
            return True
    return False


def send_voc_message():
    now = datetime.datetime.now(KST)

    if not is_business_day(now.date()):
        print("⛔ 주말 또는 공휴일입니다.")
        return

    wait_until_nine(now)

    now = datetime.datetime.now(KST)
    date_str = f"{now.month}월 {now.day}일"

    if already_sent_today(now, date_str):
        print("✅ 오늘 VOC 메시지가 이미 있어서 건너뜁니다.")
        return

    message = f"""`VOC` {date_str} VOC 취합

voc 내용을 댓글로 남겨주세요
> voc 내용은 아래와 같은 양식으로 부탁드립니다.
> 사이트명 [건의] / [불만] VOC 내용 - 건수
> 예시) 모두경 [건의] 23년 승진대비 커리큘럼 제공요청 - 1건"""

    try:
        response = client.chat_postMessage(channel=CHANNEL_ID, text=message)
        print("✅ 메시지 전송 성공:", response["ts"])
    except SlackApiError as e:
        print("❌ 메시지 전송 실패:", e.response["error"])
        raise


if __name__ == "__main__":
    send_voc_message()
