"""O classificador e as duas regras simples com que ele é comparado.

    sempre os frequentes   dá os temas mais comuns a toda proposição, sem ler o
                           texto. É o piso
    por palavra-chave      procura o nome do tema na ementa. É o que uma pessoa
                           monta em uma tarde
    TF-IDF linear          palavras e pares de palavras, com uma regressão
                           logística por tema

O modelo é linear de propósito: o coeficiente é a explicação. Quem recebe a
classificação pode ver quais palavras pesaram.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

import numpy as np

# Palavras que aparecem em quase toda ementa e não distinguem tema. A lista é
# curta porque o TF-IDF já reduz o peso das outras.
VAZIAS = frozenset(
    [
        "a",
        "o",
        "as",
        "os",
        "um",
        "uma",
        "uns",
        "umas",
        "de",
        "do",
        "da",
        "dos",
        "das",
        "em",
        "no",
        "na",
        "nos",
        "nas",
        "por",
        "para",
        "com",
        "sem",
        "sobre",
        "ao",
        "aos",
        "à",
        "às",
        "e",
        "ou",
        "que",
        "se",
        "como",
        "ser",
        "sao",
        "e'",
        "sua",
        "seu",
        "suas",
        "seus",
        "este",
        "esta",
        "estes",
        "estas",
        "esse",
        "essa",
        "isso",
        "aquele",
        "aquela",
        "pelo",
        "pela",
        "pelos",
        "pelas",
        "lei",
        "art",
        "artigo",
        "n",
        "numero",
        "dispoe",
        "dispõe",
        "altera",
        "acrescenta",
        "da",
        "da",
    ]
)


class VocabularioVazio(ValueError):
    """Nenhum termo sobreviveu ao vetorizador.

    Tem tipo próprio porque a causa é sempre de configuração, nunca de dado
    corrompido, e quem lê o erro precisa saber o que mexer.
    """


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento, só letras e espaço.

    A ementa é escrita por muitas mãos e a acentuação varia. Sem isso, "público" e
    "publico" seriam dois termos, cada um com metade da frequência.
    """
    if not texto:
        return ""
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def montar_texto(registro: dict, usar_keywords: bool, usar_ementa_detalhada: bool = True) -> str:
    """O texto que entra no modelo.

    `keywords` só entra a pedido, porque é vazamento: quem escreve essas palavras
    é a mesma pessoa que define o tema. O projeto mede com e sem elas.
    """
    partes = [registro.get("ementa") or ""]
    if usar_ementa_detalhada:
        partes.append(registro.get("ementa_detalhada") or "")
    if usar_keywords:
        partes.append(registro.get("keywords") or "")
    return normalizar(" ".join(partes))


def matriz_de_rotulos(registros: list[dict], temas: list[str]) -> np.ndarray:
    indice = {t: j for j, t in enumerate(temas)}
    y = np.zeros((len(registros), len(temas)), dtype=bool)
    for i, r in enumerate(registros):
        for t in r.get("temas") or []:
            j = indice.get(t)
            if j is not None:
                y[i, j] = True
    return y


@dataclass
class SempreOsFrequentes:
    """Dá os temas mais comuns do treino, sem olhar o texto.

    `k` vem da média de temas por proposição. Prever mais do que isso aumentaria a
    revocação de graça.
    """

    k: int | None = None
    frequentes: np.ndarray | None = field(default=None, init=False)
    n_rotulos: int = field(default=0, init=False)

    def ajustar(self, textos: list[str], y: np.ndarray) -> SempreOsFrequentes:
        y = np.asarray(y)
        self.n_rotulos = y.shape[1]
        k = self.k if self.k is not None else max(1, int(round(y.sum(axis=1).mean())))
        self.frequentes = np.argsort(-y.sum(axis=0))[:k]
        return self

    def escores(self, textos: list[str]) -> np.ndarray:
        s = np.zeros((len(textos), self.n_rotulos))
        s[:, self.frequentes] = 1.0
        return s

    def prever(self, textos: list[str]) -> np.ndarray:
        return self.escores(textos) >= 0.5


