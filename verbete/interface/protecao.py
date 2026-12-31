"""Proteções da API que valem antes de qualquer rota.

Escrito como ASGI puro porque o limite de tamanho precisa agir enquanto o corpo
chega. Um middleware que recebe a requisição pronta já teria guardado tudo na
memória, e o ataque teria funcionado.
"""

from __future__ import annotations

import contextlib
import json
import logging
import time
import uuid
from collections import OrderedDict
from collections.abc import Callable

registro = logging.getLogger("verbete.api")

CABECALHOS = (
    (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'"),
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"cache-control", b"no-store"),
    (b"strict-transport-security", b"max-age=31536000"),
)


class CorpoGrandeDemais(Exception):
    pass


async def responder(send, status: int, mensagem: str, extras: tuple = ()) -> None:
    corpo = json.dumps({"erro": mensagem}, ensure_ascii=False).encode()
    cabecalhos = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(corpo)).encode()),
        *extras,
    ]
    await send({"type": "http.response.start", "status": status, "headers": cabecalhos})
    await send({"type": "http.response.body", "body": corpo})


class CabecalhosERegistro:
    """Cabeçalhos de segurança e uma linha de log por pedido, sem o conteúdo."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        inicio, id_pedido, visto = time.perf_counter(), uuid.uuid4().hex, {"status": 500}

        async def enviar(mensagem):
            if mensagem["type"] == "http.response.start":
                visto["status"] = mensagem["status"]
                mensagem["headers"] = [
                    *(h for h in mensagem.get("headers", []) if h[0].lower() != b"server"),
                    *CABECALHOS,
                    (b"x-request-id", id_pedido.encode()),
                ]
            await send(mensagem)

        try:
            await self.app(scope, receive, enviar)
        finally:
            registro.info(
                json.dumps(
                    {
                        "id": id_pedido,
                        "metodo": scope["method"],
                        # Caminho vem de fora. O JSON já escapa quebra de linha,
                        # e o corte impede linha de log gigante.
                        "caminho": scope["path"][:200],
                        "status": visto["status"],
                        "ms": round((time.perf_counter() - inicio) * 1000, 1),
                    },
                    ensure_ascii=False,
                )
            )


class LimiteDeTamanho:
    def __init__(self, app, maximo: int) -> None:
        self.app, self.maximo = app, maximo

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        anunciado = dict(scope["headers"]).get(b"content-length", b"0")
        if not anunciado.isdigit():
            return await responder(send, 400, "tamanho do corpo inválido")
        if int(anunciado) > self.maximo:
            return await responder(send, 413, "corpo grande demais")
        recebido, estourou, comecou = 0, False, False

        async def receber():
            nonlocal recebido, estourou
            mensagem = await receive()
            recebido += len(mensagem.get("body", b""))
            if recebido > self.maximo:
                estourou = True
                raise CorpoGrandeDemais
            return mensagem

        async def enviar(mensagem):
            nonlocal comecou
            # O framework captura o erro de leitura e responde 400 por conta
            # própria. Essa resposta é trocada pela 413, que diz o motivo.
            if estourou and not comecou:
                return
            comecou = True
            await send(mensagem)

        with contextlib.suppress(CorpoGrandeDemais):
            await self.app(scope, receber, enviar)
        if estourou and not comecou:
            await responder(send, 413, "corpo grande demais")


class LimiteDePedidos:
    """Balde de fichas por endereço de origem.

    O número de endereços guardados tem teto: sem ele, um ataque com muitos
    endereços encheria a memória do próprio limitador. Fica o endereço da
    conexão, e não o X-Forwarded-For, que qualquer cliente escreve como quiser.
    """

    LIVRES = ("/health", "/ready")

    def __init__(
        self,
        app,
        por_minuto: int,
        enderecos: int = 10_000,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self.app, self.por_minuto = app, por_minuto
        self.enderecos, self.relogio = enderecos, relogio
        self.baldes: OrderedDict[str, tuple[float, float]] = OrderedDict()

    def _permitir(self, endereco: str) -> bool:
        agora = self.relogio()
        fichas, antes = self.baldes.pop(endereco, (float(self.por_minuto), agora))
        fichas = min(self.por_minuto, fichas + (agora - antes) * self.por_minuto / 60)
        passou = fichas >= 1
        self.baldes[endereco] = (fichas - passou, agora)
        while len(self.baldes) > self.enderecos:
            self.baldes.popitem(last=False)
        return passou

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http" or scope["path"] in self.LIVRES:
            return await self.app(scope, receive, send)
        endereco = (scope.get("client") or ("desconhecido",))[0]
        if self._permitir(endereco):
            return await self.app(scope, receive, send)
        await responder(send, 429, "muitos pedidos, tente em um minuto", ((b"retry-after", b"60"),))
