"""Security audit regression checks; never reveal credential-like literals."""
import re
from pathlib import Path


def test_sarvam_api_key_is_not_embedded_in_source():
    source = Path(__file__).resolve().parents[1] / "core" / "sarvam_speech.py"
    contents = source.read_text(encoding="utf-8")
    has_embedded_key = re.search(r"[\"']sk_[A-Za-z0-9_-]{12,}[\"']", contents) is not None
    assert not has_embedded_key, "Potential embedded provider credential found; value intentionally redacted."
