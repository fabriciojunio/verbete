# Histórico de versões

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e a numeração segue o [versionamento semântico](https://semver.org/lang/pt-BR/).

## [1.0.0] - 2026-12-31

### Adicionado
- Carga dos arquivos anuais da Câmara, de 2019 a 2026, com ETag e SHA-256.
- Base analítica em DuckDB com dbt: camadas prata, ouro e marts, 66 testes de dados.
- Sete análises em SQL sobre a base.
- Chance de virar lei com riscos concorrentes e monitoramento de deriva com PSI.
- API de classificação, em contêiner sem privilégio, com teste de invasão próprio.
- Painel com dez gráficos, tabela de cada um, tema escuro e versão de celular.
- Esteira com testes, análise estática, varredura de dependências e de contêiner.

### Alterado
- O treino passou de 4.500 projetos para a base inteira. Micro-F1 de 0,678 em 2025.
- O modelo é gravado em formato aberto, sem pickle.

### Corrigido
- A amostra antiga pegava só o começo de cada ano, porque a API devolve em ordem de data.
- O limite de pedidos da API podia ser contornado com o cabeçalho `X-Forwarded-For`.

## [0.1.0] - 2026-10

### Adicionado
- Classificador de temas com 4.500 projetos de 2022 a 2024, comparado a duas regras simples, com o vazamento da indexação medido.
