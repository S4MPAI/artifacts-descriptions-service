import base64
from io import BytesIO

from PIL import Image

from app.generation.base import PreparedImage

MAX_SIDE = 1024
JPEG_QUALITY = 85
FORMAT = "JPEG"


def prepare_images(images_bytes: list[bytes]) -> list[PreparedImage]:
    prepared_images: list[PreparedImage] = []
    for raw in images_bytes:
        with Image.open(BytesIO(raw)) as img:
            img = img.convert("RGB")
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            buffer = BytesIO()
            img.save(buffer, format=FORMAT, quality=JPEG_QUALITY)

            image_b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
            prepared_images.append(PreparedImage(Image.MIME[FORMAT], image_b64))
    return prepared_images
