#!/usr/bin/env python3
"""Erzeugt die Grafiken und Videos im Branding von brand/brand.json.

Gestaltungsidee "Cue": Das Bild bleibt vorn. Dauerhaft sichtbar ist fast nichts, alles andere erscheint nur
bei einem Ereignis. Text liegt auf weichen Scrims statt in Kästen, und das einzige Grafikelement ist die
Haarlinie (der Unterstrich aus "dc_onair") im Verlauf Limette -> Orange. Der Hintergrund ist ein ruhiges Beatgrid
wie in der DJ-Software.

Benötigt: Python 3, Pillow, numpy und ffmpeg. Ergebnis: payload/assets/
Mit --placeholder-logo entsteht zusätzlich brand/logo.png (nur einmal nötig, danach liegt dort das eigene Logo).
Eigene Dateien (Logo, Hintergründe, Stinger) können später einfach unter
demselben Namen in payload/assets/ ersetzt werden, die Szenen bleiben gleich.
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "payload" / "assets"
FONTS = OUT / "fonts"
W, H = 1920, 1080
TAN = math.tan(math.radians(12))  # Neigung der Wisch-Kanten im Stinger
FPS = 60


def hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


BRAND = json.loads((ROOT / "brand" / "brand.json").read_text(encoding="utf-8"))
LIME = hex_rgb(BRAND["colors"]["primary"])
ORANGE = hex_rgb(BRAND["colors"]["secondary"])
INK = hex_rgb(BRAND["colors"]["dark"])
PAPER = hex_rgb(BRAND["colors"]["light"])
MUTED = hex_rgb(BRAND["colors"]["muted"])


def sg(size, bold=True):
    return ImageFont.truetype(str(FONTS / ("SportingGrotesque-Bold.otf" if bold else "SportingGrotesque-Regular.otf")), size)


def mono(size, bold=True):
    return ImageFont.truetype(str(FONTS / ("MartianMono-Bold.ttf" if bold else "MartianMono-Regular.ttf")), size)


def smoothstep(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ease_in_out(t):
    t = np.clip(t, 0.0, 1.0)
    return np.where(t < 0.5, 4 * t ** 3, 1 - (-2 * t + 2) ** 3 / 2)


def expo_out(t):
    t = np.clip(t, 0.0, 1.0)
    return np.where(t >= 1, 1.0, 1 - 2 ** (-10 * t))


def lerp_color(a, b, t):
    """Mischung im Farbton-Raum nahe an oklab: Limette -> Orange läuft über Gelb statt über Grau."""
    t = np.asarray(t, np.float32)[..., None]
    a, b = np.array(a, np.float32), np.array(b, np.float32)
    return a * (1 - t) + b * t


def tracked(img, xy, text, font, fill, tracking=0.0, anchor="l"):
    """Text mit Buchstabenabstand (Pillow kennt keinen). tracking in Pixeln. anchor: l, c oder r. Gibt die Breite zurück."""
    d = ImageDraw.Draw(img)
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * max(len(text) - 1, 0)
    x, y = xy
    if anchor == "c":
        x -= total / 2
    elif anchor == "r":
        x -= total
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=font, fill=fill)
        x += w + tracking
    return total


def hairline_gradient(width, height, alpha_stops=((0.0, 1.0), (1.0, 1.0)), vertical=False):
    """Haarlinie im Verlauf Limette -> Orange. alpha_stops: Liste (Position 0..1, Deckkraft)."""
    n = height if vertical else width
    pos = np.linspace(0, 1, n, dtype=np.float32)
    rgb = lerp_color(LIME, ORANGE, pos)
    xs, ys = zip(*alpha_stops)
    alpha = np.interp(pos, xs, ys)[:, None] * 255
    line = np.concatenate([rgb, alpha], axis=1).astype(np.uint8)  # (n, 4)
    arr = np.repeat(line[None, :, :], width if vertical else height, axis=0) if not vertical else np.repeat(line[:, None, :], width, axis=1)
    return Image.fromarray(arr, "RGBA")


def scrim(width, height, strength=0.72, fade=((0, 0), (1, 1)), axis="y", color=INK):
    """Weiche Abdunklung als Verlauf (kein Kasten). fade: Stützstellen (Position, Anteil) entlang der Achse."""
    n = height if axis == "y" else width
    pos = np.linspace(0, 1, n, dtype=np.float32)
    xs, ys = zip(*fade)
    a = smoothstep(0, 1, np.interp(pos, xs, ys)) * strength * 255
    arr = np.zeros((height, width, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = (a[:, None] if axis == "y" else a[None, :]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def paste_line(img, line, xy):
    img.alpha_composite(line, xy)


# --- Bilder -----------------------------------------------------------------

def frame_cam(path):
    """Haarlinien-Rahmen um ein Kamerabild mit kleinen Limetten-Ecken (Innenfläche transparent)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=PAPER + (70,), width=3)
    arm, thick = 70, 7
    for x, y, dx, dy in ((0, 0, 1, 1), (W, 0, -1, 1), (0, H, 1, -1), (W, H, -1, -1)):
        d.rectangle(sorted_box(x, y, x + dx * arm, y + dy * thick), fill=LIME + (255,))
        d.rectangle(sorted_box(x, y, x + dx * thick, y + dy * arm), fill=LIME + (255,))
    img.save(path, optimize=True)


