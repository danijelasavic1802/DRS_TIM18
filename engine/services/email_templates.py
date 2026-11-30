"""Sadrzaj imejl poruka (tekstualna i HTML verzija)."""
from html import escape


def _html_wrap(title, body_html):
    return (
        "<div style=\"font-family:Arial,sans-serif;max-width:560px;margin:auto;"
        "border:1px solid #e3e0d6;border-radius:10px;overflow:hidden\">"
        "<div style=\"background:#1f3d2b;color:#fff;padding:16px 20px;font-size:18px\">"
        "&#9968;&#65039; Planinarske staze</div>"
        "<div style=\"padding:20px;color:#22261f\"><h2 style=\"color:#1f3d2b;margin-top:0\">%s</h2>%s</div>"
        "</div>" % (escape(title), body_html)
    )


def role_request_approved(first_name):
    subject = "Zahtev za ulogu autora je odobren"
    text = (
        "Zdravo %s,\n\n"
        "Vaš zahtev za ulogu autora je ODOBREN. Od sada možete da objavljujete nove "
        "planinarske staze na platformi.\n\n"
        "Pozdrav,\nTim platforme Planinarske staze" % first_name
    )
    html = _html_wrap(subject, (
        "<p>Zdravo %s,</p><p>Vaš zahtev za ulogu <b>autora</b> je <b style=\"color:#1e6b33\">odobren</b>. "
        "Od sada možete da objavljujete nove planinarske staze na platformi.</p>"
        "<p>Pozdrav,<br>Tim platforme Planinarske staze</p>" % escape(first_name)
    ))
    return subject, text, html


def role_request_rejected(first_name, reason):
    subject = "Zahtev za ulogu autora je odbijen"
    text = (
        "Zdravo %s,\n\n"
        "Nažalost, vaš zahtev za ulogu autora je ODBIJEN.\n\n"
        "Razlog: %s\n\n"
        "Novi zahtev možete poslati sa stranice svog profila.\n\n"
        "Pozdrav,\nTim platforme Planinarske staze" % (first_name, reason)
    )
    html = _html_wrap(subject, (
        "<p>Zdravo %s,</p><p>Nažalost, vaš zahtev za ulogu <b>autora</b> je "
        "<b style=\"color:#b3261e\">odbijen</b>.</p>"
        "<p style=\"background:#fdecea;padding:10px 14px;border-radius:8px\"><b>Razlog:</b> %s</p>"
        "<p>Novi zahtev možete poslati sa stranice svog profila.</p>"
        "<p>Pozdrav,<br>Tim platforme Planinarske staze</p>" % (escape(first_name), escape(reason))
    ))
    return subject, text, html


def new_comment(author_first_name, commenter_name, trail_name, title, text):
    subject = "Novi komentar na stazi „%s“" % trail_name
    plain = (
        "Zdravo %s,\n\n"
        "Korisnik %s je ostavio komentar na vašoj stazi „%s“.\n\n"
        "%s\n%s\n\n"
        "Pozdrav,\nTim platforme Planinarske staze" % (author_first_name, commenter_name, trail_name, title, text)
    )
    html = _html_wrap(subject, (
        "<p>Zdravo %s,</p><p>Korisnik <b>%s</b> je ostavio komentar na vašoj stazi <b>„%s“</b>.</p>"
        "<div style=\"background:#f7f6f2;border-left:4px solid #4a8a5c;padding:10px 14px;border-radius:6px\">"
        "<b>%s</b><p style=\"margin:6px 0 0;white-space:pre-wrap\">%s</p></div>"
        "<p>Pozdrav,<br>Tim platforme Planinarske staze</p>"
        % (escape(author_first_name), escape(commenter_name), escape(trail_name), escape(title), escape(text))
    ))
    return subject, plain, html
