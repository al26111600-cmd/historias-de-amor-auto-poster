#!/usr/bin/env python3
"""Orquestra uma execução: pega o próximo capítulo da fila, monta o
pôster e o Reels narrado e publica os dois na Página Histórias de Amor.

Regras:
- A fila são os arquivos chapters/capitulo-N.md, publicados em ordem.
  state.json guarda o último publicado e a hora da última postagem.
- O workflow roda a cada 30 min, mas só publica se já passaram 90 min
  desde a última postagem (cadência de 1 capítulo a cada 90 min).
- Sem segredos (FB_PAGE_ID / FB_PAGE_ACCESS_TOKEN) ou com --dry-run:
  monta tudo e NÃO publica.
- Sem capítulo na fila: encerra com sucesso e avisa no log (é preciso
  repor capítulos — ver scripts/generate_next_chapter.py).
Uso: python3 scripts/run.py [--chapter N] [--dry-run] [--force]
"""
import argparse
import base64
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_reel import build_reel  # noqa: E402
from chapter import parse  # noqa: E402
from make_poster import make_poster  # noqa: E402
from narrate import narrate  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "state.json")
WORK = os.path.join(ROOT, "work")
CADENCE_MIN = 90
HASHTAGS = "#historiasdeamor #romance #conto #amor #historiadeamor"


def load_state():
    with open(STATE, encoding="utf-8") as f:
        return json.load(f)


def save_state(state):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def caption_for(ch):
    return (
        f"❤️ Capítulo {ch.number} — {ch.title}\n\n"
        f"{ch.excerpt}\n\n"
        f"O que você achou? Comenta aqui! 👇\n"
        f"Continua no Capítulo {ch.next}... ❤️\n\n"
        f"{HASHTAGS}"
    )


def scene_for(number):
    """Decodifica a imagem da cena do capítulo (guardada como .b64 no
    repo, porque o conector do GitHub não envia binário) ou usa o
    .webp direto quando ele existe (git push normal aceita binário)."""
    b64 = os.path.join(ROOT, "assets", f"cena-capitulo-{number}.webp.b64")
    webp = os.path.join(ROOT, "assets", f"cena-capitulo-{number}.webp")
    out = os.path.join(WORK, "cena.webp")
    if os.path.exists(b64):
        raw = base64.b64decode(open(b64, "rb").read())
        with open(out, "wb") as f:
            f.write(raw)
        return out
    if os.path.exists(webp):
        return webp
    raise FileNotFoundError(
        f"sem imagem da cena do capítulo {number} em assets/ "
        "(cena-capitulo-N.webp ou .webp.b64)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="ignora a janela de 90 min")
    args = ap.parse_args()

    os.makedirs(WORK, exist_ok=True)
    state = load_state()
    now = datetime.now(timezone.utc)

    if not args.force and state.get("last_posted_at"):
        last = datetime.fromisoformat(state["last_posted_at"])
        mins = (now - last).total_seconds() / 60
        if mins < CADENCE_MIN:
            print(f"aguardando janela: último post há {mins:.0f} min "
                  f"(cadência {CADENCE_MIN} min) — nada a fazer")
            return 0

    number = args.chapter or (state.get("last_published", 0) + 1)
    md = os.path.join(ROOT, "chapters", f"capitulo-{number}.md")
    if not os.path.exists(md):
        print(f"⚠️ fila vazia: não existe chapters/capitulo-{number}.md — "
              "adicione capítulos (ver README e "
              "scripts/generate_next_chapter.py) e rode de novo")
        return 0

    ch = parse(md)
    print(f"Capítulo {ch.number}: {ch.title}")
    scene = scene_for(ch.number)
    poster = os.path.join(WORK, "poster.jpg")
    audio = os.path.join(WORK, "narracao.mp3")
    reel = os.path.join(WORK, "reels.mp4")

    make_poster(scene, ch, poster)
    narrate(ch.narration, audio)
    build_reel(scene, audio, ch, reel)
    caption = caption_for(ch)
    print("legenda:\n" + caption)

    secrets_ok = bool(os.environ.get("FB_PAGE_ID") and
                      os.environ.get("FB_PAGE_ACCESS_TOKEN"))
    if args.dry_run or not secrets_ok:
        print("dry-run (sem segredos ou --dry-run): nada publicado; "
              f"arquivos em {WORK}/")
        return 0

    from publish import publish_photo, publish_reel
    photo = publish_photo(poster, caption)
    video = publish_reel(reel, caption)

    state["last_published"] = ch.number
    state["last_posted_at"] = now.isoformat()
    state.setdefault("history", []).append({
        "chapter": ch.number, "title": ch.title,
        "posted_at": now.isoformat(),
        "photo": photo, "reel": video,
    })
    save_state(state)
    print(f"✅ Capítulo {ch.number} publicado: foto {photo['url']} | "
          f"reels {video['url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
