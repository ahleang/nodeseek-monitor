import os
import json
import smtplib
from email.mime.text import MIMEText
from email.header import Header
import feedparser

RSS_URL = "https://nodeseek.com"
KEYWORDS = ["rn", "racknerd", "wawo", "hkc", "黑五", "闪购", "lowend", "rack"]  # 监控关键词（不区分大小写）
HISTORY_FILE = "seen.json"

SMTP_SERVER = os.environ.get("SMTP_SERVER")
SMTP_PORT = int(os.environ.get("SMTP_PORT", 465))
SENDER_EMAIL = os.environ.get("SENDER_EMAIL")
SENDER_PASS = os.environ.get("SENDER_PASS")
RECEIVER_EMAIL = os.environ.get("RECEIVER_EMAIL")

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()

def save_history(seen_set):
    recent_list = list(seen_set)[-500:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(recent_list, f, ensure_ascii=False, indent=2)

def send_email(matched_posts):
    content_lines = ["发现包含 RN 的 NodeSeek 新帖：\n"]
    for title, link in matched_posts:
        content_lines.append(f"• {title}\n  {link}\n")
    
    body = "\n".join(content_lines)
    msg = MIMEText(body, "plain", "utf-8")
    msg["From"] = Header(f"NodeSeek监控 <{SENDER_EMAIL}>")
    msg["To"] = Header(RECEIVER_EMAIL)
    msg["Subject"] = Header(f"🚨 NodeSeek 发现 {len(matched_posts)} 条 RN 新帖", "utf-8")

    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(SENDER_EMAIL, SENDER_PASS)
            server.sendmail(SENDER_EMAIL, [RECEIVER_EMAIL], msg.as_string())
        print(f"成功发送邮件，共 {len(matched_posts)} 条。")
    except Exception as e:
        print(f"邮件发送失败: {e}")

def main():
    seen_links = load_history()
    is_first_run = len(seen_links) == 0
    
    feed = feedparser.parse(RSS_URL)
    if not feed.entries:
        print("未获取到 RSS 数据。")
        return

    matched_posts = []
    for entry in feed.entries:
        link = entry.link
        title = entry.title
        if link not in seen_links:
            seen_links.add(link)
            if not is_first_run:
                if any(kw.lower() in title.lower() for kw in KEYWORDS):
                    matched_posts.append((title, link))

    if matched_posts:
        send_email(matched_posts)
    else:
        print("本次检查无匹配新帖。")

    save_history(seen_links)

if __name__ == "__main__":
    main()
