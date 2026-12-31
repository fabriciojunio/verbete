# 4. Não levar nome de deputado além do arquivo bruto

**Data:** 31/12/2026 · **Situação:** aceita

## Contexto

Os arquivos trazem nome, foto, partido e voto de cada deputado. São dados públicos, mas voto ligado a uma pessoa revela opinião política, que a LGPD trata como dado sensível (art. 5º, II). Nenhuma pergunta do projeto depende do nome.

## Decisão

A camada prata guarda só tipo de autor, partido e estado, e soma os votos por partido. A amostra dos testes tem os campos de pessoa apagados.

## Consequências

- O projeto não responde como um deputado específico votou. Quem quiser isso encontra no portal da Câmara.
- O teste `nenhum_nome_de_pessoa` quebra a carga se uma coluna dessas aparecer.
