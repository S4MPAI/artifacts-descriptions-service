import base64
from io import BytesIO

from PIL import Image

MAX_SIDE = 1024
JPEG_QUALITY = 85


def prepare_images_as_base64(images_bytes: list[bytes]) -> list[str]:
    prepared: list[str] = []
    for raw in images_bytes:
        with Image.open(BytesIO(raw)) as img:
            img = img.convert("RGB")
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            buffer = BytesIO()
            img.save(buffer, format="JPEG", quality=JPEG_QUALITY)
            prepared.append(base64.b64encode(buffer.getvalue()).decode("utf-8"))
    return prepared
