import pytest

from verbete.adaptadores.modelo_em_disco import ModeloPronto
from verbete.aplicacao.monitoramento import comparar_periodos, precisa_de_atencao
from verbete.aplicacao.treino import Divisao, ajustar_com_limiar


@pytest.fixture
def modelo(registros, temas):
    m, limiares = ajustar_com_limiar(Divisao.por_ano(registros, 2022, 2023), temas)
    return ModeloPronto.de(m, temas, limiares, {})


def test_mesmo_tipo_de_texto_nao_alerta(modelo, registros):
    r = comparar_periodos(modelo, registros[:225], registros[225:])
    assert not precisa_de_atencao(r)
    assert r["palavras_novas"]["atual"] == 0
    assert r["proposicoes"] == {"base": 225, "atual": 225}


def test_pauta_concentrada_em_um_tema_alerta(modelo, registros):
    novo = [{**r, "ementa": "hospital vacina leito paciente"} for r in registros]
    r = comparar_periodos(modelo, registros, novo)
    assert r["psi_dos_temas"]["faixa"] == "alerta"
    assert precisa_de_atencao(r)


def test_assunto_novo_aparece_como_palavra_nova_e_sem_resposta(modelo, registros):
    novo = [{**r, "ementa": "criptoativo blockchain metaverso"} for r in registros]
    r = comparar_periodos(modelo, registros, novo)
    assert r["palavras_novas"]["atual"] == 1
    assert r["sem_resposta"]["atual"] == 1


def test_recusa_periodo_curto(modelo, registros):
    with pytest.raises(ValueError, match="200"):
        comparar_periodos(modelo, registros, registros[:10])
