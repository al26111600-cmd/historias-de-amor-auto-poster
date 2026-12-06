# Histórias de Amor — Capítulos automáticos

Automação da Página **Histórias de Amor** no Facebook: a cada 90
minutos o GitHub Actions publica 1 capítulo novo de romance — o pôster
(1080x1350) como foto e o Reels narrado (~30s, voz feminina) — pela
**API oficial do Meta**, sem cartão de aprovação e sem ninguém
precisar estar acordado.

> ⚠️ **Só na Página.** Nunca posta no perfil pessoal de Andre Luiz e
> nunca compartilha em grupos. Stories não entram aqui: a API oficial
> não publica stories de Página — os stories continuam manuais (ou
> pela rotina do Muse).

## A história atual

**"A Carta que Nunca Foi Enviada"** — Marina guardou por 10 anos uma
carta de amor que nunca entregou a Rafael, que foi embora sem se
despedir; ele reaparece na floricultura dela segurando um envelope
amarelado com a letra dela: *"Por que você nunca me entregou?"*

- Capítulo 1: publicado (pela rotina do Muse, em 2026-12-05).
- Capítulo 2 ("O Envelope Amarelado"): **próximo da fila** — é o que
  o workflow vai publicar na primeira execução com os segredos
  configurados.

## Como funciona

1. **Fila** (`chapters/capitulo-N.md` + `state.json`): os capítulos
   são publicados em ordem, 1 a cada 90 min. O workflow roda a cada
   30 min e o `run.py` só publica quando já passaram 90 min desde a
   última postagem (o cron do GitHub não expressa "a cada 90 min"
   diretamente). O `state.json` é commitado de volta ao repo.
2. **Pôster** (`scripts/make_poster.py`): porte do `make_poster.py`
   da rotina manual — imagem romântica da cena, selo
   `❤ HISTÓRIAS DE AMOR ❤`, `Capítulo N`, título e
   `Continua no Capítulo N+1...`. Saída 1080x1350.
3. **Narração** (`scripts/narrate.py`): gera o áudio em pt-BR com
   [edge-tts](https://github.com/rany2/edge-tts) (voz
   `pt-BR-FranciscaNeural`, feminina, gratuita, sem chave de API). A
   rotina manual usa narração pré-gerada; no runner o edge-tts foi
   escolhido porque é um único `pip install`, sem baixar modelo.
4. **Reels** (`scripts/build_reel.py`): porte do `make_reels.sh` da
   rotina manual — imagem com zoom lento durante a narração, selo e
   `Capítulo N` nos primeiros 5s, título de 5–12s, gancho (primeira
   frase do capítulo) até os últimos 4s e `Continua no Capítulo
   N+1...` no final. Saída MP4 1080x1920, H.264 + AAC.
5. **Publicação** (`scripts/publish.py`): foto via
   `POST /{page-id}/photos` e Reels via `POST
   /{page-id}/video_reels` (start → upload → finish com
   `video_state=PUBLISHED`), ambos com a mesma legenda: título,
   trecho do capítulo, pergunta no final e hashtags
   (`#historiasdeamor #romance #conto #amor`).
6. **Registro**: o capítulo publicado entra no `state.json`
   (último publicado, hora e links) — a próxima execução não repete.

## Colocar para rodar (só 3 passos manuais)

### 1. Criar o repositório
- No GitHub, crie um repositório **público** chamado
  `historias-de-amor-auto-poster` (repositório público = GitHub
  Actions grátis e ilimitado).
- Suba todos os arquivos desta pasta (botão **Add file → Upload
  files**, ou `git push`).

