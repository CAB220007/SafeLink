import os
import smtplib
import ssl

from email.message import EmailMessage


# E-Mail an einen Notfallkontakt versenden
def email_senden(empfaenger: str, betreff: str, nachricht: str):

    # Testmodus überprüfen
    testmodus = os.getenv("EMAIL_TESTMODUS", "true").lower() == "true"

    # Im Testmodus keine echte E-Mail versenden
    if testmodus:
        print("SafeLink: E-Mail-Versand simuliert")
        return "simuliert"

    # SMTP-Zugangsdaten aus Umgebungsvariablen laden
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_passwort = os.getenv("SMTP_PASSWORD")

    # Konfiguration überprüfen
    if not all([smtp_host, smtp_user, smtp_passwort]):
        raise RuntimeError("SMTP-Konfiguration unvollständig")

    # E-Mail erstellen
    email = EmailMessage()
    email["From"] = smtp_user
    email["To"] = empfaenger
    email["Subject"] = betreff
    email.set_content(nachricht)

    # Sichere TLS-Verbindung vorbereiten
    context = ssl.create_default_context()

    # Verbindung zum Mailserver herstellen
    with smtplib.SMTP(
        smtp_host, smtp_port, timeout=10
    ) as server:

        server.starttls(context=context)
        server.login(smtp_user, smtp_passwort)
        server.send_message(email)

    return "versendet"