# Cartola Mestre — Instruções para o agente de IA

Este arquivo é lido automaticamente por assistentes de IA (Antigravity, Claude Code, Cursor)
ao abrir o projeto. Ele orienta como ajudar quem está configurando o app.

## Contexto

O **Cartola Mestre** é um app web (FastAPI + frontend estático) que monta a escalação
ideal do Cartola FC a partir de vídeos de influenciadores no YouTube, processados pelo
NotebookLM via MCP. Veja o [README.md](README.md) para a visão completa.

## Quando o usuário quiser configurar / instalar / rodar o projeto

Use a skill **`configurar-cartola-mestre`** (em `.claude/skills/` e `.agents/skills/`).
Ela conduz, passo a passo: ambiente virtual, dependências, chaves de API (YouTube e
The Odds), criação do `.env`, autenticação no NotebookLM e inicialização do servidor.

## Regras importantes

- **Segredos ficam só no `.env` local.** Nunca versione o `.env`, nunca rode `git add .env`,
  nunca cole chaves de API em arquivos que vão pro GitHub. O `.gitignore` já protege isso.
- O ambiente é **Windows / PowerShell**. Prefira chamar `.venv\Scripts\python.exe` diretamente.
- As dependências estão em `requirements.txt`. O modelo de variáveis está em `.env.example`.
- Fale de forma simples — o usuário pode ser iniciante.
