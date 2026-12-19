"""Brand assets served from frontend/public (misión 2026-12-19-notif-correos-logo): every size the
web manifest declares matches the real PNG it points to, and favicon.ico is a real multi-size ICO."""
import json
import struct
from pathlib import Path

import pytest

PUBLIC = Path(__file__).resolve().parents[2] / "frontend" / "public"
MANIFEST = json.loads((PUBLIC / "manifest.json").read_text(encoding="utf-8"))


def png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    assert head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR", path.name
    return struct.unpack(">II", head[16:24])


def declared_icons():
    for icon in MANIFEST["icons"]:
        yield icon
    for shortcut in MANIFEST.get("shortcuts", []):
        yield from shortcut.get("icons", [])


@pytest.mark.parametrize("icon", [i for i in declared_icons() if i["src"].endswith(".png")], ids=lambda i: f"{i['src']}@{i['sizes']}")
def test_manifest_every_declared_png_size_is_the_real_one(icon):
    path = PUBLIC / icon["src"].lstrip("/")
    assert path.is_file(), icon["src"]
    w, h = png_size(path)
    assert icon["sizes"].split() == [f"{w}x{h}"], (icon["src"], icon["sizes"], (w, h))


def test_manifest_points_192_and_512_at_their_own_files():
    any_png = {i["sizes"]: i["src"] for i in MANIFEST["icons"] if i.get("purpose") == "any" and i["src"].endswith(".png")}
    assert any_png == {"192x192": "/korex-app-icon.png", "512x512": "/korex-app-icon-512.png"}


def test_favicon_ico_is_a_real_icon_with_16_32_48():
    data = (PUBLIC / "favicon.ico").read_bytes()
    assert data[:4] == b"\x00\x00\x01\x00"
    count = struct.unpack("<H", data[4:6])[0]
    sizes = set()
    for n in range(count):
        w, h, _, _, _, _, length, offset = struct.unpack("<BBBBHHII", data[6 + 16 * n: 22 + 16 * n])
        w, h = w or 256, h or 256
        assert offset + length <= len(data)
        image = data[offset:offset + length]
        if image[:8] == b"\x89PNG\r\n\x1a\n":
            assert struct.unpack(">II", image[16:24]) == (w, h)
        sizes.add((w, h))
    assert {(16, 16), (32, 32), (48, 48)} <= sizes
