#!/usr/bin/env python3
"""Monta o pôster 1080x1350 de um capítulo — porte do make_poster.py da
rotina manual, parametrizado por capítulo: imagem romântica da cena,
faixas escuras para o texto, selo HISTÓRIAS DE AMOR, número do
capítulo, título e "Continua no Capítulo N+1...".
"""
import os
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapter import parse  # noqa: E402

W, H = 1080, 1350


def font(name, size):
    for p in (f"/usr/share/fonts/truetype/dejavu/{name}",):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_poster(scene_path, chapter, out):
    img = Image.open(scene_path).convert("RGB")
    iw, ih = img.size
    scale = max(W / iw, H / ih)
    img = img.resize((int(iw * scale) + 1, int(ih * scale) + 1), Image.LANCZOS)
    x = (img.width - W) // 2
    y = (img.height - H) // 2
    img = img.crop((x, y, x + W, y + H))

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.rectangle([0, 0, W, 260], fill=(40, 8, 28, 150))
    d.rectangle([0, H - 330, W, H], fill=(40, 8, 28, 175))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    d = ImageDraw.Draw(img)

    f_seal = font("DejaVuSans-Bold.ttf", 44)
    f_title = font("DejaVuSans-Bold.ttf", 78)
    f_sub = font("DejaVuSans.ttf", 40)
    f_cap = font("DejaVuSans-Bold.ttf", 46)

    def center(y, text, f, fill, stroke=2):
        d.text((W // 2, y), text, font=f, fill=fill, anchor="ma",
               stroke_width=stroke, stroke_fill=(30, 5, 20))

    center(36, "❤  HISTÓRIAS DE AMOR  ❤", f_seal, (255, 190, 210))
    center(100, f"Capítulo {chapter.number}", f_sub, (255, 255, 255))

    lines = textwrap.wrap(chapter.title, width=22)
    y = H - 310
    for ln in lines:
        center(y, ln, f_title, (255, 255, 255))
        y += 92
    center(y + 8, f"Continua no Capítulo {chapter.next}... ❤",
           f_cap, (255, 190, 210))

    img.save(out, quality=92)
    print(f"  pôster: {out} {img.size}")
    return out


if __name__ == "__main__":
    ch = parse(sys.argv[1])
    make_poster(sys.argv[2], ch, sys.argv[3])
