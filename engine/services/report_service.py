"""
PDF izvestaj za administratora. Generise se u ZASEBNOM PROCESU (multiprocessing),
pa HTTP zahtev odmah vraca odgovor, a administrator dobija obavestenje
preko WebSocket-a kada je izvestaj spreman.

Stanje posla cuva se u Redis-u:  report:<id>  (hash, TTL 24 h)
Lista poslednjih izvestaja:      reports:recent  (lista id-jeva)
PDF fajlovi:                     uploads/reports/<id>.pdf
"""
import multiprocessing
import os
import uuid
from datetime import datetime, timezone

from redis.exceptions import RedisError

from config import redis_client
from settings import Settings

REPORT_TTL = 24 * 3600
RECENT_KEY = "reports:recent"
FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "fonts")


def plural(n, one, few, many):
    """Srpska mnozina: 1 prelazak, 2 prelaska, 5 prelazaka (21 prelazak, 12 prelazaka...)."""
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def report_key(report_id):
    return "report:%s" % report_id


def report_path(report_id):
    return os.path.join(Settings.UPLOAD_FOLDER, "reports", "%s.pdf" % report_id)


def get_report(report_id):
    try:
        data = redis_client.hgetall(report_key(report_id))
    except RedisError:
        return None
    return data or None


def recent_reports(limit=10):
    try:
        ids = redis_client.lrange(RECENT_KEY, 0, limit - 1)
    except RedisError:
        return []
    return [r for r in (get_report(i) for i in ids) if r]


