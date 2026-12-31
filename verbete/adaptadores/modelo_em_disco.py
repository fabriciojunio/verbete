"""Guarda e carrega o classificador sem usar pickle.

Abrir um pickle executa o código que estiver dentro dele. Um arquivo de modelo
trocado viraria execução de código no servidor da API. O modelo linear cabe em
três coisas simples: vocabulário, pesos IDF e uma matriz de coeficientes. Aqui
elas vão para JSON e para NPZ lido com `allow_pickle=False`.

O arquivo de ficha guarda o SHA-256 dos dois e a versão do formato. Conteúdo que
não bate é recusado antes de ser usado.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from verbete.aplicacao.classificador import VAZIAS, TfidfLinear

FORMATO = 1


class ModeloInvalido(RuntimeError):
    """O modelo em disco está incompleto, alterado ou em outro formato."""


@dataclass
class ModeloPronto:
    """O que a API precisa para responder: pesos, temas, limiares e a ficha."""

    temas: list[str]
    vocabulario: dict[str, int]
    idf: np.ndarray
    coeficientes: np.ndarray
    interceptos: np.ndarray
    limiares: np.ndarray
    ficha: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer

        n_termos, n_temas = len(self.vocabulario), len(self.temas)
        esperado = {
            "idf": (self.idf.shape, (n_termos,)),
            "coeficientes": (self.coeficientes.shape, (n_temas, n_termos)),
            "interceptos": (self.interceptos.shape, (n_temas,)),
            "limiares": (self.limiares.shape, (n_temas,)),
        }
        for nome, (veio, quer) in esperado.items():
            if veio != quer:
                raise ModeloInvalido(f"{nome} com formato {veio}, esperado {quer}")
        self._vetorizador = TfidfVectorizer(
            vocabulary=self.vocabulario,
            ngram_range=(1, 2),
            stop_words=sorted(VAZIAS),
            sublinear_tf=True,
        )
        self._vetorizador.idf_ = self.idf
        self._termos = np.empty(n_termos, dtype=object)
        for termo, i in self.vocabulario.items():
            self._termos[i] = termo

    @classmethod
    def de(cls, modelo: TfidfLinear, temas: list[str], limiares: np.ndarray, ficha: dict):
        vocabulario = {t: int(i) for t, i in modelo.vetorizador.vocabulary_.items()}
        coef = np.zeros((len(temas), len(vocabulario)), dtype=np.float32)
        # Tema sem caso no treino fica com probabilidade zero, igual ao original.
        base = np.full(len(temas), -np.inf)
        for j, m in enumerate(modelo.modelos):
            if m is not None:
                coef[j], base[j] = m.coef_[0], m.intercept_[0]
        return cls(
            temas, vocabulario, modelo.vetorizador.idf_, coef, base, np.asarray(limiares), ficha
        )

    def _matriz(self, textos: list[str]):
        return self._vetorizador.transform(textos)

    def escores(self, textos: list[str]) -> np.ndarray:
        return self._probabilidades(self._matriz(textos))

    def _probabilidades(self, x) -> np.ndarray:
        z = x @ self.coeficientes.T + self.interceptos
        return 1 / (1 + np.exp(-np.clip(z, -500, 500)))

    def decidir(self, textos: list[str]) -> tuple[np.ndarray, np.ndarray]:
        """Escores e temas aceitos.

        Texto sem nenhum termo do vocabulário não é aceito em tema nenhum. Nele
        sobra só o intercepto, e com classes balanceadas o intercepto fica perto
        de 0,45: acima do limiar de vários temas, sem ter lido uma palavra.
        """
        x = self._matriz(textos)
        escores = self._probabilidades(x)
        leu_algo = np.asarray(x.getnnz(axis=1) > 0)[:, None]
        return escores, (escores >= self.limiares) & leu_algo

    def explicar(self, texto: str, tema: int, quantos: int = 5) -> list[dict]:
        """Termos do próprio texto que mais empurraram a favor do tema."""
        linha = self._matriz([texto]).tocoo()
        partes = linha.data * self.coeficientes[tema, linha.col]
        ordem = np.argsort(-partes)[:quantos]
        return [
            {"termo": str(self._termos[linha.col[i]]), "contribuicao": round(float(partes[i]), 4)}
            for i in ordem
            if partes[i] > 0
        ]


def _resumo(arquivo: Path) -> str:
    return hashlib.sha256(arquivo.read_bytes()).hexdigest()


def salvar(modelo: ModeloPronto, pasta: Path) -> Path:
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    vocabulario, pesos = pasta / "vocabulario.json", pasta / "pesos.npz"
    vocabulario.write_text(
        json.dumps({"temas": modelo.temas, "termos": modelo.vocabulario}, ensure_ascii=False),
        encoding="utf-8",
    )
    np.savez_compressed(
        pesos,
        idf=modelo.idf.astype(np.float32),
        coeficientes=modelo.coeficientes.astype(np.float32),
        interceptos=modelo.interceptos,
        limiares=modelo.limiares,
    )
    ficha = {
        **modelo.ficha,
        "formato": FORMATO,
        "sha256": {a.name: _resumo(a) for a in (vocabulario, pesos)},
    }
    (pasta / "ficha.json").write_text(
        json.dumps(ficha, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return pasta


def carregar(pasta: Path) -> ModeloPronto:
    pasta = Path(pasta)
    try:
        ficha = json.loads((pasta / "ficha.json").read_text(encoding="utf-8"))
        if ficha.get("formato") != FORMATO:
            raise ModeloInvalido(f"formato {ficha.get('formato')!r}, esperado {FORMATO}")
        for nome in ("vocabulario.json", "pesos.npz"):
            if _resumo(pasta / nome) != ficha["sha256"][nome]:
                raise ModeloInvalido(f"{nome} não bate com o SHA-256 da ficha")
        textos = json.loads((pasta / "vocabulario.json").read_text(encoding="utf-8"))
        with np.load(pasta / "pesos.npz", allow_pickle=False) as pesos:
            return ModeloPronto(
                temas=textos["temas"],
                vocabulario=textos["termos"],
                idf=pesos["idf"].astype(np.float64),
                coeficientes=pesos["coeficientes"],
                interceptos=pesos["interceptos"],
                limiares=pesos["limiares"],
                ficha=ficha,
            )
    except FileNotFoundError as exc:
        raise ModeloInvalido(f"falta {Path(exc.filename).name} em {pasta}") from exc
    except (KeyError, json.JSONDecodeError) as exc:
        raise ModeloInvalido(f"ficha ou vocabulário ilegível em {pasta}") from exc
