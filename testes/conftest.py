import numpy as np
import pytest

PALAVRAS = {
    "Saúde": ["hospital", "vacina", "medico", "paciente", "leito"],
    "Educação": ["escola", "professor", "aluno", "ensino", "merenda"],
    "Transporte": ["rodovia", "veiculo", "transito", "pedagio", "onibus"],
}


@pytest.fixture
def temas():
    return list(PALAVRAS)


@pytest.fixture
def registros():
    """Corpus sintético em que a palavra define o tema, em três anos."""
    rng = np.random.default_rng(17)
    saida = []
    for ano in (2021, 2022, 2023):
        for i in range(150):
            escolhidos = rng.choice(list(PALAVRAS), rng.integers(1, 3), replace=False)
            texto = [p for t in escolhidos for p in rng.choice(PALAVRAS[t], 3)]
            texto += list(rng.choice(["institui", "programa", "nacional", "cria"], 3))
            saida.append(
                {
                    "id": ano * 1000 + i,
                    "ano": ano,
                    "ementa": " ".join(texto),
                    "ementa_detalhada": "",
                    "keywords": " ".join(escolhidos),
                    "temas": sorted(escolhidos),
                }
            )
    return saida
