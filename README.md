# ⚽ Cartola Mestre

App web que monta a **escalação ideal** do Cartola FC automaticamente: ele busca os
vídeos mais recentes dos maiores influenciadores no YouTube, envia tudo para o
**NotebookLM** (IA do Google) e calcula o **consenso** — os jogadores mais indicados
por posição — exibindo o resultado em um campo de futebol interativo.

> Projeto de demonstração da Masterclass. Siga o passo a passo abaixo para rodar na sua máquina.

---

## 🤖 Atalho: deixe a IA configurar pra você

Este projeto já vem com uma **skill de configuração**. Se você usa o **Antigravity**
(ou o Claude Code), basta abrir a pasta do projeto no seu assistente e pedir:

> **"Me ajude a configurar o Cartola Mestre"**

A IA vai detectar a skill `configurar-cartola-mestre` e te guiar passo a passo
(instalar dependências, pegar as chaves de API, criar o `.env` e ligar o app).
Prefere fazer na mão? É só seguir o guia abaixo. 👇

---

## ✅ Pré-requisitos

- **Python 3.11+** instalado ([python.org](https://www.python.org/downloads/) — marque "Add Python to PATH")
- **Google Chrome** instalado (usado para autenticar no NotebookLM)
- Uma **conta Google** (para o NotebookLM)

---

## 🚀 Passo a passo

### 1. Baixe o projeto
Baixe o ZIP pelo GitHub (botão verde **Code → Download ZIP**) e extraia,
ou clone:
```bash
git clone <url-do-repositorio>
cd Projeto-Cartola-Mestre
```

### 2. Crie o ambiente virtual e instale as dependências
No **PowerShell**, dentro da pasta do projeto:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
> Se o PowerShell bloquear o `Activate.ps1`, rode antes:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 3. Pegue suas chaves de API

**🔑 YouTube Data API v3 (obrigatória)**
1. Acesse o [Google Cloud Console](https://console.cloud.google.com/)
2. Crie um projeto → **APIs e Serviços → Biblioteca**
3. Procure e **ative** a *YouTube Data API v3*
4. Vá em **Credenciais → Criar credenciais → Chave de API** e copie a chave

**🔑 The Odds API (opcional — mostra as probabilidades dos jogos)**
1. Crie uma conta gratuita em [the-odds-api.com](https://the-odds-api.com/)
2. Copie a sua API key do painel

### 4. Crie o arquivo `.env`
Copie o modelo e preencha com as suas chaves:
```powershell
copy .env.example .env
```
Abra o `.env` e substitua os `COLE_SUA_CHAVE_AQUI` pelas chaves reais:
```
YOUTUBE_API_KEY=sua_chave_do_youtube
THE_ODDS_API_KEY=sua_chave_da_odds_api
```
> ⚠️ O `.env` é **pessoal e secreto**. Ele nunca é enviado ao GitHub (o `.gitignore` bloqueia).

### 5. Autentique no NotebookLM
O app usa sua conta Google no NotebookLM via Chrome. Rode uma vez:
```powershell
.venv\Scripts\notebooklm-mcp-auth
```
Uma janela do Chrome vai abrir — faça login na sua conta Google e autorize o acesso ao NotebookLM.

### 6. (Opcional) Configure os canais analisados
O arquivo [`canais_alvo.json`](canais_alvo.json) tem os **IDs dos canais** do YouTube
que serão analisados. Você pode trocar pelos seus canais preferidos.
O ID de um canal aparece na URL `youtube.com/channel/UC...` (começa com `UC`).

### 7. Rode o app
```powershell
.venv\Scripts\python.exe -m uvicorn backend_app:app --host 127.0.0.1 --port 8000 --reload
```
Abra no navegador: **http://localhost:8000/app/**

Clique em **"Buscar Escalação Ideal"** e aguarde a mágica acontecer. ✨

---

## 🖱️ (Opcional) Criar um atalho na Área de Trabalho
Para abrir o app com um clique duplo, rode uma vez:
```powershell
powershell -ExecutionPolicy Bypass -File criar_atalho.ps1
```
Isso cria um ícone "Cartola Mestre" na sua Área de Trabalho que sobe o servidor e abre o navegador.

---

## 🆘 Problemas comuns

| Problema | Solução |
|---|---|
| `YOUTUBE_API_KEY não encontrada` | Confira se o arquivo se chama exatamente `.env` e se a chave está preenchida |
| Nenhum vídeo encontrado para a rodada | Os influenciadores ainda não postaram vídeo específico daquela rodada — tente mais perto do fim de semana |
| Erro de autenticação no NotebookLM | Rode `.venv\Scripts\notebooklm-mcp-auth` de novo e refaça o login |
| `ModuleNotFoundError` | O ambiente virtual não está ativo — rode `.venv\Scripts\Activate.ps1` e reinstale com `pip install -r requirements.txt` |

---

## 🗂️ Estrutura do projeto
```
backend_app.py        → servidor FastAPI (lógica + APIs)
canais_alvo.json      → lista de canais do YouTube analisados
requirements.txt      → dependências Python
.env.example          → modelo das chaves de API (copie para .env)
public/               → frontend (HTML, CSS, JS)
tools/                → scripts auxiliares
```
