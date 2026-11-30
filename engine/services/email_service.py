"""
Slanje imejl obavestenja u ZASEBNOM PROCESU (multiprocessing, kao na vezbama).

HTTP zahtev samo pokrene novi proces i odmah vrati odgovor korisniku,
a proces u pozadini salje mejl preko SMTP-a. Tako sporo ili nedostupno
SMTP slanje nikada ne blokira obradu zahteva.
"""
import multiprocessing
import smtplib
from email.message import EmailMessage

from settings import Settings


def _send_email_process(to_address, subject, text_body, html_body):
    """Funkcija koja se izvrsava u posebnom procesu."""
    pid = multiprocessing.current_process().pid
    message = EmailMessage()
    message["From"] = Settings.MAIL_SENDER
    message["To"] = to_address
    message["Subject"] = subject
    message.set_content(text_body)
    if html_body:
        message.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(Settings.MAIL_HOST, Settings.MAIL_PORT, timeout=15) as smtp:
            if Settings.MAIL_USE_TLS:
                smtp.starttls()
            if Settings.MAIL_USERNAME:
                smtp.login(Settings.MAIL_USERNAME, Settings.MAIL_PASSWORD)
            smtp.send_message(message)
        print("[email pid=%s] Poslat mejl na %s: %s" % (pid, to_address, subject))
    except Exception as exc:  # proces ne sme da obori aplikaciju
        print("[email pid=%s] Greska pri slanju na %s: %s" % (pid, to_address, exc))


def send_email_async(to_address, subject, text_body, html_body=None):
    """Pokrece novi proces za slanje mejla i odmah se vraca."""
    multiprocessing.active_children()  # "pocisti" procese koji su zavrsili
    process = multiprocessing.Process(
        target=_send_email_process,
        args=(to_address, subject, text_body, html_body),
        name="email-sender",
        daemon=True,
    )
    process.start()
    return process
