# Projeto Cartola Mestre - Constituição do Projeto (gemini.md)

## 1. A Estrela Guia
Um Aplicativo Web dinâmico e esteticamente premium que, com um único clique ("Buscar Escalação Ideal"), orquestra as seguintes ações:
1. Extrai os vídeos mais recentes de influenciadores do Cartola no YouTube.
2. Envia os vídeos para o NotebookLM via MCP.
3. Pergunta qual é a escalação usada por cada influenciador.
4. Calcula a "Escalação Ideal" (frequência de votos/consenso) de forma matemática.

## 2. Invariantes Arquiteturais (Camadas A.N.T.)
- **Camada 1 (Arquitetura):** Documentações e regras (este arquivo, planos). A lógica geral é determinística, exceto na sumarização da IA.
- **Camada 2 (Navegação/Orquestração):** O Backend do Web App (ex: API em Python ou Node) que gerencia as etapas do fluxo, comunicando-se com o Front e chamando as ferramentas na ordem exata.
- **Camada 3 (Ferramentas):** Scripts atômicos (buscar dados no YouTube, invocar o MCP do NotebookLM, processar a resposta de texto para gerar um JSON da escalação formatada).
- **Estilo Visual:** Mínimo de abstração na UX. Interface deve refletir feedback de estado imediato (ex: "Lendo canal Fulano...", "Extraindo escalações...").

## 3. Esquemas de Dados e Fluxo (Data First)

### 3.1. Fonte da Verdade (Entrada de Canais)
Um arquivo de configuração (`canais_alvo.json`) contendo a lista base a ser consultada.
```json
{
  "canais": [
    "UC_ExDMPLoDeCana1",
    "UC_ExDMPLoDeCana2"
  ]
}
```

### 3.2. Payload 1: Busca no YouTube (API v3)
- **Ação:** Buscar o último vídeo de cada canal.
- **Saída Estruturada Esperada:**
```json
{
  "videos_recentes": [
    {
      "canal": "Cartoleiro Fanático",
      "url": "https://youtube.com/watch?v=123xyz",
      "titulo_video": "DICAS DA RODADA 15!"
    }
  ]
}
```

### 3.3. Payload 2: Processamento NotebookLM (MCP)
- **Ação 1:** `notebook_create(title="Consenso Rodada X")` -> gera ID.
- **Ação 2:** Loop com `notebook_add_url(notebook_id, url)` para cada vídeo retornado do Payload 1.
- **Ação 3:** `notebook_query(notebook_id, "Detalhe a escalação exata sugerida por cada um dos canais analisados. Extraia o nome dos jogadores, posição e, se aplicável, quem é o capitão.")`
- **Saída:** Texto discursivo bruto do NotebookLM.

### 3.4. Payload Final: Extração de Consenso e Formatação
- **Ação:** Um micro-serviço lê o texto bruto e formata em JSON unificado, contando os votos por posição.
- **Saída Estruturada para a UI:**
```json
{
  "escalacao_ideal": {
    "goleiro": {"nome": "João (Time A)", "votos": 4, "total_fontes": 5},
    "laterais": [...],
    "zagueiros": [...],
    "meias": [...],
    "atacantes": [...],
    "tecnico": {...}
  }
}
```

## 4. Regras Comportamentais
- **Proibição de Alucinação:** Se a IA falhar em identificar a formação em um dos vídeos (ex: vídeo não tinha o conteúdo), deve-se apenas pular este vídeo no cálculo final da média.
- **Segurança:** O arquivo `.env` para a "YouTube Data API Key" é estrito, e não deve ser gerado ou exposto em arquivos lidos no frontend web.