@dataclass
class PorPalavraChave:
    """Se o nome do tema aparece na ementa, o tema entra. Não aprende nada."""

    temas: list[str] = field(default_factory=list)
    termos: list[list[str]] = field(default_factory=list, init=False)

    def ajustar(self, textos: list[str], y: np.ndarray) -> PorPalavraChave:
        self.termos = []
        for t in self.temas:
            palavras = [p for p in normalizar(t).split() if p not in VAZIAS and len(p) > 3]
            self.termos.append(palavras)
        return self

    def escores(self, textos: list[str]) -> np.ndarray:
        s = np.zeros((len(textos), len(self.temas)))
        for i, texto in enumerate(textos):
            for j, palavras in enumerate(self.termos):
                if palavras and any(p in texto for p in palavras):
                    s[i, j] = 1.0
        return s

    def prever(self, textos: list[str]) -> np.ndarray:
        return self.escores(textos) >= 0.5


@dataclass
class TfidfLinear:
    """TF-IDF com uma regressão logística por tema, cada um contra o resto.

    `class_weight="balanced"` é necessário: sem ele os temas raros nunca disparam
    e o macro-F1 desaba, enquanto o micro-F1 continua bonito.
    """

    min_df: int = 3
    max_features: int = 60_000
    ngramas: tuple[int, int] = (1, 2)
    regularizacao: float = 1.0
    vetorizador: Any = field(default=None, init=False)
    modelos: list = field(default_factory=list, init=False)
    n_rotulos: int = field(default=0, init=False)

    def ajustar(self, textos: list[str], y: np.ndarray) -> TfidfLinear:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression

        y = np.asarray(y)
        self.n_rotulos = y.shape[1]
        self.vetorizador = TfidfVectorizer(
            min_df=self.min_df,
            max_features=self.max_features,
            ngram_range=self.ngramas,
            stop_words=sorted(VAZIAS),
            sublinear_tf=True,
        )
        try:
            x = self.vetorizador.fit_transform(textos)
        except ValueError as exc:
            # A mensagem da biblioteca ("empty vocabulary") não diz o que fazer.
            raise VocabularioVazio(
                f"nenhum termo sobreviveu ao vetorizador em {len(textos)} "
                f"documentos com min_df={self.min_df}. Ou o corpus é pequeno "
                f"demais para esse min_df, ou a normalização esvaziou o texto"
            ) from exc
        self.modelos = []
        for j in range(self.n_rotulos):
            alvo = y[:, j].astype(int)
            if alvo.sum() < 2 or alvo.sum() == len(alvo):
                # Com um exemplo só, o modelo dispararia em qualquer coisa
                # parecida com ele. Melhor ficar com escore zero.
                self.modelos.append(None)
                continue
            self.modelos.append(
                LogisticRegression(
                    C=self.regularizacao,
                    max_iter=2000,
                    class_weight="balanced",
                ).fit(x, alvo)
            )
        return self

    def escores(self, textos: list[str]) -> np.ndarray:
        if self.vetorizador is None:
            raise RuntimeError("ajustar antes de prever")
        x = self.vetorizador.transform(textos)
        s = np.zeros((len(textos), self.n_rotulos))
        for j, m in enumerate(self.modelos):
            if m is not None:
                s[:, j] = m.predict_proba(x)[:, 1]
        return s

    def prever(self, textos: list[str], limiares: np.ndarray | float = 0.5) -> np.ndarray:
        return self.escores(textos) >= limiares

    def termos_que_pesam(self, rotulo: int, quantos: int = 12) -> dict:
        """Os termos de maior e menor peso para um tema.

        São os coeficientes do próprio classificador, e não uma aproximação.
        """
        m = self.modelos[rotulo] if rotulo < len(self.modelos) else None
        if m is None or self.vetorizador is None:
            return {"a_favor": [], "contra": []}
        nomes = np.asarray(self.vetorizador.get_feature_names_out())
        coef = m.coef_[0]
        ordem = np.argsort(coef)
        return {
            "a_favor": [
                {"termo": str(nomes[i]), "peso": float(coef[i])} for i in ordem[::-1][:quantos]
            ],
            "contra": [{"termo": str(nomes[i]), "peso": float(coef[i])} for i in ordem[:quantos]],
        }
