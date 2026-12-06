#!/usr/bin/env python3
"""Publica na Página do Facebook pela API oficial do Meta:
  - pôster: POST /{page-id}/photos (upload multipart) com legenda
  - Reels: POST /{page-id}/video_reels em 3 fases (start → upload →
    finish com video_state=PUBLISHED) + descrição
Só posta na Página (page_id do segredo). Nunca em grupos nem no
perfil pessoal — a API de foto/Reels de Página nem permite isso.
"""
import os
import time

import requests

GRAPH = "https://graph.facebook.com/v21.0"
PAGE_ID = os.environ["FB_PAGE_ID"]
TOKEN = os.environ["FB_PAGE_ACCESS_TOKEN"]


def _post(url, **kw):
    r = requests.post(url, timeout=120, **kw)
    try:
        data = r.json()
    except Exception:
        data = {"raw": r.text[:500]}
    if r.status_code >= 400 or "error" in data:
        raise RuntimeError(f"Graph API {r.status_code}: {data}")
    return data


def publish_photo(photo_path, caption):
    print(f"  publicando foto {photo_path} na página {PAGE_ID}...")
    with open(photo_path, "rb") as f:
        data = _post(f"{GRAPH}/{PAGE_ID}/photos",
                     files={"source": (os.path.basename(photo_path), f,
                                       "image/jpeg")},
                     data={"caption": caption, "access_token": TOKEN})
    post_id = data.get("post_id") or data.get("id")
    url = f"https://facebook.com/{post_id}" if post_id else "?"
    print(f"  foto publicada: {url}")
    return {"post_id": post_id, "url": url}


def publish_reel(video_path, caption, timeout_s=600):
    size = os.path.getsize(video_path)
    print(f"  publicando {video_path} ({size / 1e6:.1f} MB) na página {PAGE_ID}...")
    start = _post(f"{GRAPH}/{PAGE_ID}/video_reels",
                  data={"upload_phase": "start", "access_token": TOKEN})
    video_id, upload_url = start["video_id"], start["upload_url"]
    print(f"  video_id {video_id}")
    with open(video_path, "rb") as f:
        up = requests.post(
            upload_url,
            headers={"Authorization": f"OAuth {TOKEN}"},
            files={"file": (os.path.basename(video_path), f, "video/mp4")},
            data={"offset": "0", "file_size": str(size)},
            timeout=300,
        )
    if up.status_code >= 400:
        raise RuntimeError(f"upload falhou {up.status_code}: {up.text[:500]}")
    print("  upload OK")
    fin = _post(f"{GRAPH}/{PAGE_ID}/video_reels",
                data={"upload_phase": "finish", "video_id": video_id,
                      "video_state": "PUBLISHED", "description": caption,
                      "access_token": TOKEN})
    print(f"  finish: {fin}")
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        st = requests.get(f"{GRAPH}/{video_id}",
                          params={"fields": "status", "access_token": TOKEN},
                          timeout=30).json()
        status = (st.get("status") or {}).get("video_status")
        print(f"  status do vídeo: {status}")
        if status in ("ready", "published"):
            return {"video_id": video_id,
                    "url": f"https://facebook.com/reel/{video_id}"}
        if status == "error":
            raise RuntimeError(f"vídeo com erro no processamento: {st}")
        time.sleep(20)
    print("  aviso: tempo de processamento estourou, mas o finish retornou OK")
    return {"video_id": video_id,
            "url": f"https://facebook.com/reel/{video_id}"}


if __name__ == "__main__":
    import sys
    mode, path = sys.argv[1], sys.argv[2]
    caption = sys.argv[3] if len(sys.argv) > 3 else ""
    if mode == "photo":
        print(publish_photo(path, caption))
    else:
        print(publish_reel(path, caption))
