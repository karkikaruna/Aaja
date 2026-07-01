import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import EMAIL_SUBJECT_PREFIX

CATEGORY_EMOJI = {
    "world": "🌍",
    "business": "💼",
    "technology": "💻",
    "science": "🔬",
    "other": "📰",
}


def render_html(stories: list[dict], date_label: str) -> str:
    rows = []
    for i, story in enumerate(stories, start=1):
        emoji = CATEGORY_EMOJI.get(story.get("category", "other"), "📰")
        sources = story.get("sources", [])
        src_html = " · ".join(
            f'<a href="{s["link"]}" style="color:#2563eb;text-decoration:none;">{s["source"]}</a>'
            for s in sources
        )
        rows.append(f"""
        <tr>
          <td style="padding:16px 0;border-bottom:1px solid #e5e7eb;">
            <div style="font-size:16px;font-weight:600;color:#111827;">{i}. {emoji} {story['title']}</div>
            <div style="font-size:14px;color:#374151;margin-top:6px;line-height:1.5;">{story['highlight']}</div>
            <div style="font-size:12px;color:#6b7280;margin-top:8px;">{src_html}</div>
          </td>
        </tr>
        """)

    return f"""
    <html>
      <body style="font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:#f9fafb;padding:24px;">
        <table style="max-width:600px;margin:0 auto;background:#ffffff;border-radius:8px;padding:24px;" width="100%">
          <tr>
            <td>
              <h1 style="font-size:20px;color:#111827;margin:0 0 4px 0;">{EMAIL_SUBJECT_PREFIX}</h1>
              <div style="font-size:13px;color:#6b7280;margin-bottom:8px;">{date_label}</div>
            </td>
          </tr>
          {''.join(rows)}
        </table>
      </body>
    </html>
    """


def send_email(stories: list[dict], date_label: str) -> bool:
    host = os.environ.get("EMAIL_HOST")
    port = os.environ.get("EMAIL_PORT")
    user = os.environ.get("EMAIL_USER")
    password = os.environ.get("EMAIL_PASSWORD")
    to_addr = os.environ.get("EMAIL_TO")

    missing = [name for name, val in [
        ("EMAIL_HOST", host), ("EMAIL_PORT", port), ("EMAIL_USER", user),
        ("EMAIL_PASSWORD", password), ("EMAIL_TO", to_addr),
    ] if not val]
    if missing:
        print(f"[warn] Email not sent — missing env vars: {', '.join(missing)}")
        return False

    if not stories:
        print("[info] No stories to email today — skipping send.")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"{EMAIL_SUBJECT_PREFIX} — {date_label}"
    msg["From"] = user
    msg["To"] = to_addr

    msg.attach(MIMEText(render_html(stories, date_label), "html"))

    try:
        with smtplib.SMTP_SSL(host, int(port)) as server:
            server.login(user, password)
            server.sendmail(user, [to_addr], msg.as_string())
        print(f"Email sent to {to_addr}")
        return True
    except Exception as e:
        print(f"[warn] Failed to send email: {e}")
        return False
