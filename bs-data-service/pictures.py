"""Opening pictures from the internet, carefully: only the kinds we use, and none so big that it fills the memory."""
import io

from PIL import Image

KINDS = "JPEG", "PNG", "GIF"                                # Pillow can read 40 more, and those are where its bugs live
MOST = 40_000_000                                           # pixels


def look(body):
    im = Image.open(io.BytesIO(body), formats=KINDS)
    if im.width * im.height > MOST:
        raise ValueError(f"a picture of {im.width} x {im.height}")
    return im
