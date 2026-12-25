import os
import re
import smtplib
import feedparser
from email.mime.text import MIMEText
from email.header import Header

# ================= 1. 监控关键词（仅匹配标题） =================
# (?<![a-zA-Z])rn(?![a-zA-Z])：既防止匹配 warning/return，又能抓到“出rn”这种中英粘连写法
# ===============================================================
KEYWORDS_REGEX = r"(?<![a-zA-Z])rn(?![a-zA-Z])|rack|闪购|dedirock|serverhost|hostsailor|BF2026-CA"
# ===============================================================

# ================= 2. 屏蔽关键词（仅匹配标题） =================
# 顺手过滤掉 [收] 求购帖和抽奖帖，减少干扰
EXCLUDE_REGEX = r"nq|tq|low|融合怪|收|求|测"
# ===============================================================

RSS_URL = "https://" + "www.nodeseek.com" + "/rss.xml"
HISTORY_FILE = "history.txt"

# 从 GitHub Secrets 读取 Gmail 配置
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465
GMAIL_USER = os.environ.get("GMAIL_USER")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")
RECEIVER_EMAIL = os.environ.get("RECEIVER_EMAIL")

def send_email(title, link, summary):
    # 清理 summary 中的 HTML 标签（如 <p>, <br>, <img>），让邮件正文更干净
    clean_summary = re.sub(r"<[^>]+>", "", summary).strip()
    
    content = f"""
    <h3>🎯 NodeSeek 监控命中提醒</h3>
    <p><b>帖子标题：</b>{title}</p>
    <p><b>帖子链接：</b><a href="{link}">{link}</a></p>
    <p><b>内容摘要：</b>{clean_summary[:200]}...</p>
    """
    msg = MIMEText(content, "html", "utf-8")
    msg["From"] = Header(f"NodeSeek监控 <{GMAIL_USER}>", "utf-8")
    msg["To"] = Header(RECEIVER_EMAIL, "utf-8")
    msg["Subject"] = Header(f"[NS监控] {title}", "utf-8")

    try:
        server = smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT)
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_USER, [RECEIVER_EMAIL], msg.as_string())
        server.quit()
        print(f"✅ Gmail 发送成功: {title}")
    except Exception as e:
        print(f"❌ Gmail 发送失败: {e}")
        raise e

def main():
    if not os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            pass

    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        pushed_links = set(f.read().splitlines())

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    feed = feedparser.parse(RSS_URL, request_headers=headers)
    print(f"📡 本次抓取到 {len(feed.entries)} 条最新帖子")
    if feed.entries:
        print(f"📝 最新一条帖子标题: {feed.entries[0].title}")
    else:
        print("⚠️ 抓取为空，可能触发了 Cloudflare 防护拦截")

    new_links = []

    for entry in feed.entries:
        link = entry.link
        if link in pushed_links:
            continue

        title = entry.title
        summary = getattr(entry, "summary", "")

        # 1. 仅对 title 检查屏蔽词
        if EXCLUDE_REGEX and re.search(EXCLUDE_REGEX, title, re.IGNORECASE):
            print(f"🚫 已屏蔽帖子: {title}")
            continue

        # 2. 仅对 title 进行正则匹配
        if re.search(KEYWORDS_REGEX, title, re.IGNORECASE):
            send_email(title, link, summary)
            new_links.append(link)

    # 保存已推送记录，只保留最近 500 条防止文件膨胀
    if new_links:
        all_links = list(pushed_links) + new_links
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(all_links[-500:]) + "\n")

if __name__ == "__main__":
    main()
