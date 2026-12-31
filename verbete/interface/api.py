"""API de classificação: recebe a ementa e devolve temas, com explicação.

Ela só lê o modelo que está em disco. Não grava texto, não registra conteúdo em
log e não acessa a rede.

Subir localmente:
    verbete servir
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from verbete.adaptadores.modelo_em_disco import ModeloPronto, carregar
from verbete.aplicacao.classificador import normalizar
from verbete.interface.protecao import (
    CabecalhosERegistro,
    LimiteDePedidos,
    LimiteDeTamanho,
)

Ementa = Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=5000)]


@dataclass(frozen=True)
class Configuracao:
    pasta_do_modelo: Path = Path("modelo")
    por_minuto: int = 60
    tamanho_maximo: int = 256 * 1024
    mostrar_documentacao: bool = False

    @classmethod
    def do_ambiente(cls) -> Configuracao:
        return cls(
            pasta_do_modelo=Path(os.environ.get("VERBETE_MODELO", "modelo")),
            por_minuto=int(os.environ.get("VERBETE_PEDIDOS_POR_MINUTO", "60")),
            mostrar_documentacao=os.environ.get("VERBETE_DOCS", "") == "1",
        )


class Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ementas: list[Ementa] = Field(min_length=1, max_length=20)


class Motivo(BaseModel):
    termo: str
    contribuicao: float


class TemaPrevisto(BaseModel):
    tema: str
    probabilidade: float
    motivos: list[Motivo]


class Classificacao(BaseModel):
    temas: list[TemaPrevisto]
    responde: bool = Field(
        description="Falso quando nenhum tema passou do limiar: melhor revisão humana."
    )


class Resposta(BaseModel):
    versao_do_modelo: str
    resultados: list[Classificacao]


def _classificar(modelo: ModeloPronto, ementas: list[str]) -> list[Classificacao]:
    textos = [normalizar(e) for e in ementas]
    saida = []
    escores, aceitos = modelo.decidir(textos)
    for texto, linha, aceito in zip(textos, escores, aceitos, strict=True):
        passaram = [j for j in linha.argsort()[::-1] if aceito[j]]
        saida.append(
            Classificacao(
                temas=[
                    TemaPrevisto(
                        tema=modelo.temas[j],
                        probabilidade=round(float(linha[j]), 4),
                        motivos=[Motivo(**m) for m in modelo.explicar(texto, int(j))],
                    )
                    for j in passaram
                ],
                responde=bool(passaram),
            )
        )
    return saida


def criar_app(modelo: ModeloPronto, configuracao: Configuracao | None = None) -> FastAPI:
    cfg = configuracao or Configuracao()
    versao = str(modelo.ficha.get("versao", "sem versão"))
    app = FastAPI(
        title="Verbete",
        version=versao,
        docs_url="/docs" if cfg.mostrar_documentacao else None,
        redoc_url=None,
        openapi_url="/openapi.json" if cfg.mostrar_documentacao else None,
    )
    app.add_middleware(LimiteDeTamanho, maximo=cfg.tamanho_maximo)
    app.add_middleware(LimiteDePedidos, por_minuto=cfg.por_minuto)
    app.add_middleware(CabecalhosERegistro)

    @app.exception_handler(RequestValidationError)
    async def entrada_invalida(_: Request, exc: RequestValidationError) -> JSONResponse:
        # A resposta padrão devolve o valor recebido. Aqui volta só onde está o
        # erro, para o texto do usuário não aparecer em log de quem chamou.
        campos = [
            {"campo": ".".join(str(p) for p in e["loc"][1:]) or "corpo", "problema": e["type"]}
            for e in exc.errors()[:20]
        ]
        return JSONResponse({"erro": "entrada inválida", "campos": campos}, 422)

    @app.exception_handler(Exception)
    async def falha(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse({"erro": "falha interna"}, 500)

    @app.get("/health")
    def vivo() -> dict:
        return {"estado": "ok"}

    @app.get("/ready")
    def pronto() -> dict:
        return {"estado": "ok", "temas": len(modelo.temas)}

    @app.get("/v1/temas")
    def temas() -> dict:
        return {"temas": modelo.temas}

    @app.get("/v1/modelo")
    def ficha() -> dict:
        return {"versao": versao, "ficha": modelo.ficha}

    @app.post("/v1/classificar")
    def classificar(pedido: Pedido) -> Resposta:
        return Resposta(
            versao_do_modelo=versao, resultados=_classificar(modelo, pedido.ementas)
        )

    return app


def app_do_ambiente() -> FastAPI:
    cfg = Configuracao.do_ambiente()
    return criar_app(carregar(cfg.pasta_do_modelo), cfg)
