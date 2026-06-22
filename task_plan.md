# Plano de Tarefas (task_plan.md)

## 📌 Fase V: Visão
- [x] Levantar requisitos e definir Estrela Guia.
- [x] Inicializar Memória do Projeto (`gemini.md`, `task_plan.md`, `findings.md`, `progress.md`).
- [x] Criar Data Schema de Entradas e Saídas do Sistema Padrão.
- [ ] Obter YouTube Data API v3 Key.

## 🔗 Fase L: Link
- [x] Configurar credenciais base (`.env`).
- [x] Criar Ferramenta 1: Conexão e leitura de últimos vídeos do YouTube.
- [ ] Criar Ferramenta 2: Handshake com o NotebookLM MCP (Teste de inserção de vídeos / extração de escalação base).

## 🏗️ Fase A: Arquitetura
- [ ] Desenvolver a camada de Orquestração (Recebe trigger Web -> Chama as ferramentas Python em sequência).
- [ ] Criar o parser do dado textual do NotebookLM para JSON (Escalação Final baseada na maioria).

## ✨ Fase E: Estilo
- [ ] Estruturar Frontend em WebApp limpo (.html, .css, .js).
- [ ] Aplicar estilo premium deslumbrante na Home ("Buscar Escalação Ideal").
- [ ] Estilar o Componente UI do campo de futebol que vai abrigar os jogadores da Escalação Ideal.

## 🚀 Fase G: Gatilho
- [ ] Teste end-to-end com botão Acionador UI enviando a request e renderizando de volta.
- [ ] Opcional: deploy na VPS via rotina /publicar-app.
