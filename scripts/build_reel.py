#!/usr/bin/env python3
"""Monta o Reels 1080x1920 do capítulo — porte do make_reels.sh da
rotina manual: uma imagem romântica com zoom lento durante toda a
narração e textos na tela por blocos:
  0–5s: selo HISTÓRIAS DE AMOR + "Capítulo N"
  5–12s: título do capítulo (2 linhas)
  12s–(fim-4s): gancho (primeira frase do capítulo, 2 linhas)
  últimos 4s: "Continua no Capítulo N+1..." + "Capítulo N+1"

A largura real da DejaVuSans-Bold é ~0,78×fontsize por caractere — por
isso o tamanho da fonte é calculado com medição real (PIL) para cada
linha caber em 1000 px.
"""
import os
import subprocess
import sys

from PIL import ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapter import parse  # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT2 = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
W, H = 1080, 1920
MAX_W = 1000


def _measure(text, size):
    return ImageFont.truetype(FONT, size).getlength(text)


def fit_size(text, start=80, minimum=44):
    size = start
    while size > minimum and _measure(text, size) > MAX_W:
        size -= 2
    return size


def split_line(text, max_chars=16):
    """Divide um texto em 2 linhas curtas e equilibradas."""
    words = text.split()
    if len(text) <= max_chars:
        return [text]
    best, best_diff = None, 10 ** 9
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        diff = abs(len(a) - len(b))
        if max(len(a), len(b)) <= 20 and diff < best_diff:
            best, best_diff = (a, b), diff
    if best:
        return list(best)
    half = len(words) // 2
    return [" ".join(words[:half]), " ".join(words[half:])]


def _esc(text):
    return (text.replace("\\", "\\\\").replace("'", "\\'")
                .replace(":", "\\:").replace("%", "\\%"))


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falhou: {r.stderr[-800:]}")
    return r


def duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], capture_output=True, text=True, check=True
    ).stdout.strip()
    return float(out)


def build_reel(scene_path, audio_path, chapter, out):
    dur = duration(audio_path)
    frames = max(1, int(dur * 30))
    title_lines = split_line(chapter.title.upper())
    hook_lines = split_line(chapter.hook)
    t_end = round(dur - 4, 2)
    if t_end <= 13:
        t_end = round(dur - 2, 2)

    def dt(text, size, y, t0, t1, color="white", fontfile=FONT, box=True):
        boxpart = (":box=1:boxcolor=black@0.45:boxborderw=24"
                   if box else "")
        return (f"drawtext=fontfile={fontfile}:text='{_esc(text)}':"
                f"fontsize={size}:fontcolor={color}:borderw=2:"
                f"bordercolor=black@0.8{boxpart}:x=(w-text_w)/2:y={y}:"
                f"enable='between(t,{t0},{t1})'")

    parts = [
        dt("HISTÓRIAS DE AMOR", 62, 110, 0, 5, box=False),
        dt(f"Capítulo {chapter.number}", 46, 190, 0, 5,
           fontfile=FONT2, box=False),
    ]
    y = 700
    for ln in title_lines:
        parts.append(dt(ln, fit_size(ln), y, 5, 12))
        y += 90
    y = 700
    for ln in hook_lines:
        parts.append(dt(ln, fit_size(ln, start=58, minimum=40), y, 12, t_end))
        y += 75
    parts.append(dt(f"Continua no Capítulo {chapter.next}...",
                    fit_size(f"Continua no Capítulo {chapter.next}...",
                             start=68), 820, t_end, round(dur, 2),
                    color="#ffc2d9"))
    parts.append(dt(f"Capítulo {chapter.next}", 50, 920, t_end,
                    round(dur, 2), fontfile=FONT2, box=False))

    filt = (
        "[0:v]scale=1620:2880,"
        f"zoompan=z='1.0+0.10*on/{frames}':x='iw/2-(iw/zoom/2)':"
        f"y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,format=yuv420p,"
        + ",".join(parts) + "[v]"
    )
    _run(["ffmpeg", "-y", "-loop", "1", "-i", scene_path, "-i", audio_path,
          "-filter_complex", filt, "-map", "[v]", "-map", "1:a",
          "-t", str(round(dur, 2)), "-c:v", "libx264", "-pix_fmt", "yuv420p",
          "-r", "30", "-c:a", "aac", "-b:a", "128k",
          "-movflags", "+faststart", out])
    info = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
         "-show_entries", "stream=width,height,codec_name",
         "-of", "default=noprint_wrappers=1", out],
        capture_output=True, text=True, check=True).stdout
    print(f"  reels pronto: {out} ({dur:.1f}s)\n{info.strip()}")
    return out


if __name__ == "__main__":
    ch = parse(sys.argv[1])
    build_reel(sys.argv[2], sys.argv[3], ch, sys.argv[4])
