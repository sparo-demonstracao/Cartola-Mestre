import os
import json
import asyncio
from pathlib import Path
from datetime import datetime
import urllib.request
import subprocess
import unicodedata
import httpx
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, FileResponse
from pydantic import BaseModel, Field
from typing import List, Dict

from googleapiclient.discovery import build

# Lógica MCP do NotebookLM
try:
    from notebooklm_mcp.server import get_client
except ImportError:
    print("NotebookLM MCP server não encontrado.")
    exit(1)

# App FastAPI (Camada 2 - Navegador)
app = FastAPI(title="Cartola Mestre API")

# Diretório base (raiz do projeto)
BASE_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = BASE_DIR / "public"

# Libera CORS para o frontend local interagir
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rota raiz redireciona para o frontend
@app.get("/")
def read_root():
    return RedirectResponse(url="/app/")

# Monta os arquivos estáticos em /app (html=True serve index.html automaticamente)
app.mount("/app", StaticFiles(directory=str(PUBLIC_DIR), html=True), name="public")

load_dotenv()
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
THE_ODDS_API_KEY = os.getenv("THE_ODDS_API_KEY")
DOWNLOADS_DIR = BASE_DIR / "public" / "downloads"
DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)


def _load_auth_cookies():
    """Carrega cookies do NotebookLM MCP auth."""
    auth_path = Path.home() / ".notebooklm-mcp" / "auth.json"
    if not auth_path.exists():
        return {}
    with open(auth_path, "r", encoding="utf-8") as f:
        return json.load(f).get("cookies", {})


def _convert_pptx_to_pdf(pptx_path, pdf_path):
    """Converte PPTX para PDF usando PowerPoint via PowerShell (Windows)."""
    try:
        abs_pptx = str(pptx_path.resolve())
        abs_pdf = str(pdf_path.resolve())
        ps_script = (
            '$ppt = New-Object -ComObject PowerPoint.Application; '
            f'$pres = $ppt.Presentations.Open("{abs_pptx}", $true, $false, $false); '
            f'$pres.SaveAs("{abs_pdf}", 32); '
            '$pres.Close(); '
            '$ppt.Quit()'
        )
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True, text=True, timeout=60
        )
        if pdf_path.exists() and pdf_path.stat().st_size > 0:
            print(f"[OK] PPTX convertido para PDF: {pdf_path}")
            return True
        print(f"[WARN] Conversao PPTX->PDF falhou: {result.stderr}")
        return False
    except Exception as e:
        print(f"[WARN] Erro na conversao PPTX->PDF: {e}")
        return False


