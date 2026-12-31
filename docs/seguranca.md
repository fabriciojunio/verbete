# Relatório de segurança

**Alvo:** API de classificação, versão 1.0.0 · **Data:** 31/12/2026 · **Método:** OWASP API Security Top 10 (2023) e WSTG 4.2, em instância local

## Escopo

A API recebe ementas e devolve temas. Ela não tem usuário, não grava dado e não acessa a rede. O painel é uma página estática com dados já somados. Fora do escopo: a infraestrutura de quem hospedar a API.

## Achados

| # | Achado | Severidade | Situação |
|---|---|---|---|
| 1 | Limite de pedidos contornável com `X-Forwarded-For` | Média | Corrigido |
| 2 | Resposta sem ter lido nenhuma palavra | Baixa | Corrigido |
| 3 | Corpo grande enviado em pedaços recebia 400 sem motivo | Informativa | Corrigido |

### 1. Limite de pedidos contornável com `X-Forwarded-For`

**Onde:** servidor Uvicorn, configuração padrão. **Classificação:** API4:2023, CWE-348.

O limite usa o endereço da conexão. O Uvicorn, por padrão, troca esse endereço pelo cabeçalho `X-Forwarded-For` quando a conexão vem da própria máquina. Quem estivesse atrás de um proxy local mandava um endereço novo por pedido e nunca chegava ao limite.

**Reprodução:** 90 pedidos em sequência, cada um com `X-Forwarded-For: 10.0.0.N`. Antes: 90 respostas 200. Depois: 429 assim que a cota acaba.

**Por que os testes não pegaram:** o cliente de teste chama a aplicação em memória e não passa pelo Uvicorn. O ataque só apareceu contra o servidor em execução, e por isso `testes/pentest.sh` roda no CI contra o contêiner.

**Correção:** `proxy_headers=False` no comando e `--no-proxy-headers` na imagem, com teste para os dois. Atrás de um proxy, o limite por cliente deve ficar no proxy.

### 2. Resposta sem ter lido nenhuma palavra

**Classificação:** falha de lógica.

Texto sem termo conhecido chegava ao modelo como vetor vazio. Sobrava o intercepto, que com classes balanceadas fica perto de 0,45, acima do limiar de vários temas. A API respondia "Educação" para `xilofone quartzo zebra`.

**Correção:** sem termo conhecido não há tema, e a resposta traz `responde: false`.

### 3. Corpo grande enviado em pedaços

O limite interrompia a leitura, mas o framework capturava o erro e respondia 400 genérico. Agora a resposta é 413. A memória já estava protegida antes.

## O que foi testado e resistiu

| Risco | Teste |
|---|---|
| API3, propriedades não previstas | campo extra no JSON é recusado com 422 |
| API4, consumo sem limite | corpo de 1 MB, com e sem tamanho anunciado; JSON com 100 mil níveis; 20 ementas de 5.000 caracteres no máximo |
| API7, requisição forjada pelo servidor | a API não faz requisição |
| API8, configuração | documentação fechada, cabeçalhos em toda resposta, sem CORS, servidor não identificado |
| Injeção de SQL, HTML e modelo de texto | o texto vira vetor; só termo do vocabulário treinado volta na resposta |
| Desserialização insegura (CWE-502) | modelo sem pickle, com SHA-256 conferido |
| Vazamento por erro ou log | erro interno genérico; log sem conteúdo; validação não devolve o texto recebido |
| Caminho de arquivo | `../` e `%2e%2e` devolvem 404; o carregador só aceita conjunto e ano de lista fixa |

API1, API2 e API5 tratam de autorização entre usuários e não se aplicam: todo mundo recebe a mesma resposta pública.

## Limites conhecidos

- O limite de pedidos vive na memória de um processo. Com mais de uma cópia da API, ele precisa ir para o proxy.
- A API não autentica. Para uso interno, ponha um proxy com autenticação na frente.
- O SHA-256 do modelo não é assinatura. Ver a [decisão 5](adr/0005-modelo-sem-pickle.md).

## Como repetir

```bash
verbete servir &
bash testes/pentest.sh http://127.0.0.1:8000
```

O roteiro recusa qualquer endereço que não seja a própria máquina.
