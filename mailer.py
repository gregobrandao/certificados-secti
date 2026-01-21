import os
import smtplib
from email.message import EmailMessage

def send_email_with_attachments(to_email: str, subject: str, body: str, attachments: list[tuple[str, bytes]]):
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    from_name = os.getenv("SMTP_FROM_NAME", "SECTI-GO | PRONATEC")

    if not host or not user or not password:
        raise RuntimeError("SMTP não configurado no .env")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{from_name} <{user}>"
    msg["To"] = to_email
    msg.set_content(body)

    for filename, content in attachments:
        msg.add_attachment(content, maintype="application", subtype="pdf", filename=filename)

    with smtplib.SMTP(host, port) as smtp:
        smtp.starttls()
        smtp.login(user, password)
        smtp.send_message(msg)