def _download_slide_via_chrome(url, save_path):
    """Baixa o slide deck usando Chrome com o perfil autenticado do NotebookLM."""
    import time as _time
    import websocket

    profile_dir = str(Path.home() / ".notebooklm-mcp" / "chrome-profile")
    download_dir = str(save_path.parent.resolve())
    save_path.parent.mkdir(parents=True, exist_ok=True)

    # Limpa arquivos antigos na pasta de download
    for f in save_path.parent.glob("*"):
        if f.suffix in (".pdf", ".pptx", ".crdownload", ".tmp"):
            try:
                f.unlink()
            except Exception:
                pass

    # Lanca Chrome com o perfil do NotebookLM
    chrome_path = "C:/Program Files/Google/Chrome/Application/chrome.exe"
    chrome_proc = subprocess.Popen([
        chrome_path,
        f"--user-data-dir={profile_dir}",
        "--remote-debugging-port=9223",
        "--remote-allow-origins=*",
        "--no-first-run",
        "--headless=new",
        "about:blank"
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    _time.sleep(3)

    try:
        # Conecta via CDP
        debug_resp = urllib.request.urlopen("http://localhost:9223/json", timeout=10)
        pages = json.loads(debug_resp.read())
        if not pages:
            raise Exception("Nenhuma pagina encontrada no Chrome")

        ws_url = pages[0]["webSocketDebuggerUrl"]
        ws = websocket.create_connection(ws_url, timeout=30)

        def cdp_send(method, params=None):
            import random
            msg_id = random.randint(1, 99999)
            msg = {"id": msg_id, "method": method}
            if params:
                msg["params"] = params
            ws.send(json.dumps(msg))
            while True:
                resp = json.loads(ws.recv())
                if resp.get("id") == msg_id:
                    return resp

        # Define diretorio de download
        cdp_send("Browser.setDownloadBehavior", {
            "behavior": "allow",
            "downloadPath": download_dir
        })

        # Navega para a URL de download
        cdp_send("Page.navigate", {"url": url})

        # Espera o arquivo aparecer (max 60s)
        downloaded_file = None
        for _ in range(60):
            _time.sleep(1)
            files = list(save_path.parent.glob("*"))
            for f in files:
                if f.suffix in (".pdf", ".pptx") and f.stat().st_size > 1000:
                    downloaded_file = f
                    break
            if downloaded_file:
                break

        ws.close()

        if downloaded_file:
            # Renomeia para o caminho desejado
            if downloaded_file != save_path:
                if save_path.exists():
                    save_path.unlink()
                downloaded_file.rename(save_path)
            ct = "application/pdf" if save_path.suffix == ".pdf" else "application/vnd.openxmlformats-officedocument.presentationml.presentation"
            print(f"[OK] Download via Chrome concluido: {save_path}")
            return ct
        else:
            raise Exception("Arquivo nao apareceu apos 60s de espera")

    finally:
        chrome_proc.terminate()
        try:
            chrome_proc.wait(timeout=5)
        except Exception:
            chrome_proc.kill()


@app.get("/api/downloads/{filename}")
async def serve_download(filename: str):
    """Serve arquivos de slide deck baixados localmente."""
    file_path = DOWNLOADS_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Arquivo nao encontrado")
    media_type = "application/pdf" if filename.endswith(".pdf") else "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    return FileResponse(file_path, filename=filename, media_type=media_type)

# ── Endpoint: Status do Mercado (Cartola FC) ─────────────────────────────────

@app.get("/api/status-mercado")
async def get_status_mercado():
    """Consulta o status oficial do mercado no Cartola."""
    try:
        async with httpx.AsyncClient(timeout=8) as c:
            r = await c.get("https://api.cartola.globo.com/mercado/status")
            if r.status_code == 200:
                data = r.json()
                rodada_atual = data.get("rodada_atual", 1)
                status_mercado = data.get("status_mercado", 1)
                
                # Se o mercado está aberto (1), estamos buscando escalação para a rodada atual.
                # Se estiver fechado (2, 3, 4, 6) a rodada atual já começou/acabou, então o app foca na PRÓXIMA rodada (+1)
                rodada_alvo = rodada_atual if status_mercado == 1 else rodada_atual + 1
                
                # Respeitando limite do brasileirão (38)
                if rodada_alvo > 38: 
                    rodada_alvo = 38
                    
                return {
                    "rodada_atual_cartola": rodada_atual,
                    "status_mercado": status_mercado,
                    "rodada_alvo": rodada_alvo
                }
    except Exception as e:
        print(f"[WARN] Erro ao buscar status do mercado: {e}")
        
    # Fallback caso API do cartola caia
    return {
        "rodada_atual_cartola": 1,
        "status_mercado": 1,
        "rodada_alvo": 1
    }

# ── Endpoint: Fotos de Atletas (TheSportsDB) ─────────────────────────────────

@app.get("/api/fotos-atletas")
async def get_fotos_atletas(nomes: str):
    """Busca fotos de atletas no TheSportsDB. nomes = lista separada por vírgula."""
    nomes_lista = [n.strip() for n in nomes.split(',') if n.strip()]

    async def buscar_foto(nome: str) -> tuple:
        try:
            async with httpx.AsyncClient(timeout=8) as c:
                r = await c.get(
                    "https://www.thesportsdb.com/api/v1/json/3/searchplayers.php",
                    params={"p": nome}
                )
                if r.status_code == 200:
                    players = r.json().get('player') or []
                    if players and players[0].get('strThumb'):
                        return nome, players[0]['strThumb']
        except Exception:
            pass
        return nome, ""

    resultados = await asyncio.gather(*[buscar_foto(n) for n in nomes_lista])
    return {nome: url for nome, url in resultados if url}


class AuthResponse(BaseModel):
    status: str
    message: str

@app.post("/api/auth/renovar", response_model=AuthResponse)
async def renovar_autenticacao():
    """Rota disparada pelo painel para obrigar o NotebookLM a reautenticar"""
    try:
        import notebooklm_mcp.server
        import shutil

        # Localiza o executável de autenticação do NotebookLM MCP no PATH.
        # Funciona em qualquer máquina (independe do usuário/instalação).
        auth_exe = shutil.which("notebooklm-mcp-auth") or "notebooklm-mcp-auth"

        try:
            creationflags = subprocess.CREATE_NO_WINDOW
        except AttributeError:
            creationflags = 0

        # Dispara como blocked thread pra esperar as janelas do Chrome e o login do usuário
        result = await asyncio.to_thread(
            subprocess.run,
            [auth_exe],
            capture_output=True,
            text=True,
            creationflags=creationflags
        )
        
        if result.returncode != 0:
            raise HTTPException(status_code=500, detail=f"Erro no auth CLI: {result.stderr}")
            
        # Zera a instância GLOBAL cacheda dentro da lib `notebooklm_mcp`
        notebooklm_mcp.server._client = None
        
        return AuthResponse(status="success", message="Autenticação renovada e cache limpo!")
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Falha na renovação da sessão: {e}")




# ── Helpers para confrontos ───────────────────────────────────────────────────

# Mapa de abreviações do Cartola → palavra-chave para busca na odds API
_ABREV_MAP = {
    'BOT': 'botafogo', 'FLA': 'flamengo', 'FLU': 'fluminense', 'VAS': 'vasco',
    'COR': 'corinthians', 'PAL': 'palmeiras', 'SAN': 'santos', 'SAO': 'sao paulo',
    'GRE': 'gremio', 'INT': 'internacional', 'CAM': 'atletico mineiro',
    'CRU': 'cruzeiro', 'BAH': 'bahia', 'VIT': 'vitoria', 'FOR': 'fortaleza',
    'CEA': 'ceara', 'CAP': 'paranaense', 'CFC': 'coritiba', 'ACG': 'goianiense',
    'GOI': 'goias', 'CUI': 'cuiaba', 'BRG': 'bragantino', 'RBB': 'bragantino',
    'JUV': 'juventude', 'MIR': 'mirassol', 'REM': 'america mineiro',
    'CHA': 'chapecoense', 'AVA': 'avai', 'SPT': 'sport', 'NOV': 'novorizontino',
}

def _normalize_team(name: str) -> str:
    return ''.join(
        c for c in unicodedata.normalize('NFD', name.lower())
        if unicodedata.category(c) != 'Mn'
    ).strip()

def _teams_match(a: str, b: str) -> bool:
    na, nb = _normalize_team(a), _normalize_team(b)
    if na == nb: return True
    # Resolve abreviação via mapa antes de comparar
    na = _normalize_team(_ABREV_MAP.get(a.upper(), a))
    nb = _normalize_team(_ABREV_MAP.get(b.upper(), b))
    if na == nb: return True
    if len(na) >= 4 and na in nb: return True
    if len(nb) >= 4 and nb in na: return True
    wa = [w for w in na.split() if len(w) > 3]
    wb = [w for w in nb.split() if len(w) > 3]
    return bool(wa and wb and wa[0] == wb[0])

def _calc_probs(outcomes: list) -> dict:
    inv = {o['name']: 1.0 / o['price'] for o in outcomes if o.get('price', 0) > 0}
    total = sum(inv.values())
    if not total: return {}
    return {k: round(v / total * 100, 1) for k, v in inv.items()}


@app.get("/api/confrontos")
async def get_confrontos(rodada: int = 1):
    """Retorna confrontos da rodada com probabilidades de vitória (The Odds API)."""

    # 1. Busca partidas no Cartola FC API
    cartola_partidas = []
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(
                f"https://api.cartola.globo.com/partidas/{rodada}",
                headers={"User-Agent": "Mozilla/5.0"}
            )
            if r.status_code == 200:
                data = r.json()
                clubes = data.get("clubes", {})
                for p in data.get("partidas", []):
                    hid = str(p.get("clube_casa_id", ""))
                    aid = str(p.get("clube_visitante_id", ""))
                    cartola_partidas.append({
                        "home": clubes.get(hid, {}).get("nome", "?"),
                        "away": clubes.get(aid, {}).get("nome", "?"),
                        "home_abrev": clubes.get(hid, {}).get("abreviacao", "?"),
                        "away_abrev": clubes.get(aid, {}).get("abreviacao", "?"),
                    })
    except Exception as e:
        print(f"[WARN] Cartola API: {e}")

    # 2. Busca odds no The Odds API
    odds_games = []
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(
                "https://api.the-odds-api.com/v4/sports/soccer_brazil_campeonato/odds/",
                params={"apiKey": THE_ODDS_API_KEY, "regions": "eu", "markets": "h2h", "oddsFormat": "decimal"}
            )
            if r.status_code == 200:
                for game in r.json():
                    all_outcomes: dict = {}
                    for bm in game.get("bookmakers", []):
                        for mkt in bm.get("markets", []):
                            if mkt["key"] == "h2h":
                                for o in mkt["outcomes"]:
                                    all_outcomes.setdefault(o["name"], []).append(o["price"])
                    if all_outcomes:
                        avg = [{"name": k, "price": sum(v) / len(v)} for k, v in all_outcomes.items()]
                        probs = _calc_probs(avg)
                        odds_games.append({
                            "home": game["home_team"],
                            "away": game["away_team"],
                            "probs": probs,
                            "commence_time": game.get("commence_time", "")
                        })
    except Exception as e:
        print(f"[WARN] The Odds API: {e}")

    # 3. Cruzamento Cartola x Odds
    resultado = []
    for p in cartola_partidas:
        row = {**p, "prob_home": None, "prob_draw": None, "prob_away": None, "commence_time": ""}
        for og in odds_games:
            if _teams_match(p["home"], og["home"]) and _teams_match(p["away"], og["away"]):
                probs = og["probs"]
                row["prob_home"] = probs.get(og["home"])
                row["prob_draw"] = probs.get("Draw")
                row["prob_away"] = probs.get(og["away"])
                row["commence_time"] = og["commence_time"]
                break
        resultado.append(row)

    # Fallback: se Cartola não retornou jogos, usa direto do The Odds API
    if not resultado:
        for og in odds_games:
            probs = og["probs"]
            resultado.append({
                "home": og["home"], "away": og["away"],
                "home_abrev": og["home"][:3].upper(), "away_abrev": og["away"][:3].upper(),
                "prob_home": probs.get(og["home"]),
                "prob_draw": probs.get("Draw"),
                "prob_away": probs.get(og["away"]),
                "commence_time": og["commence_time"]
            })

    return {"rodada": rodada, "partidas": resultado}


class EscalacaoRequest(BaseModel):
    rodada: int = Field(default=1, ge=1, le=38, description="Número da rodada do Cartola FC (1-38)")

class EscalacaoResponse(BaseModel):
    status: str
    message: str
    notebook_id: str = None
    notebook_url: str = None
    texto_consenso: str = None
    videos_analisados: list = []
    rodada: int = None

def _titulo_menciona_rodada(titulo: str, rodada: int) -> bool:
    """Verifica se o título do vídeo menciona a rodada específica."""
    import re
    titulo_lower = titulo.lower()
    rodada_str = str(rodada)
    # Padrao zero-pad: "4" também casa "04"
    r = rodada_str
    r0 = r.zfill(2)  # "4" -> "04", "12" -> "12"
    # Padrões comuns em títulos de vídeos de Cartola:
    # "rodada 4", "rodada 04", "rod 4", "rod. 4"
    # "#4", "#04"
    # "4ª rodada", "4a rodada", "4° rodada", "4o rodada"
    # "semana 4", "round 4", "rnd 4"
    padroes = [
        rf'rodada\s*#?0?{r}\b',       # "rodada 4", "rodada 04", "rodada #4"
        rf'rod\.?\s*#?0?{r}\b',       # "rod 4", "rod. 4"
        rf'#\s*0?{r}\b',              # "#4", "#04"
        rf'rnd\.?\s*0?{r}\b',         # "rnd 4", "rnd4"
        rf'rd\.?\s*0?{r}\b',          # "rd 4", "rd4"
        rf'semana\s*0?{r}\b',         # "semana 4"
        rf'round\s*0?{r}\b',          # "round 4"
        rf'{r}[°ºªao]\s*rodada',      # "4° rodada", "4º rodada", "4ª rodada", "4a rodada"
        rf'para\s+(?:a\s+)?{r}[°ºªao\s]', # "para 4º rodada", "para a 4° rodada"
        rf'dicas\s+0?{r}\b',          # "dicas 4", "dicas 04"
    ]
    return any(re.search(p, titulo_lower) for p in padroes)


def get_video_por_rodada(youtube, channel_id: str, rodada: int):
    """(Camada 3) Busca o vídeo mais recente do canal que mencione a rodada específica."""
    try:
        channels_response = youtube.channels().list(
            part='contentDetails,snippet', id=channel_id
        ).execute()
        
        if not channels_response.get('items'):
            return None

        channel_name = channels_response['items'][0]['snippet'].get('title', channel_id)
        uploads_playlist_id = channels_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        
        # Buscar os últimos 20 vídeos para ter margem de filtragem
        playlistitems_response = youtube.playlistItems().list(
            part='snippet', playlistId=uploads_playlist_id, maxResults=20
        ).execute()

        if not playlistitems_response.get('items'):
            return None

        for item in playlistitems_response['items']:
            video = item['snippet']
            titulo = video.get('title', '')
            if _titulo_menciona_rodada(titulo, rodada):
                video_id = video['resourceId']['videoId']
                url = f"https://www.youtube.com/watch?v={video_id}"
                print(f"  [OK] Canal '{channel_name}': video encontrado -> '{titulo}'")
                return {"title": titulo, "url": url, "channel_id": channel_id, "canal_nome": channel_name}

        print(f"  [SKIP] Canal '{channel_name}': nenhum video dos ultimos 15 menciona a rodada {rodada}. Ignorando.")
        return None
    except Exception as e:
        print(f"Erro ao buscar vídeo do canal {channel_id}: {e}")
        return None


@app.post("/api/escalacao/gerar", response_model=EscalacaoResponse)
async def gerar_escalacao_ideal(request: EscalacaoRequest):
    """
    Orquestrador Oficial:
    1. Lê a config de canais
    2. Busca vídeos sobre a rodada específica no YouTube
    3. Manda pro NotebookLM via MCP
    4. Pergunta qual a escalação
    5. Devolve o resultado pro Frontend
    """
    rodada = request.rodada
    print(f"\n[START] Iniciando busca para Rodada {rodada}")
    # 1. Validação Youtube API Key
    if not YOUTUBE_API_KEY:
        raise HTTPException(status_code=500, detail="YOUTUBE_API_KEY não encontrada no .env")

    # 2. Lendo Canais Alvo
    try:
        with open("canais_alvo.json", "r", encoding="utf-8") as f:
            data = json.load(f)
            canais = data.get("canais", [])
    except Exception:
        raise HTTPException(status_code=500, detail="Falha ao ler canais_alvo.json")

    # 3. Busca de Vídeos sobre a Rodada específica (Youtube Data API)
    youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)
    videos_encontrados = []
    
    print(f"[SEARCH] Buscando videos da Rodada {rodada} em {len(canais)} canal(is)...")
    for canal in canais:
        video_data = get_video_por_rodada(youtube, canal, rodada)
        if video_data:
            videos_encontrados.append(video_data)
        await asyncio.sleep(0.5) 

    if not videos_encontrados:
        raise HTTPException(
            status_code=404,
            detail=f"Nenhum vídeo sobre a Rodada {rodada} foi encontrado nos canais configurados. Verifique se os influenciadores já publicaram conteúdo específico dessa rodada."
        )

    # 4. NotebookLM - Orquestração MCP
    try:
        print("Iniciando MCP Client...")
        client = await asyncio.to_thread(get_client)
        timestamp = datetime.now().strftime("%d/%m %H:%M")
        notebook_title = f"Cartola - Rodada {rodada} - {timestamp}"
        
        # Cria Notebook
        print("Criando Notebook...")
        notebook = await asyncio.to_thread(client.create_notebook, title=notebook_title)
        if not notebook:
            raise HTTPException(status_code=500, detail="Falha ao criar caderno no NotebookLM.")
        
        # Adiciona Fontes
        print("Adicionando vídeos no Notebook...")
        for v in videos_encontrados:
            await asyncio.to_thread(client.add_url_source, notebook.id, url=v['url'])
            
        # Monta o json de exemplos de vídeos para dar referência ao NotebookLM
        videos_como_contexto = json.dumps(
            [{"canal": v.get("canal_nome") or v["title"][:30], "url": v["url"]} for v in videos_encontrados],
            ensure_ascii=False
        )

        prompt_escalacao = f"""
        Atue como o melhor especialista em Cartola FC do Brasil.
        Eu te enviei {len(videos_encontrados)} vídeos de influenciadores sobre a RODADA {rodada} do Cartola FC. Os canais analisados foram (na ordem das fontes): {videos_como_contexto}

        Sua missão tem DUAS PARTES:

        PARTE 1: Extraia a escalação EXATA que CADA canal recomendou (11 titulares + técnico). IMPORTANTE: Adicione também o banco de reservas apenas para os canais que mencionarem ativamente um banco. Se o canal não mencionar o banco, extraia os titulares normalmente e deixe a lista de banco vazia, MAS NÃO EXCLUA O CANAL DA RESPOSTA!
        PARTE 2: Calcule o CONSENSO: os jogadores mais repetidos entre todos os canais para cada posição (inclusive no banco de reservas).
        Para cada jogador do consenso, informe quantos votos ele teve e QUAIS canais votaram nele.

        RETORNE ESTRITAMENTE UM JSON VÁLIDO NO SEGUINTE FORMATO EXATO, SEM MARKDOWN, SEM TEXTO ADICIONAL:
        {{
          "consensus": {{
            "goleiro": {{"nome": "Nome", "time_abreviado": "SAN", "preco": "C$ 4.58", "capitao": false, "votos": 2, "influenciadores": ["Canal A", "Canal B"]}},
            "laterais": [
              {{"nome": "Nome", "time_abreviado": "BRA", "preco": "C$ 5.10", "capitao": false, "votos": 3, "influenciadores": ["Canal A", "Canal B", "Canal C"]}},
              {{"nome": "Nome", "time_abreviado": "CRU", "preco": "C$ 10.03", "capitao": false, "votos": 2, "influenciadores": ["Canal A", "Canal C"]}}
            ],
            "zagueiros": [
              {{"nome": "Nome", "time_abreviado": "PAL", "preco": "C$ 7.57", "capitao": false, "votos": 2, "influenciadores": ["Canal A", "Canal B"]}},
              {{"nome": "Nome", "time_abreviado": "BRA", "preco": "C$ 9.58", "capitao": false, "votos": 3, "influenciadores": ["Canal A", "Canal B", "Canal C"]}}
            ],
            "meias": [
              {{"nome": "Nome", "time_abreviado": "INT", "preco": "C$ 8.62", "capitao": false, "votos": 2, "influenciadores": ["Canal A", "Canal C"]}},
              {{"nome": "Nome", "time_abreviado": "BRA", "preco": "C$ 7.98", "capitao": false, "votos": 3, "influenciadores": ["Canal A", "Canal B", "Canal C"]}},
              {{"nome": "Nome", "time_abreviado": "PAL", "preco": "C$ 24.24", "capitao": false, "votos": 1, "influenciadores": ["Canal B"]}}
            ],
            "atacantes": [
              {{"nome": "Nome", "time_abreviado": "GRE", "preco": "C$ 17.42", "capitao": true, "votos": 3, "influenciadores": ["Canal A", "Canal B", "Canal C"]}},
              {{"nome": "Nome", "time_abreviado": "PAL", "preco": "C$ 7.83", "capitao": false, "votos": 2, "influenciadores": ["Canal A", "Canal B"]}},
              {{"nome": "Nome", "time_abreviado": "CRU", "preco": "C$ 12.66", "capitao": false, "votos": 1, "influenciadores": ["Canal C"]}}
            ],
            "tecnico": {{"nome": "Nome", "time_abreviado": "FOR", "preco": "C$ 7.30", "capitao": false, "votos": 2, "influenciadores": ["Canal A", "Canal C"]}},
            "banco": [
              {{"pos": "GOL", "nome": "Nome do Goleiro", "time_abreviado": "FLA", "votos": 2, "influenciadores": ["Canal A", "Canal B"]}},
              {{"pos": "LAT", "nome": "Nome do Lateral", "time_abreviado": "VAS", "votos": 1, "influenciadores": ["Canal B"]}},
              {{"pos": "ZAG", "nome": "Nome do Zagueiro", "time_abreviado": "BOT", "votos": 1, "influenciadores": ["Canal A"]}},
              {{"pos": "MEI", "nome": "Nome do Meia", "time_abreviado": "SAO", "votos": 2, "influenciadores": ["Canal A", "Canal B"]}},
              {{"pos": "ATA", "nome": "Nome do Atacante", "time_abreviado": "COR", "votos": 1, "influenciadores": ["Canal A"]}}
            ]
          }},
          "escalacoes_individuais": [
            {{
              "canal": "Nome do Canal",
              "video_titulo": "Título do vídeo",
              "video_url": "https://youtube.com/watch?v=...",
              "jogadores": [
                {{"pos": "GOL", "nome": "Nome", "time": "SAN", "capitao": false}},
                {{"pos": "LAT", "nome": "Nome", "time": "BRA", "capitao": false}},
                {{"pos": "LAT", "nome": "Nome", "time": "CRU", "capitao": false}},
                {{"pos": "ZAG", "nome": "Nome", "time": "PAL", "capitao": false}},
                {{"pos": "ZAG", "nome": "Nome", "time": "BRA", "capitao": false}},
                {{"pos": "MEI", "nome": "Nome", "time": "INT", "capitao": false}},
                {{"pos": "MEI", "nome": "Nome", "time": "BRA", "capitao": false}},
                {{"pos": "MEI", "nome": "Nome", "time": "PAL", "capitao": false}},
                {{"pos": "ATA", "nome": "Nome", "time": "GRE", "capitao": true}},
                {{"pos": "ATA", "nome": "Nome", "time": "PAL", "capitao": false}},
                {{"pos": "ATA", "nome": "Nome", "time": "CRU", "capitao": false}},
                {{"pos": "TEC", "nome": "Nome", "time": "FOR", "capitao": false}}
              ],
              "banco": [
                {{"pos": "GOL", "nome": "Nome Goleiro Reserva", "time": "FLA"}},
                {{"pos": "LAT", "nome": "Nome Lateral Reserva", "time": "VAS"}},
                {{"pos": "ZAG", "nome": "Nome Zagueiro Reserva", "time": "BOT"}},
                {{"pos": "MEI", "nome": "Nome Meia Reserva", "time": "SAO"}},
                {{"pos": "ATA", "nome": "Nome Atacante Reserva", "time": "COR"}}
              ]
            }}
          ]
        }}

        REGRAS: Se não souber os preços coloque entre C$ 5.00 e C$ 15.00. O video_url para cada canal deve ser o URL real do vídeo dessa fonte. Inicie diretamente com {{ sem Markdown.
        """
        
        await asyncio.sleep(5) 

        # Perguntando para a inteligência
        print("Enviando query geradora de Consenso ao NotebookLM...")
        result = await asyncio.to_thread(
            client.query,
            notebook.id,
            query_text=prompt_escalacao,
            timeout=180.0
        )
        
        resposta_final = result.get("answer", "Ops, a IA não conseguiu formular uma resposta.")

        return EscalacaoResponse(
            status="success",
            message=f"Escalação da Rodada {rodada} gerada com sucesso!",
            notebook_id=notebook.id,
            notebook_url=f"https://notebooklm.google.com/notebook/{notebook.id}",
            texto_consenso=resposta_final,
            videos_analisados=videos_encontrados,
            rodada=rodada
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erro interno ao processar MCP: {str(e)}")


# ── Endpoint: Gerar Relatório Analítico + Slide Deck ─────────────────────────
class RelatorioRequest(BaseModel):
    notebook_id: str
    rodada: int
    consensus: dict = {}

class RelatorioResponse(BaseModel):
    status: str
    relatorio: str
    slide_deck_url: str = ""

@app.post("/api/relatorio/gerar", response_model=RelatorioResponse)
async def gerar_relatorio(request: RelatorioRequest):
    """
    Gera em paralelo:
    1. Relatório analítico (texto/markdown) via query
    2. Slide Deck via create_slide_deck + poll_studio_status
    """
    try:
        client = await asyncio.to_thread(get_client)

        consenso_txt = json.dumps(request.consensus, ensure_ascii=False, indent=2)

        prompt_relatorio = f"""
        Você é o melhor analista de Cartola FC do Brasil. Com base nos vídeos das fontes deste notebook (rodada {request.rodada}),
        gere um RELATÓRIO ANALÍTICO detalhado em português, formatado em Markdown.

        O consenso dos influenciadores escolheu estes jogadores:
        {consenso_txt}

        O relatório deve ter as seguintes seções, nesta ordem:

        ## 🏆 Análise do Consenso — Rodada {request.rodada}

        Para CADA posição (Goleiro, Laterais, Zagueiros, Meias, Atacantes, Técnico):

        ### [POSIÇÃO] — [Nome do Jogador] ([Time])
        **Por que foi escolhido:** [2-3 frases explicando: desempenho recente, vantagem de mando de campo, adversário fácil, momento do campeonato, custo-benefício etc.]
        **Votos:** X de Y influenciadores
        **Alternativas para considerar:**
        - 🔄 **[Alternativa 1 — Time]:** [Justificativa curta]
        - 🔄 **[Alternativa 2 — Time]:** [Justificativa curta]

        ---

        ## 💡 Dicas Estratégicas da Rodada
        [3-4 dicas gerais sobre a rodada]

        IMPORTANTE: Baseie TUDO nas fontes dos vídeos. Não invente dados.
        """

        focus_slide = (
            f"Escalação ideal e análise estratégica da Rodada {request.rodada} do Cartola FC. "
            "Destaque os jogadores mais votados, alternativas por posição e dicas de capitão."
        )

        print(f"[REPORT] Gerando relatorio + slide deck para Rodada {request.rodada}...")

        # Busca os IDs das fontes no notebook (necessário pro Slide Deck)
        notebook_info = await asyncio.to_thread(client.get_notebook, request.notebook_id)
        source_ids = []
        try:
            if notebook_info and isinstance(notebook_info, list) and len(notebook_info) > 0 and len(notebook_info[0]) > 1:
                source_ids = [item[0][0] for item in notebook_info[0][1]]
        except Exception as e:
            print(f"[WARN] Nao conseguiu extrair source_ids: {e}")

        # Executa APENAS a query em tempo real (Bypass do Slide Deck para desenvolvimento)
        result_query = await asyncio.to_thread(
            client.query,
            request.notebook_id,
            query_text=prompt_relatorio,
            timeout=180.0
        )

        relatorio_texto = result_query.get("answer", "Não foi possível gerar o relatório.")
        print(f"[OK] Relatorio de texto gerado.")

        # Busca o slide deck (caso já exista) no próprio notebook desta rodada.
        print(f"[SLIDES] Verificando slide deck do Notebook {request.notebook_id}...")

        slide_url = ""
        try:
            studio_items = await asyncio.to_thread(
                client.poll_studio_status,
                request.notebook_id
            )
            for item in (studio_items or []):
                itype = (item.get("type") or "").lower()
                iurl  = item.get("url") or item.get("result_url") or item.get("slide_deck_url") or ""
                istatus = (item.get("status") or "").lower()
                if "slide" in itype and istatus in ("complete", "completed", "done", "success") and iurl:
                    slide_url = iurl
                    break
            if slide_url:
                print(f"[OK] Slide deck recuperado: {slide_url}")
        except Exception as slide_err:
            print(f"   [WARN] Erro ao buscar slide deck: {slide_err}")

        if not slide_url:
            print("[WARN] Slide deck nao disponivel. Retornando apenas o relatorio.")

        return RelatorioResponse(
            status="success",
            relatorio=relatorio_texto,
            slide_deck_url=slide_url
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erro ao gerar relatório: {str(e)}")

# Ponto de Entrada para testes locais (Uvicorn)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend_app:app", host="127.0.0.1", port=8000, reload=True)