### 2. Criar o app no Meta e gerar o token da Página
1. Acesse [Meta for Developers](https://developers.facebook.com/apps)
   e crie um app (tipo **Empresa/Business**).
2. No painel do app, adicione o produto **Facebook Login** (ou
   **Pages API**) e anote o **App ID** e o **App Secret**.
3. **Caminho recomendado — System User (o token não expira):**
   no [Meta Business Suite](https://business.facebook.com/settings)
   → **Usuários → Usuários de sistema** → **Adicionar** (função
   **Admin**) → selecione a Página **Histórias de Amor** e dê acesso
   **Gerenciar conteúdo da Página** → **Gerar token** com a
   permissão `pages_manage_posts`. Guarde o token.
   - *Alternativa:* token de longa duração via
     [Graph API Explorer](https://developers.facebook.com/tools/explorer/)
     (`pages_manage_posts`, trocar por token de 60 dias). Nesse caso
     o token precisa ser renovado a cada 60 dias.
4. Para uso na própria Página não é preciso App Review: em modo de
   desenvolvimento as permissões já funcionam para quem administra
   a Página. (O Review só seria exigido para postar em Páginas de
   terceiros.)

### 3. Guardar os segredos no repositório
Repo → **Settings → Secrets and variables → Actions → New
repository secret**:
- `FB_PAGE_ID` = `1053641474508624`
- `FB_PAGE_ACCESS_TOKEN` = o token do passo 2

Pronto: o workflow `Histórias de Amor — Capítulo novo` já está
agendado (a cada 30 min, com janela de 90 min entre capítulos). Para
testar na hora, vá em **Actions → Histórias de Amor — Capítulo novo
→ Run workflow**. Sem os segredos, o workflow roda em **dry-run**:
monta o pôster e o Reels e não publica (útil para validar).

> ⚠️ **Antes de ligar:** confira se o Capítulo 2 já foi publicado
> pela rotina do Muse (o cron de 90 min dela ainda está ativo). Se
> já foi, edite o `state.json` e troque `last_published` para `2`
> antes da primeira execução — senão o Capítulo 2 sai duplicado.
> Depois que o GitHub estiver publicando, desligue a rotina do Muse
> para não haver duas automações publicando o mesmo capítulo.

## Repor capítulos (a fila acaba — é preciso escrever mais)

O GitHub Actions **não escreve romance sozinho**: não há geração de
texto dentro do workflow sem uma chave paga de LLM. O caminho é a
fila de capítulos no repo:

1. Rode localmente (ou peça ao Muse):
   ```bash
   python3 scripts/generate_next_chapter.py
   ```
   Ele cria `chapters/capitulo-(N+1).md` como rascunho e imprime o
   prompt exato para colar no Muse, já com o capítulo anterior
   embutido.
2. Peça ao Muse para escrever o capítulo (150–200 palavras, mesmos
   personagens, gancho no final) + a narração resumida (~30s) e
   preencha o arquivo — apague os `TODO`. O `run.py` se recusa a
   publicar rascunho com `TODO`.
3. Gere a imagem romântica da cena e salve como
   `assets/cena-capitulo-(N+1).webp` (o `git push` normal aceita
   binário; a imagem do Capítulo 2 está como `.webp.b64` só porque
   foi enviada pela API do GitHub, que não aceita binário — o
   workflow decodifica as duas formas).
4. `git push` — na próxima janela de 90 min o capítulo sai sozinho.
   Dica: escreva vários capítulos de uma vez (lote) para a fila
   durar dias.

## Testar no computador

```bash
pip install -r requirements.txt
sudo apt-get install -y ffmpeg fonts-dejavu-core
python3 scripts/run.py --dry-run --chapter 2   # monta o cap. 2 em work/
```

## Limitações conhecidas

- **O workflow não escreve capítulos** — a fila precisa ser reposta
  em lote (ver acima). Sem capítulo na fila, a execução encerra com
  sucesso e avisa no log.
- **Stories não automatizam** pela API oficial de Páginas.
- **Sem grupos e sem perfil pessoal**: por desenho, só a Página.
- O agendador do GitHub pode atrasar alguns minutos; a janela de
  90 min é aproximada.
- Se o token for invalidado (troca de senha ou 2FA da conta do
  Facebook), as publicações falham com erro `190`: gere um token
  novo e atualize o segredo.
- A API de Reels exige vídeo vertical 9:16 H.264 — é exatamente o
  que `build_reel.py` gera.
