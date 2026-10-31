"""Upload decompression-bomb and output-size safety checks."""
from io import BytesIO

import pytest
from PIL import Image

from core import attachment


class _Upload(BytesIO):
    name = "photo.png"


def _png(width, height):
    stream = BytesIO()
    Image.new("RGB", (width, height), "navy").save(stream, format="PNG")
    return _Upload(stream.getvalue())


def test_image_pixel_guard_rejects_tiny_compressed_large_dimensions(monkeypatch):
    monkeypatch.setattr(attachment, "MAX_IMAGE_PIXELS", 4)
    with pytest.raises(ValueError, match="dimensions are too large"):
        attachment._prepare(_png(3, 3))


def test_large_photo_is_downscaled_and_reencoded():
    prepared = attachment._prepare(_png(1601, 10))
    with Image.open(BytesIO(prepared["data"])) as image:
        assert image.width <= 1600
        assert image.height == 10
        assert image.format == "PNG"