def start_report(admin_id, admin_name):
    """Kreira posao i pokrece zaseban proces koji pravi PDF. Vraca podatke o poslu."""
    report_id = uuid.uuid4().hex[:12]
    job = {
        "id": report_id,
        "status": "U_IZRADI",
        "requested_by": admin_name,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    redis_client.hset(report_key(report_id), mapping=job)
    redis_client.expire(report_key(report_id), REPORT_TTL)
    redis_client.lpush(RECENT_KEY, report_id)
    redis_client.ltrim(RECENT_KEY, 0, 19)

    multiprocessing.active_children()
    multiprocessing.Process(target=_generate_in_process, args=(report_id, admin_id),
                            name="pdf-report", daemon=True).start()
    return job


# ---------------- deo koji se izvrsava u zasebnom procesu ----------------

def _generate_in_process(report_id, admin_id):
    from app import create_app
    from services import realtime

    pid = multiprocessing.current_process().pid
    app = create_app(start_background=False)
    with app.app_context():
        try:
            data = _collect_data()
            path = report_path(report_id)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            _build_pdf(path, data, report_id)
            update = {"status": "ZAVRSEN", "finished_at": datetime.now(timezone.utc).isoformat(),
                      "size_kb": str(round(os.path.getsize(path) / 1024, 1)), "pid": str(pid)}
            print("[izvestaj pid=%s] PDF je spreman: %s" % (pid, path))
        except Exception as exc:
            update = {"status": "GRESKA", "error": str(exc), "pid": str(pid)}
            print("[izvestaj pid=%s] Greska: %s" % (pid, exc))

        redis_client.hset(report_key(report_id), mapping=update)
        report = get_report(report_id)
        realtime.publish("report_ready", report, user_ids=[admin_id])


def _collect_data():
    from services import stats_service
    counts = stats_service.platform_counts()
    by_mountain = stats_service.hikes_by_mountain()
    top, from_cache = stats_service.top_authors_cached(5)
    return {
        "counts": counts,
        "top_authors": top,
        "top_from_cache": from_cache,
        "by_mountain": by_mountain,
        "most_visited": by_mountain[0] if by_mountain else None,
        "generated_at": datetime.now(),
    }


def _build_pdf(path, data, report_id):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    # DejaVu font ima sva slova srpske latinice (č, ć, đ, š, ž)
    pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(FONTS_DIR, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(FONTS_DIR, "DejaVuSans-Bold.ttf")))

    green = colors.HexColor("#1f3d2b")
    light = colors.HexColor("#e6f0e8")
    grey = colors.HexColor("#8a8677")

    h1 = ParagraphStyle("h1", fontName="DejaVu-Bold", fontSize=20, leading=26, textColor=green, spaceAfter=4)
    h2 = ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=13, leading=17, textColor=green, spaceBefore=14, spaceAfter=6)
    body = ParagraphStyle("body", fontName="DejaVu", fontSize=10, leading=14)
    small = ParagraphStyle("small", fontName="DejaVu", fontSize=8.5, textColor=grey, leading=12, spaceBefore=3)
    big = ParagraphStyle("big", fontName="DejaVu-Bold", fontSize=22, textColor=green, alignment=TA_CENTER, leading=26)
    big_label = ParagraphStyle("big_label", fontName="DejaVu", fontSize=9, textColor=grey, alignment=TA_CENTER)

    def table(rows, widths, header=True):
        t = Table(rows, colWidths=widths)
        style = [
            ("FONT", (0, 0), (-1, -1), "DejaVu", 9.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d9d5c7")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
        if header:
            style += [("BACKGROUND", (0, 0), (-1, 0), green), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                      ("FONT", (0, 0), (-1, 0), "DejaVu-Bold", 9.5)]
        t.setStyle(TableStyle(style))
        return t

    c = data["counts"]
    story = [
        Paragraph("Izveštaj platforme za planinarske staze", h1),
        Paragraph("Generisano: %s · oznaka izveštaja: %s" % (data["generated_at"].strftime("%d.%m.%Y. u %H:%M"), report_id), small),
        Spacer(1, 10),
    ]

    # --- brojke ---
    cards = [[Paragraph(str(c["users_total"]), big), Paragraph(str(c["autori"]), big),
              Paragraph(str(c["planinari"]), big), Paragraph(str(c["trails_total"]), big),
              Paragraph(str(c["hikes_total"]), big)],
             [Paragraph("korisnika ukupno", big_label), Paragraph("autora", big_label),
              Paragraph("planinara", big_label), Paragraph("staza", big_label),
              Paragraph("zabeleženih prelazaka", big_label)]]
    t = Table(cards, colWidths=[34 * mm] * 5)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), light), ("BOX", (0, 0), (-1, -1), 0.6, green),
                           ("LINEAFTER", (0, 0), (-2, -1), 0.6, colors.white),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, 0), 10), ("BOTTOMPADDING", (0, 0), (-1, 0), 0),
                           ("TOPPADDING", (0, 1), (-1, 1), 2), ("BOTTOMPADDING", (0, 1), (-1, 1), 10)]))
    story += [t, Paragraph("Broj korisnika obuhvata i administratore (%d)." % c["admini"], small)]

    # --- top 5 autora ---
    story.append(Paragraph("Top 5 autora prema prosečnoj oceni", h2))
    if data["top_authors"]:
        rows = [["#", "Autor", "Prosečna ocena", "Broj ocena", "Broj staza"]]
        for i, a in enumerate(data["top_authors"], start=1):
            rows.append([str(i), "%s %s" % (a["first_name"], a["last_name"]),
                         "%.2f / 5" % a["avg_rating"], str(a["rating_count"]), str(a["trail_count"])])
        story.append(table(rows, [10 * mm, 62 * mm, 36 * mm, 28 * mm, 28 * mm]))
        story.append(Paragraph("Prosečna ocena je prosek svih ocena na stazama autora. Lista je pročitana iz "
                               + ("Redis keša." if data["top_from_cache"] else "baze i upisana u Redis keš."), small))
    else:
        story.append(Paragraph("Još nema ocenjenih staza.", body))

    # --- najposeceniji masiv ---
    story.append(Paragraph("Najposećeniji planinski masiv", h2))
    if data["most_visited"]:
        mv = data["most_visited"]
        story.append(Paragraph("<b>%s</b> – %d %s." % (
            mv["mountain_range"], mv["hikes"],
            plural(mv["hikes"], "zabeležen prelazak", "zabeležena prelaska", "zabeleženih prelazaka")), body))
        rows = [["Planinski masiv", "Broj prelazaka"]] + [[m["mountain_range"], str(m["hikes"])] for m in data["by_mountain"]]
        story += [Spacer(1, 6), table(rows, [110 * mm, 54 * mm])]
    else:
        story.append(Paragraph("Još nema zabeleženih prelazaka.", body))

    # --- ukupno prelazaka ---
    story.append(Paragraph("Ukupan broj zabeleženih prelazaka", h2))
    story.append(Paragraph("Na platformi je ukupno zabeleženo <b>%d</b> %s staza." % (
        c["hikes_total"], plural(c["hikes_total"], "prelazak", "prelaska", "prelazaka")), body))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("DejaVu", 8)
        canvas.setFillColor(grey)
        canvas.drawString(18 * mm, 10 * mm, "Platforma za razmenu planinarskih staza i uspona – DRS TIM 18")
        canvas.drawRightString(192 * mm, 10 * mm, "Strana %d" % doc.page)
        canvas.restoreState()

    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm,
                            title="Izveštaj platforme", author="Planinarske staze")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
