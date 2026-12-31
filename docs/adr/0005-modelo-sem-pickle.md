# 5. Guardar o modelo em JSON e NPZ, e não em pickle

**Data:** 31/12/2026 · **Situação:** aceita

## Contexto

O caminho comum para salvar um modelo do scikit-learn é o pickle. Abrir um pickle executa o código que estiver dentro dele, então trocar o arquivo do modelo daria controle do servidor da API.

## Decisão

O modelo é linear. Vocabulário, pesos IDF, coeficientes e limiares bastam para reproduzir a resposta. Eles ficam em JSON e em NPZ lido com `allow_pickle=False`, e a ficha guarda o SHA-256 dos dois.

## Consequências

- Arquivo alterado, incompleto ou de outro formato é recusado na subida.
- O SHA-256 fica ao lado dos arquivos. Ele pega corrupção e troca acidental, mas não um invasor que possa reescrever a pasta inteira. Contra isso a pasta entra no contêiner só para leitura.
- Trocar de família de modelo exige escrever outro formato.
