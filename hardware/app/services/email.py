import logging
import smtplib
from email.message import EmailMessage

from app.config import settings


logger = logging.getLogger(__name__)


def _build_html(device_name: str, contact_name: str | None, message: str | None) -> str:
    greeting = f'Hallo {contact_name},' if contact_name else 'Hallo,'
    extra = ''
    if message:
        extra = f'<p style=\"margin:12px 0;padding:12px;background:#fee;border-left:3px solid #c00;\"><b>Nachricht:</b> {message}</p>'

    return f'''
    <!DOCTYPE html>
    <html>
    <body style=\"font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f4f4f7;padding:24px;margin:0;\">
      <div style=\"max-width:520px;margin:0 auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 4px 12px rgba(0,0,0,0.08);\">
        <div style=\"background:linear-gradient(135deg,#ef4444,#dc2626);padding:28px;text-align:center;color:#fff;\">
          <h1 style=\"margin:0;font-size:24px;\">SOS Alarm</h1>
          <p style=\"margin:8px 0 0;opacity:0.9;\">Notfallknopf wurde gedrueckt</p>
        </div>
        <div style=\"padding:28px;\">
          <p style=\"font-size:16px;color:#333;margin:0 0 16px;\">{greeting}</p>
          <p style=\"font-size:15px;color:#555;line-height:1.5;\">
            Das Geraet <b>{device_name}</b> hat soeben den Notfallknopf ausgeloest.
            Bitte melde dich umgehend.
          </p>
          {extra}
        </div>
        <div style=\"background:#f9fafb;padding:16px;text-align:center;font-size:12px;color:#888;\">
          SOS Button &middot; Automatische Nachricht
        </div>
      </div>
    </body>
    </html>
    '''


def send_alarm_email(
    to_email: str,
    device_name: str,
    contact_name: str | None = None,
    message: str | None = None,
) -> bool:
    if not settings.MAIL_USERNAME or not settings.MAIL_PASSWORD:
        logger.warning('Gmail nicht konfiguriert - E-Mail uebersprungen.')
        return False

    if not to_email:
        logger.warning('Kein Empfaenger - E-Mail uebersprungen.')
        return False

    plain_lines = [
        f'ALARM von Geraet: {device_name}',
        'Der Notfallknopf wurde gedrueckt.',
    ]
    if contact_name:
        plain_lines.append(f'Kontakt: {contact_name}')
    if message:
        plain_lines.append(f'Nachricht: {message}')
    plain_body = chr(10).join(plain_lines)

    msg = EmailMessage()
    msg['Subject'] = f'SOS Alarm: {device_name}'
    msg['From'] = f'SOS Button <{settings.MAIL_USERNAME}>'
    msg['To'] = to_email
    msg.set_content(plain_body)
    msg.add_alternative(_build_html(device_name, contact_name, message), subtype='html')

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
            server.send_message(msg)
        logger.info(f'E-Mail an {to_email} gesendet.')
        return True
    except Exception as e:
        logger.error(f'E-Mail-Fehler an {to_email}: {e}')
        return False