def sorted_box(x0, y0, x1, y1):
    return [min(x0, x1), min(y0, y1), max(x0, x1) - 1, max(y0, y1) - 1]


def lower_third(path):
    """Namens-Einblendung: weicher Scrim von links, senkrechte Haarlinie im Verlauf. Name und Zeile liegen als Textquellen darüber."""
    w, h = 820, 170
    img = scrim(w, h, 0.66, fade=((0, 1), (0.55, 0.6), (1, 0)), axis="x")
    edge = scrim(w, h, 1.0, fade=((0, 0), (0.4, 1), (0.6, 1), (1, 0)), axis="y")  # oben und unten weich ausblenden
    a = np.asarray(img).copy()
    a[..., 3] = (a[..., 3].astype(np.float32) * np.asarray(edge)[..., 3] / 255).astype(np.uint8)
    img = Image.fromarray(a, "RGBA")
    paste_line(img, hairline_gradient(4, 118, vertical=True), (0, 26))
    img.save(path, optimize=True)


def ticker_bar(path):
    """Laufband-Untergrund: Scrim von unten und oben eine Haarlinie. Das Laufband selbst ist eine Textquelle."""
    w, h = W, 118
    img = scrim(w, h, 0.80, fade=((0, 0), (0.55, 0.85), (1, 1)))
    paste_line(img, hairline_gradient(w, 2, ((0, 0.95), (0.55, 0.6), (1, 0.0))), (0, 58))
    img.save(path, optimize=True)


def partner_plate(path):
    """Partner-Zeile: kleiner Scrim von rechts, senkrechte orange Haarlinie. Logo-Feld links, Name als Textquelle."""
    w, h = 360, 72
    img = scrim(w, h, 0.62, fade=((0, 0), (0.45, 1), (1, 1)), axis="x")
    edge = scrim(w, h, 1.0, fade=((0, 0), (0.4, 1), (0.6, 1), (1, 0)), axis="y")
    a = np.asarray(img).copy()
    a[..., 3] = (a[..., 3].astype(np.float32) * np.asarray(edge)[..., 3] / 255).astype(np.uint8)
    img = Image.fromarray(a, "RGBA")
    ImageDraw.Draw(img).rectangle([0, 14, 2, h - 15], fill=ORANGE + (255,))
    img.save(path, optimize=True)


