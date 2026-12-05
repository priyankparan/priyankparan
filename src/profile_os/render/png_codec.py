"""PNG decoder/encoder with Pillow fast-path and pure Python stdlib fallback."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

try:
    from PIL import Image as _PILImage  # type: ignore[import-not-found]
except ImportError:
    _PILImage = None

RGBPixel = tuple[int, int, int]


def read_png_dimensions(path: Path) -> tuple[int, int]:
    if _PILImage is not None:
        with _PILImage.open(path) as im:
            return im.size
    with path.open("rb") as f:
        sig = f.read(8)
        if sig != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"Not a PNG file: {path}")
        _ln, typ = struct.unpack(">I4s", f.read(8))
        if typ != b"IHDR":
            raise ValueError(f"Invalid PNG header in {path}")
        w, h = struct.unpack(">II", f.read(8))
        return int(w), int(h)


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def load_rgb_image(path: Path) -> tuple[int, int, list[RGBPixel]]:
    if _PILImage is not None:
        with _PILImage.open(path) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            raw = rgb.tobytes()
            return w, h, [(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, len(raw), 3)]

    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Pure-stdlib decoder requires PNG format: {path}")

    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    idat = bytearray()
    palette: list[RGBPixel] = []

    while pos < len(data):
        length, ctype = struct.unpack(">I4s", data[pos : pos + 8])
        pos += 8
        chunk = data[pos : pos + length]
        pos += length + 4
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _comp, _flt, interlace = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"PLTE":
            palette = [(chunk[i], chunk[i + 1], chunk[i + 2]) for i in range(0, len(chunk), 3)]
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break

    if bit_depth != 8 or interlace != 0:
        raise ValueError(f"Unsupported PNG variant (bit_depth={bit_depth}, interlace={interlace})")

    bpp_map = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    bpp = bpp_map[color_type]
    raw = zlib.decompress(bytes(idat))
    stride = width * bpp
    recon = bytearray(height * stride)

    idx = 0
    for y in range(height):
        flt = raw[idx]
        idx += 1
        row_start = y * stride
        prev_start = (y - 1) * stride
        for x in range(stride):
            val = raw[idx]
            idx += 1
            a = recon[row_start + x - bpp] if x >= bpp else 0
            b = recon[prev_start + x] if y > 0 else 0
            c = recon[prev_start + x - bpp] if (y > 0 and x >= bpp) else 0
            if flt == 0:
                out_b = val
            elif flt == 1:
                out_b = (val + a) & 0xFF
            elif flt == 2:
                out_b = (val + b) & 0xFF
            elif flt == 3:
                out_b = (val + ((a + b) >> 1)) & 0xFF
            elif flt == 4:
                out_b = (val + _paeth(a, b, c)) & 0xFF
            else:
                raise ValueError(f"Unknown PNG filter {flt}")
            recon[row_start + x] = out_b

    pixels: list[RGBPixel] = []
    if color_type == 2:
        for i in range(0, len(recon), 3):
            pixels.append((recon[i], recon[i + 1], recon[i + 2]))
    elif color_type == 6:
        for i in range(0, len(recon), 4):
            a = recon[i + 3] / 255.0
            r = int(recon[i] * a + 9 * (1 - a))
            g = int(recon[i + 1] * a + 14 * (1 - a))
            b = int(recon[i + 2] * a + 17 * (1 - a))
            pixels.append((r, g, b))
    elif color_type == 0:
        for v in recon:
            pixels.append((v, v, v))
    elif color_type == 4:
        for i in range(0, len(recon), 2):
            v = recon[i]
            pixels.append((v, v, v))
    elif color_type == 3:
        for v in recon:
            pixels.append(palette[v] if v < len(palette) else (0, 0, 0))

    return width, height, pixels


def crop_rgb(
    width: int,
    height: int,
    pixels: list[RGBPixel],
    box: tuple[int, int, int, int],
) -> tuple[int, int, list[RGBPixel]]:
    x0, y0, x1, y1 = box
    x0 = max(0, min(width - 1, x0))
    y0 = max(0, min(height - 1, y0))
    x1 = max(x0 + 1, min(width, x1))
    y1 = max(y0 + 1, min(height, y1))
    out: list[RGBPixel] = []
    for y in range(y0, y1):
        row = y * width
        out.extend(pixels[row + x0 : row + x1])
    return x1 - x0, y1 - y0, out


def resize_box_rgb(
    width: int,
    height: int,
    pixels: list[RGBPixel],
    target_w: int,
    target_h: int,
) -> list[RGBPixel]:
    out: list[RGBPixel] = []
    sx = width / target_w
    sy = height / target_h
    for ty in range(target_h):
        y0 = int(ty * sy)
        y1 = max(y0 + 1, min(height, int((ty + 1) * sy)))
        for tx in range(target_w):
            x0 = int(tx * sx)
            x1 = max(x0 + 1, min(width, int((tx + 1) * sx)))
            sr = sg = sb = cnt = 0
            for y in range(y0, y1):
                base = y * width
                for x in range(x0, x1):
                    r, g, b = pixels[base + x]
                    sr += r
                    sg += g
                    sb += b
                    cnt += 1
            out.append((sr // cnt, sg // cnt, sb // cnt))
    return out


def _png_chunk(ctype: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + ctype + payload + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF)


def write_rgb_png(path: Path, width: int, height: int, rgb_bytes: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if _PILImage is not None:
        im = _PILImage.frombytes("RGB", (width, height), rgb_bytes)
        im.save(path, format="PNG", optimize=True)
        return

    raw_rows = bytearray()
    stride = width * 3
    for y in range(height):
        raw_rows.append(0)
        start = y * stride
        raw_rows.extend(rgb_bytes[start : start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    compressed = zlib.compress(bytes(raw_rows), level=6)
    png = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", compressed) + _png_chunk(b"IEND", b"")
    path.write_bytes(png)
