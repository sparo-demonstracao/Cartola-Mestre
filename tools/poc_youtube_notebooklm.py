import json
import os
import time
from dotenv import load_dotenv
from googleapiclient.discovery import build
import datetime

# Import do MCP do NotebookLM (garantir que esteja instalado o mcp-server dele)
try:
    from notebooklm_mcp.server import get_client
except ImportError:
    print("NotebookLM MCP server não encontrado. Certifique-se de que está instalado.")
    exit(1)

def get_latest_video(youtube, channel_id):
    """Busca o vídeo mais recente postado em um canal usando a Playlist de Uploads."""
    try:
        # Pega a "playlist" de uploads do canal
        channels_response = youtube.channels().list(
            part='contentDetails',
            id=channel_id
        ).execute()
        
        if not channels_response.get('items'):
            print(f"Canal {channel_id} não encontrado.")
            return None
            
        uploads_playlist_id = channels_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        
        # Pega o primeiro vídeo da playlist
        playlistitems_response = youtube.playlistItems().list(
            part='snippet',
            playlistId=uploads_playlist_id,
            maxResults=1
        ).execute()

        if not playlistitems_response.get('items'):
            print(f"Nenhum vídeo encontrado no canal {channel_id}.")
            return None

        video = playlistitems_response['items'][0]['snippet']
        video_id = video['resourceId']['videoId']
        title = video['title']
        url = f"https://www.youtube.com/watch?v={video_id}"
        
        return {"title": title, "url": url, "channel_id": channel_id}

    except Exception as e:
        print(f"Erro ao buscar vídeo do canal {channel_id}: {e}")
        return None

def main():
    print("=== Iniciando POC Youtube -> NotebookLM ===")
    
    # 1. Carregar chave da API do Youtube
    load_dotenv()
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        print("Erro: Chave YOUTUBE_API_KEY não encontrada no arquivo .env")
        return

    # 2. Carregar a lista de canais
    try:
        with open("canais_alvo.json", "r", encoding="utf-8") as f:
            data = json.load(f)
            canais = data.get("canais", [])
    except FileNotFoundError:
        print("Erro: Arquivo canais_alvo.json não encontrado.")
        return

    if not canais:
        print("Nenhum canal configurado em canais_alvo.json")
        return

    # 3. Inicializar cliente Youtube
    youtube = build('youtube', 'v3', developerKey=api_key)

    videos_encontrados = []
    print("\n--- Buscando vídeos recentes ---")
    for canal in canais:
        print(f"Buscando canal ID: {canal}")
        video_data = get_latest_video(youtube, canal)
        if video_data:
            print(f" -> Encontrado: {video_data['title']}")
            print(f" -> Link: {video_data['url']}")
            videos_encontrados.append(video_data)
        time.sleep(1) # Cuidado com limite de API

    if not videos_encontrados:
        print("Nenhum vídeo encontrado para prosseguir.")
        return

    # 4. Enviar os vídeos para o NotebookLM via MCP
    print("\n--- Conectando ao NotebookLM ---")
    try:
        client = get_client()
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
        notebook_title = f"Cartola Teste {timestamp}"
        print(f"Criando Notebook: '{notebook_title}'...")
        
        notebook = client.create_notebook(title=notebook_title)
        
        if not notebook:
            print("Falha ao criar o Notebook.")
            return
            
        notebook_id = notebook.id
        print(f"Notebook ID: {notebook_id} criado. Inserindo vídeos...")

        # Adiciona urls 
        for v in videos_encontrados:
            print(f"Adicionando fonte: {v['url']}")
            res = client.add_url_source(notebook_id, url=v['url'])
            if res:
                print(" -> Fonte adicionada com sucesso.")
            else:
                print(" -> Falha ao adicionar fonte.")
            
        print("\nTodos os vídeos adicionados! \nAbra https://notebooklm.google.com/ para ver seu notebook.")

    except Exception as e:
        print(f"Ocorreu um erro no pipeline com NotebookLM: {e}")

if __name__ == "__main__":
    main()
