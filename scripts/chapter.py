#!/usr/bin/env python3
"""Lê um arquivo chapters/capitulo-N.md e devolve seus campos.

Formato esperado (igual ao da rotina manual):
    # Histórias de Amor — Capítulo N
    ## "Título do Capítulo"
    <texto do capítulo, ~150-200 palavras, terminando em gancho>
    Continua no Capítulo N+1.
    ## Narração do Reels (~30s, versão resumida)
    <texto da narração, ~30s falados>
"""
import re


class Chapter:
    def __init__(self, number, title, body, narration):
        self.number = number
        self.title = title
        self.body = body
        self.narration = narration
        self.next = number + 1

    @property
    def hook(self):
        """Primeira frase do corpo — usada como manchete do meio do Reels."""
        text = re.split(r"(?<=[.!?])\s+", self.body.strip(), maxsplit=1)[0]
        return text

    @property
    def excerpt(self):
        """Primeiras 2 frases do corpo — usadas na legenda."""
        parts = re.split(r"(?<=[.!?])\s+", self.body.strip())
        out = " ".join(parts[:2])
        return out if len(out) <= 280 else out[:277].rstrip() + "…"


def parse(path):
    text = open(path, encoding="utf-8").read()
    m = re.search(r"Capítulo\s+(\d+)", text)
    if not m:
        raise ValueError(f"sem número de capítulo em {path}")
    number = int(m.group(1))
    title_m = re.search(r'^##\s+"?([^"\n]+)"?\s*$', text, re.M)
    title = title_m.group(1).strip() if title_m else f"Capítulo {number}"
    narr_m = re.search(r"^##\s+Narração.*$", text, re.M)
    if not narr_m:
        raise ValueError(f"sem seção de narração em {path}")
    body = text[title_m.end():narr_m.start()].strip()
    narration = text[narr_m.end():].strip()
    if "TODO" in body or "ESCREVER AQUI" in body or "TODO" in narration:
        raise ValueError(f"capítulo {number} ainda é rascunho (tem TODO) — "
                         "termine o texto antes de publicar")
    if len(body.split()) < 50:
        raise ValueError(f"capítulo {number} curto demais "
                         f"({len(body.split())} palavras)")
    if len(narration.split()) < 20:
        raise ValueError(f"narração do capítulo {number} curta demais")
    return Chapter(number, title, body, narration)


if __name__ == "__main__":
    import sys
    ch = parse(sys.argv[1])
    print(f"Capítulo {ch.number}: {ch.title}")
    print(f"corpo: {len(ch.body.split())} palavras | "
          f"narração: {len(ch.narration.split())} palavras")
    print("gancho:", ch.hook)
