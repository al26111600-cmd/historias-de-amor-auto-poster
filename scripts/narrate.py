#!/usr/bin/env python3
"""Narração em português com edge-tts (voz da Microsoft, gratuita, sem
chave de API). A rotina local usa narração pré-gerada; no runner o
edge-tts foi escolhido porque é um único `pip install`, sem baixar
modelo. Voz: pt-BR-FranciscaNeural (feminina, brasileira), ritmo +8%.
"""
import asyncio
import os
import subprocess

import edge_tts

VOICE = os.environ.get("TTS_VOICE", "pt-BR-FranciscaNeural")
RATE = os.environ.get("TTS_RATE", "+8%")


async def _speak(text, out):
    comm = edge_tts.Communicate(text, VOICE, rate=RATE)
    await comm.save(out)


def narrate(text, out):
    asyncio.run(_speak(text, out))
    if not os.path.exists(out) or os.path.getsize(out) < 1000:
        raise RuntimeError("edge-tts não gerou áudio")
    dur = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", out], capture_output=True, text=True, check=True
    ).stdout.strip()
    print(f"  narração: {out} ({float(dur):.1f}s, voz {VOICE})")
    return float(dur)


if __name__ == "__main__":
    import sys
    narrate(sys.argv[1], sys.argv[2])
