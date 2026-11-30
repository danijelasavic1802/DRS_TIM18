"""Cuvanje otpremljenih slika (profilne slike, a kasnije i slike staza/komentara)."""
import os
import uuid

from werkzeug.exceptions import BadRequest

from settings import Settings

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}

# Prvi bajtovi fajla po kojima prepoznajemo da je to zaista slika
_SIGNATURES = [
    (b"\xff\xd8\xff", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
]


def _detect_image_type(head):
    for signature, kind in _SIGNATURES:
        if head.startswith(signature):
            return kind
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def save_image(file_storage, subfolder):
    """
    Proverava i cuva sliku. Vraca relativnu putanju (npr. 'profiles/ab12.jpg')
    koja se upisuje u bazu, a slika je dostupna na /api/uploads/<putanja>.
    """
    if file_storage is None or not file_storage.filename:
        raise BadRequest("Izaberite sliku.")

    extension = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in file_storage.filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise BadRequest("Dozvoljeni formati slike su: JPG, PNG, WEBP i GIF.")

    data = file_storage.read()
    if len(data) > Settings.MAX_IMAGE_MB * 1024 * 1024:
        raise BadRequest("Slika može imati najviše %d MB." % Settings.MAX_IMAGE_MB)
    kind = _detect_image_type(data[:16])
    if kind is None:
        raise BadRequest("Fajl nije ispravna slika.")

    folder = os.path.join(Settings.UPLOAD_FOLDER, subfolder)
    os.makedirs(folder, exist_ok=True)
    filename = "%s.%s" % (uuid.uuid4().hex, "jpg" if kind == "jpg" else kind)
    with open(os.path.join(folder, filename), "wb") as out:
        out.write(data)
    return "%s/%s" % (subfolder, filename)


def delete_image(relative_path):
    if not relative_path:
        return
    full_path = os.path.abspath(os.path.join(Settings.UPLOAD_FOLDER, relative_path))
    if full_path.startswith(Settings.UPLOAD_FOLDER) and os.path.isfile(full_path):
        os.remove(full_path)