def partner_logo_placeholder(path):
    """Neutraler Platzhalter (gestrichelter orange Rahmen, Plus). Die echte Datei bleibt lokal beim Nutzer."""
    size = 128
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i in range(6, size - 6, 16):
        for (x, y) in ((i, 6), (i, size - 8), (6, i), (size - 8, i)):
            d.rectangle([x, y, x + 8, y + 1] if y in (6, size - 8) else [x, y, x + 1, y + 8], fill=ORANGE + (255,))
    d.rectangle([size // 2 - 20, size // 2 - 3, size // 2 + 19, size // 2 + 2], fill=ORANGE + (255,))
    d.rectangle([size // 2 - 3, size // 2 - 20, size // 2 + 2, size // 2 + 19], fill=ORANGE + (255,))
    img.save(path, optimize=True)


def placeholder_logo(path, s=512, ground=False):
    """Eigenes Platzhalter-Logo: Wortmarke "DC" und der Unterstrich aus dc_onair als Limetten-Linie.
    ground=True: auf Tinte (App-Symbol). Wird später durch das eigene Logo ersetzt."""
    img = Image.new("RGBA", (s, s), INK + (255,) if ground else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = sg(int(s * 0.40))
    l, t, r, b = d.textbbox((0, 0), "DC", font=f)
    tw = r - l
    x, y = (s - tw) / 2 - l, s * 0.27 - t
    d.text((x, y), "DC", font=f, fill=PAPER + (255,))
    bar_y = int(s * 0.66)
    d.rectangle([int((s - tw) / 2), bar_y, int((s + tw) / 2), bar_y + max(int(s * 0.045), 3)], fill=LIME + (255,))
    img.save(path, optimize=True)


def grid_overlay(draw_target, w, h, step=96, alpha=14):
    """Feine senkrechte Beatgrid-Linien (jede vierte kräftiger)."""
    d = ImageDraw.Draw(draw_target)
    for i, x in enumerate(range(0, w, step)):
        d.rectangle([x, 0, x + 1, h], fill=PAPER + ((alpha * 2 if i % 4 == 0 else alpha),))


def cam_offline(path, label):
    base = Image.new("RGBA", (W, H), INK + (255,))
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    grid_overlay(grid, W, H)
    base.alpha_composite(grid)
    base.alpha_composite(scrim(W, H, 0.55, fade=((0, 1), (0.5, 0), (1, 1)), axis="x"))  # Ränder dunkler
    tracked(base, (W / 2, 452), "KAMERA NICHT VERBUNDEN", sg(64), PAPER + (255,), tracking=3, anchor="c")
    paste_line(base, hairline_gradient(220, 3), ((W - 220) // 2, 552))
    tracked(base, (W / 2, 584), label.upper(), mono(22), LIME + (255,), tracking=7, anchor="c")
    base.convert("RGB").save(path, optimize=True)


# --- Videos -------------------------------------------------------------------

def encode(frames, args, out, size=(W, H), fps=FPS):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), *args["in"],
           "-i", "-", *args["out"], str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for frame in frames:
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("ffmpeg fehlgeschlagen: " + " ".join(cmd))


def bg_frames(seconds=8):
    """Ruhiges Beatgrid auf Tinte: senkrechte Haarlinien wandern langsam, jede vierte ist kräftiger, dazu feines Korn
    und eine leichte Randabdunklung. Nach genau einer Rasterperiode schließt sich die Schleife nahtlos."""
    n = seconds * FPS
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    grain = rng.normal(0, 2.2, (H, W, 1)).astype(np.float32)  # ein festes Korn, damit das Video klein bleibt
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    vignette = (1 - 0.38 * smoothstep(0.55, 1.45, r))[..., None]
    step, period = 96, 96 * 4
    base = np.array(INK, np.float32)
    paper = np.array(PAPER, np.float32)
    xs = np.arange(W, dtype=np.float32)
    for i in range(n):
        shift = i / n * period
        pos = (xs + shift) % period
        line = (pos % step) < 2
        strong = line & (pos < 2)
        a = np.where(strong, 0.085, np.where(line, 0.04, 0.0)).astype(np.float32)[None, :, None]
        frame = (base[None, None, :] * (1 - a) + paper[None, None, :] * a + grain) * vignette
        yield np.clip(frame, 0, 255).astype(np.uint8)


def bg_loop(path):
    encode(bg_frames(), {"in": ["-pix_fmt", "rgb24"],
                         "out": ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
                                 "-movflags", "+faststart", "-an"]}, path)


def live_tag(path):
    """LIVE-Zeichen: ein ruhig atmender Punkt und der Schriftzug, ohne Kasten. 2 Sekunden Loop, VP9 mit Alpha."""
    w, h = 118, 32
    frames = []
    total = FPS * 2
    for i in range(total):
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pulse = 0.5 + 0.5 * math.cos(2 * math.pi * i / total)
        a = int(110 + 145 * pulse)
        d.ellipse([2, 10, 13, 21], fill=ORANGE + (a,))
        tracked(img, (26, 6), "LIVE", mono(17), PAPER + (255,), tracking=4)
        frames.append(np.asarray(img))
    encode(iter(frames), {"in": ["-pix_fmt", "rgba"],
                          "out": ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "30",
                                  "-auto-alt-ref", "0", "-an"]}, path, size=(w, h))


# --- Stinger-Übergang (VP9 mit Alpha) ------------------------------------------

STINGER_SECONDS = 1.1


def stinger_frames(logo):
    """Eine Tintenfläche zieht schräg durchs Bild. Vorn läuft eine Limetten-Haarlinie, dahinter eine orange.
    In der Mitte zeichnet sich der Unterstrich der Wortmarke. Volle Abdeckung um 0,52 s (Übergangspunkt)."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u = x + y * TAN
    umax = W + H * TAN + 4
    ink = np.array(INK, np.float32)
    lime = np.array(LIME, np.float32)
    orange = np.array(ORANGE, np.float32)
    mark = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(mark)
    f = sg(300)
    l, t, r, b = d.textbbox((0, 0), "DC", font=f)
    tw = r - l
    tx, ty = (W - tw) / 2 - l, H / 2 - 235 - t
    bar = (int((W - tw) / 2), int(H / 2 + 120), tw, 12)
    for i in range(round(STINGER_SECONDS * FPS)):
        t_s = i / FPS
        front = float(expo_out((t_s - 0.00) / 0.42)) * umax
        back = float(expo_out((t_s - 0.58) / 0.42)) * umax
        rgba = np.zeros((H, W, 4), np.float32)
        panel = (u < front) & (u >= back)
        rgba[panel, :3] = ink
        rgba[panel, 3] = 255
        # Haarlinien vorn (Limette) und mit Abstand dahinter (Orange); beim Abzug gespiegelt
        for pos, w_px, color, sign in ((front, 6, lime, -1), (front - 38, 3, orange, -1), (back, 6, lime, 1), (back + 38, 3, orange, 1)):
            if pos <= 0 or pos >= umax:
                continue
            sel = panel & (np.abs(u - pos - sign * w_px / 2) < w_px / 2)
            rgba[sel, :3] = color
        frame = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA")
        # Wortmarke: steigt auf, danach zeichnet sich der Unterstrich von links nach rechts
        rise = float(expo_out((t_s - 0.26) / 0.34))
        fade_out = float(1 - smoothstep(0.62, 0.78, t_s))
        if rise > 0 and fade_out > 0:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            ld.text((tx, ty + (1 - rise) * 46), "DC", font=f, fill=PAPER + (int(255 * rise * fade_out),))
            draw = float(expo_out((t_s - 0.38) / 0.30))
            if draw > 0:
                ld.rectangle([bar[0], bar[1], bar[0] + int(bar[2] * draw), bar[1] + bar[3]], fill=LIME + (int(255 * fade_out),))
            frame.alpha_composite(layer)
        out = np.asarray(frame).copy()
        out[~panel, 3] = 0  # die Wortmarke bleibt auf der Tintenfläche, nichts ragt darüber hinaus
        yield out


def stinger(path, logo):
    encode(stinger_frames(logo), {"in": ["-pix_fmt", "rgba"],
                                  "out": ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "30",
                                          "-auto-alt-ref", "0", "-an"]}, path)


def main():
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg wird benötigt (macOS: brew install ffmpeg, Linux: apt install ffmpeg).")
    for sub in ("branding", "overlays", "video", "fonts"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    if "--placeholder-logo" in sys.argv:
        placeholder_logo(ROOT / "brand" / "logo.png")
        placeholder_logo(ROOT / "build" / "icon.png", 1024, ground=True)  # Installer-App-Symbol
        placeholder_logo(ROOT / "electron" / "renderer" / "logo.png", 1024, ground=True)
    logo = OUT / "branding" / "logo.png"
    shutil.copyfile(ROOT / "brand" / "logo.png", logo)
    frame_cam(OUT / "overlays" / "frame_cam.png")
    lower_third(OUT / "overlays" / "lower_third.png")
    ticker_bar(OUT / "overlays" / "ticker.png")
    partner_plate(OUT / "overlays" / "partner_plate.png")
    if not (OUT / "branding" / "partner_logo.png").exists():  # eine vorhandene (lokale) Datei nie überschreiben
        partner_logo_placeholder(OUT / "branding" / "partner_logo.png")
    for cam in BRAND["cameras"]:
        cam_offline(OUT / "overlays" / f"cam_offline_{cam['id']}.png", cam["label"])
    bg_loop(OUT / "video" / "bg_loop.mp4")
    live_tag(OUT / "video" / "live_tag.webm")
    stinger(OUT / "video" / "stinger.webm", logo)
    for old in ("eq_bars.webm", "eq_bars_gradient.webm"):  # Equalizer-Balken gibt es im neuen Design nicht mehr
        (OUT / "video" / old).unlink(missing_ok=True)
    ticker = OUT / "ticker.txt"
    if not ticker.exists():  # vorhandene (lokale) Laufband-Datei nie überschreiben
        ticker.write_text(BRAND["ticker"] * 2 + "\n", encoding="utf-8")
    print("Assets erzeugt in", OUT)


if __name__ == "__main__":
    main()
