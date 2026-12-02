import os
import re
import smtplib
import feedparser
from email.mime.text import MIMEText
from email.header import Header

# ================= 1. 监控关键词（仅匹配标题） =================
# \brn\b：防止匹配到 return/warning 等英文词
# racknerd：精准锁定 RN，避免匹配到其他含 rack 的词
# 保留“年付”：在仅匹配标题时，通常只有特价传家宝或低价年付机才会把“年付”写进标题，误报率大幅降低
KEYWORDS_REGEX = r"\brn\b|racknerd|wawo|hkc|lowend|黑五|闪购|年付"
# ===============================================================

# ================= 2. 屏蔽关键词（仅匹配标题） =================
# 在标题中过滤掉求购帖、纯测评帖、抽奖水帖，只留促销和出机帖
EXCLUDE_REGEX = r"nq|tq|融合怪"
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
    content = f"""
    <h3>🎯 NodeSeek 监控命中提醒</h3>
    <p><b>帖子标题：</b>{title}</p>
    <p><b>帖子链接：</b><a href="{link}">{link}</a></p>
    <p><b>内容摘要：</b>{summary[:200]}...</p>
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

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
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
        full_text = f"{title} {summary}"

        title = entry.title
        summary = getattr(entry, "summary", "")
        full_text = f"{title} {summary}"

        # 先检查是否包含屏蔽词，包含则直接跳过
        if EXCLUDE_REGEX and re.search(EXCLUDE_REGEX, full_text, re.IGNORECASE):
            print(f"🚫 已屏蔽帖子: {title}")
            continue

        # 正则匹配（忽略大小写）
        if re.search(KEYWORDS_REGEX, full_text, re.IGNORECASE):
            send_email(title, link, summary)
            new_links.append(link)

    # 保存已推送记录，只保留最近 500 条防止文件膨胀
    if new_links:
        all_links = list(pushed_links) + new_links
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(all_links[-500:]) + "\n")

if __name__ == "__main__":
    main()
