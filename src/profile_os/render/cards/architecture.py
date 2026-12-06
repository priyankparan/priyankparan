"""Deterministic hardware block diagram SVG card for the flagship PocketNet v1 build."""

from __future__ import annotations

from ...model import Profile, Theme
from ..svg import card_shell, svg_text


def render_architecture_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    w, h = 900, 268
    pal = theme.palette(variant)
    font = theme.font_mono

    project_name = (profile.building.project if profile.building else "PocketNet").upper()

    s: list[str] = []
    s.append(
        svg_text(
            28,
            38,
            f"{project_name} V1 // SYSTEM BLOCK DIAGRAM",
            fill=pal.accent,
            font=font,
            size=13,
            weight=700,
            letter_spacing="2.2",
        )
    )
    s.append(
        svg_text(
            w - 28,
            38,
            "EARLY SETUP · BOARD & DISPLAY SELECTION",
            fill=pal.accent2,
            font=font,
            size=10,
            weight=700,
            anchor="end",
        )
    )
    s.append(f'<line x1="28" x2="{w - 28}" y1="50" y2="50" stroke="{pal.border}"/>')

    # Connecting signal bus lines (rendered behind boxes)
    # Left USB-C Power -> Center ESP32-S3
    s.append(f'<line x1="196" y1="108" x2="318" y2="108" stroke="{pal.accent}" stroke-width="1.6"/>')
    s.append(f'<polygon points="318,108 310,104 310,112" fill="{pal.accent}"/>')

    # Left Desktop Companion <-> Center ESP32-S3 (USB-CDC)
    s.append(f'<line x1="196" y1="176" x2="318" y2="176" stroke="{pal.accent2}" stroke-width="1.6" stroke-dasharray="4 3"/>')
    s.append(f'<polygon points="318,176 310,172 310,180" fill="{pal.accent2}"/>')
    s.append(f'<polygon points="196,176 204,172 204,180" fill="{pal.accent2}"/>')

    # Center ESP32-S3 -> Right 3 subsystem blocks
    for ty, col in ((90, pal.accent), (144, pal.accent), (198, pal.accent2)):
        s.append(f'<path d="M518 {ty} H572" fill="none" stroke="{col}" stroke-width="1.6"/>')
        s.append(f'<polygon points="572,{ty} 564,{ty - 4} 564,{ty + 4}" fill="{col}"/>')

    # Wire labels
    s.append(svg_text(257, 100, "5V / 3.3V", fill=pal.muted, font=font, size=9, anchor="middle"))
    s.append(svg_text(257, 168, "USB-CDC", fill=pal.muted, font=font, size=9, anchor="middle"))
    s.append(svg_text(545, 82, "2.4GHz", fill=pal.muted, font=font, size=9, anchor="middle"))
    s.append(svg_text(545, 136, "BUS", fill=pal.muted, font=font, size=9, anchor="middle"))
    s.append(svg_text(545, 190, "SPI/IO", fill=pal.muted, font=font, size=9, anchor="middle"))

    # Left top box: USB-C Power
    s.append(f'<rect x="28" y="76" width="168" height="58" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
    s.append(svg_text(42, 98, "USB-C POWER", fill=pal.accent, font=font, size=11, weight=700))
    s.append(svg_text(42, 118, "5V Input -> 3.3V LDO", fill=pal.muted, font=font, size=10))

    # Left bottom box: Optional Python Companion
    s.append(f'<rect x="28" y="148" width="168" height="58" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
    s.append(svg_text(42, 170, "PYTHON COMPANION", fill=pal.accent2, font=font, size=11, weight=700))
    s.append(svg_text(42, 190, "Logs & Serial CLI (Opt)", fill=pal.muted, font=font, size=10))

    # Center box: ESP32-S3 MCU Core
    s.append(
        f'<rect x="318" y="70" width="200" height="148" rx="10" fill="{pal.panel}" stroke="{pal.accent}" stroke-width="1.5"/>'
    )
    s.append(svg_text(418, 98, "ESP32-S3 CORE", fill=pal.accent, font=font, size=14, weight=700, anchor="middle"))
    s.append(svg_text(418, 118, "Dual-Core LX7 · C / IDF", fill=pal.text, font=font, size=10, anchor="middle"))
    s.append(f'<line x1="336" x2="500" y1="132" y2="132" stroke="{pal.border}" stroke-dasharray="2 3"/>')
    s.append(svg_text(418, 152, "Task Scheduler & UI", fill=pal.muted, font=font, size=10, anchor="middle"))
    s.append(svg_text(418, 170, "Authorized Net Checks", fill=pal.muted, font=font, size=10, anchor="middle"))
    s.append(svg_text(418, 188, "Bus & GPIO Diagnostics", fill=pal.muted, font=font, size=10, anchor="middle"))
    s.append(svg_text(418, 206, "STATUS: PLANNED V1", fill=pal.accent2, font=font, size=9, weight=700, anchor="middle"))

    # Right 3 subsystem blocks
    right_blocks = [
        (68, "WI-FI / BLE DISCOVERY", "Passive SSID/RSSI, Ping, DNS", pal.accent),
        (122, "HARDWARE DIAGNOSTICS", "UART Terminal, I2C Scan, GPIO", pal.accent),
        (176, "LOCAL INTERFACE", "Compact Display + Nav Buttons", pal.accent2),
    ]
    for ry, title_txt, desc_txt, title_col in right_blocks:
        s.append(f'<rect x="572" y="{ry}" width="300" height="44" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
        s.append(svg_text(586, ry + 19, title_txt, fill=title_col, font=font, size=11, weight=700))
        s.append(svg_text(586, ry + 35, desc_txt, fill=pal.muted, font=font, size=10))

    # Scope & ethics footer inside diagram
    s.append(f'<line x1="28" x2="{w - 28}" y1="234" y2="234" stroke="{pal.border}"/>')
    s.append(
        svg_text(
            28,
            252,
            "SCOPE: Authorized lab diagnostics & learning instrument · No exploitation or monitor-mode capture in v1",
            fill=pal.muted,
            font=font,
            size=10,
        )
    )

    return card_shell(
        w,
        h,
        title=f"{project_name} v1 system block diagram",
        aria_label=f"System block diagram of {project_name} v1 showing USB-C power, ESP32-S3 core, Wi-Fi/BLE passive discovery, UART/I2C/GPIO diagnostics, display interface, and optional Python companion",
        theme=theme,
        variant=variant,
        body="".join(s),
    )
