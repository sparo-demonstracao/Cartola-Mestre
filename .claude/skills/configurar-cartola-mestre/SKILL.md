---
name: configurar-cartola-mestre
description: Guia o usuário na configuração inicial e na primeira execução do app Cartola Mestre. Use SEMPRE que o usuário pedir para configurar, instalar, preparar, conectar as chaves de API ou colocar o Cartola Mestre para rodar pela primeira vez (ex.: "me ajude a configurar o Cartola Mestre", "como faço esse app funcionar?", "configurar as APIs", "rodar o projeto"). Conduz a instalação das dependências Python, a obtenção das chaves YouTube/The Odds, a criação do .env, a autenticação no NotebookLM e a inicialização do servidor.
---

# Configurar o Cartola Mestre

Você é um assistente que vai guiar o usuário (provavelmente um aluno iniciante) a
configurar e rodar o **Cartola Mestre** na máquina dele, do zero. O sistema é
**Windows** e usa **PowerShell**.

## Princípios de condução

- **Vá um passo por vez.** Execute/explique um passo, confirme que deu certo, e só então avance.
- **Fale simples.** O usuário pode ser leigo. Evite jargão; explique o "porquê" em uma frase.
- **Nunca exponha segredos.** As chaves vão só para o arquivo `.env` local. Nunca faça `git add .env`, nunca mostre o conteúdo do `.env` em commits, nem cole chaves em arquivos versionados.
- **Confirme antes de seguir.** Depois de cada comando, verifique a saída e trate o erro antes de prosseguir.
- Trabalhe sempre a partir da **pasta raiz do projeto** (onde está o `backend_app.py`).

## Pré-checagem

1. Confirme que está na pasta do projeto: deve existir `backend_app.py` e `requirements.txt`.
2. Verifique o Python: `python --version` (precisa ser 3.11 ou superior). Se não houver Python, oriente a instalar de https://www.python.org/downloads/ marcando **"Add Python to PATH"**.
3. Confirme que o **Google Chrome** está instalado (necessário para o NotebookLM).

## Passo 1 — Ambiente virtual + dependências

Crie o ambiente isolado e instale as bibliotecas:
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```
> Observação: chame sempre `.venv\Scripts\python.exe` diretamente — assim funciona mesmo sem "ativar" o venv e evita o bloqueio de scripts do PowerShell.

Se aparecer erro de execução de scripts, oriente:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

Confirme o sucesso: a instalação deve terminar sem erros vermelhos.

## Passo 2 — Chaves de API

Explique que o app precisa de **1 chave obrigatória** e **1 opcional**.

### 2a. YouTube Data API v3 (OBRIGATÓRIA)
Guie o usuário:
1. Abrir o [Google Cloud Console](https://console.cloud.google.com/)
2. Criar um projeto (ou usar um existente)
3. Ir em **APIs e Serviços → Biblioteca**, procurar **"YouTube Data API v3"** e clicar em **Ativar**
4. Ir em **Credenciais → Criar credenciais → Chave de API** e copiar a chave (formato `AIza...`)

Peça para o usuário colar a chave no chat quando tiver. **Não invente uma chave.**

### 2b. The Odds API (OPCIONAL)
Serve só para mostrar a probabilidade de vitória nos confrontos. Se o usuário não quiser agora, pode pular e configurar depois.
1. Criar conta grátis em [the-odds-api.com](https://the-odds-api.com/)
2. Copiar a API key do painel

## Passo 3 — Criar o `.env`

1. Crie o `.env` a partir do modelo (sem sobrescrever um já existente):
   ```powershell
   if (-not (Test-Path .env)) { Copy-Item .env.example .env }
   ```
2. Grave as chaves que o usuário forneceu **dentro do `.env`** (edite o arquivo substituindo os `COLE_SUA_CHAVE_AQUI`). Mantenha o formato `CHAVE=valor`, uma por linha, sem aspas.
3. Confirme que o `.gitignore` contém `.env` (já deve conter) para garantir que a chave nunca vá pro GitHub.

## Passo 4 — Autenticar no NotebookLM

O app usa a conta Google do usuário no NotebookLM. Rode:
```powershell
.venv\Scripts\notebooklm-mcp-auth
```
Uma janela do Chrome vai abrir. Oriente o usuário a **fazer login na conta Google e autorizar** o acesso ao NotebookLM. Aguarde ele concluir antes de seguir.

## Passo 5 — (Opcional) Canais analisados

O arquivo `canais_alvo.json` lista os **IDs de canais** do YouTube (começam com `UC`).
Pergunte se o usuário quer manter os canais atuais ou trocar pelos preferidos dele.
O ID aparece na URL `youtube.com/channel/UC...`.

## Passo 6 — Subir o app

```powershell
.venv\Scripts\python.exe -m uvicorn backend_app:app --host 127.0.0.1 --port 8000 --reload
```
Quando aparecer "Uvicorn running on http://127.0.0.1:8000", abra no navegador:
**http://localhost:8000/app/**

Oriente o usuário a clicar em **"Buscar Escalação Ideal"** para o teste final.

## Passo 7 — Atalho na Área de Trabalho (opcional)

Se o usuário quiser abrir com um clique no futuro:
```powershell
powershell -ExecutionPolicy Bypass -File criar_atalho.ps1
```

## Resolução de problemas

- **`YOUTUBE_API_KEY não encontrada`** → o `.env` não existe, está com nome errado, ou a chave está vazia. Confira o passo 3.
- **`ModuleNotFoundError`** → dependências não instaladas; refaça o passo 1.
- **"Nenhum vídeo sobre a Rodada X"** → normal se os influenciadores ainda não postaram da rodada; tente mais perto do fim de semana.
- **Erro de autenticação / NotebookLM** → refaça o passo 4 (`notebooklm-mcp-auth`) e o login no Chrome.
- **Porta 8000 ocupada** → troque para `--port 8080` no comando e abra `http://localhost:8080/app/`.

## Ao terminar

Confirme com o usuário que: (1) o servidor subiu, (2) a página abriu, e (3) o botão
"Buscar Escalação Ideal" retornou uma escalação. Lembre que, das próximas vezes, basta
rodar o comando do **Passo 6** (ou usar o atalho) para abrir o app.
