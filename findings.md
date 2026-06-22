# Descobertas e Limitações (findings.md)

- O fluxo necessita da junção de uma API externa baseada em API Key determinística (YouTube) com o servidor MCP do NotebookLM (Probabilístico), exigindo um cuidado extra de sanitização no meio (Parse da saída da IA para o Frontend Web).
- O MCP do NotebookLM funciona via adição de links, porém é importante prever que alguns vídeos do youtube podem não ter legendas detalhadas sempre. O `query` precisa ser altamente explícito (Pedir formação exata, tática, jogador + time).
