#!/usr/bin/env python3
"""Ajuda a repor a fila de capítulos (uso LOCAL, no computador — não
roda no GitHub Actions, porque escrever romance precisa do Muse, e o
Actions não tem acesso a ele sem uma chave paga de LLM).

O que ele faz:
  1. Lê o último capítulo publicado/escrito (chapters/capitulo-N.md).
  2. Cria chapters/capitulo-(N+1).md como RASCUNHO, com os campos
     vazios marcados com TODO (o run.py se recusa a publicar rascunho).
  3. Imprime o prompt exato para colar no Muse, já com o capítulo
     anterior embutido, para ele escrever a continuação.

Depois: peça ao Muse para escrever o capítulo, cole o texto no arquivo
(ou peça para ele preencher), gere a imagem da cena, coloque em
assets/cena-capitulo-(N+1).webp (ou .webp.b64) e faça git push.
Uso: python3 scripts/generate_next_chapter.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapter import parse  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAPTERS = os.path.join(ROOT, "chapters")


def last_number():
    nums = []
    for name in os.listdir(CHAPTERS):
        m = re.match(r"capitulo-(\d+)\.md$", name)
        if m:
            nums.append(int(m.group(1)))
    return max(nums) if nums else 0


def main():
    n = last_number()
    nxt = n + 1
    prev = parse(os.path.join(CHAPTERS, f"capitulo-{n}.md")) if n else None
    path = os.path.join(CHAPTERS, f"capitulo-{nxt}.md")
    if os.path.exists(path):
        print(f"capitulo-{nxt}.md já existe — nada a fazer")
        return 0
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# Histórias de Amor — Capítulo {nxt}\n")
        f.write('## "TODO: título do capítulo"\n\n')
        f.write("TODO: escrever o capítulo (~150-200 palavras), mesmos "
                "personagens, terminando em gancho.\n\n")
        f.write(f"Continua no Capítulo {nxt + 1}.\n\n")
        f.write("## Narração do Reels (~30s, versão resumida)\n\n")
        f.write("TODO: resumo falado do capítulo (~30s, terminando com "
                f"'Continua no Capítulo {nxt + 1}').\n")
    print(f"rascunho criado: {path}")
    print()
    print("=" * 70)
    print("COLE ESTE PROMPT NO MUSE PARA ELE ESCREVER O CAPÍTULO:")
    print("=" * 70)
    print()
    print(f"Escreva o Capítulo {nxt} da história 'Histórias de Amor', "
          "continuando exatamente de onde o capítulo anterior parou.")
    print("Regras: ~150-200 palavras, mesmos personagens, tom romântico, "
          f"terminar em gancho com 'Continua no Capítulo {nxt + 1}.'. "
          "Depois escreva a narração resumida do Reels (~30s falados, "
          f"terminando com 'Continua no Capítulo {nxt + 1}.').")
    print()
    if prev:
        print(f"--- Capítulo anterior ({prev.number}: {prev.title}) ---")
        print(prev.body)
    print()
    print("Depois de pronto, gere a imagem romântica da cena e salve "
          f"como assets/cena-capitulo-{nxt}.webp, e faça git push.")


if __name__ == "__main__":
    main()
