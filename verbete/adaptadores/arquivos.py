"""Baixa os arquivos anuais da Câmara, só quando eles mudaram.

A API de proposições devolve uma por vez, e foi por isso que a primeira versão
do projeto parou em 1.500 por ano. A Câmara também publica o ano inteiro em um
arquivo CSV, refeito toda madrugada. Aqui a carga usa esse arquivo.

Três cuidados:

    não baixar à toa    o servidor informa um ETag. Se ele é o mesmo da última
                        carga, o arquivo não mudou e nada é transferido
    não deixar metade   o conteúdo vai para um arquivo temporário e só troca de
                        nome depois de completo. Queda no meio não estraga a
                        versão anterior
    deixar rastro       tamanho, SHA-256, ETag e hora ficam no manifesto, que
                        responde "de qual arquivo saiu este número?"
"""

from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

BASE = "https://dadosabertos.camara.leg.br/arquivos"
CONJUNTOS = (
    "proposicoes",
    "proposicoesTemas",
    "proposicoesAutores",
    "votacoes",
    "votacoesVotos",
    "votacoesOrientacoes",
)
PRIMEIRO_ANO = 1934
TAMANHO_MAXIMO = 500 * 1024 * 1024
PEDACO = 1024 * 1024


class CargaRecusada(RuntimeError):
    """O arquivo não pode entrar na base: veio vazio, grande demais ou trocado."""


@dataclass(frozen=True)
class Origem:
    """Um arquivo do portal: qual conjunto e de qual ano."""

    conjunto: str
    ano: int

    def __post_init__(self) -> None:
        # Os dois campos viram caminho no disco e endereço na rede. Validar aqui
        # impede que "../" ou outro domínio cheguem até lá.
        if self.conjunto not in CONJUNTOS:
            raise ValueError(f"conjunto desconhecido: {self.conjunto!r}")
        if not PRIMEIRO_ANO <= self.ano <= 2100:
            raise ValueError(f"ano fora do intervalo: {self.ano}")

    @property
    def nome(self) -> str:
        return f"{self.conjunto}-{self.ano}.csv"

    @property
    def url(self) -> str:
        return f"{BASE}/{self.conjunto}/csv/{self.nome}"


@dataclass(frozen=True)
class Recibo:
    """O que ficou registrado sobre um arquivo baixado."""

    nome: str
    url: str
    bytes: int
    sha256: str
    etag: str
    modificado_em: str
    baixado_em: str


def _abrir(pedido: urllib.request.Request, tempo_limite: int):
    return urllib.request.urlopen(pedido, timeout=tempo_limite)


class Bronze:
    """A camada bruta: o arquivo como veio, mais o manifesto."""

    def __init__(
        self,
        pasta: Path,
        abrir: Callable = _abrir,
        tempo_limite: int = 120,
    ) -> None:
        self.pasta = Path(pasta)
        self.abrir = abrir
        self.tempo_limite = tempo_limite

    @property
    def caminho_do_manifesto(self) -> Path:
        return self.pasta / "manifesto.json"

    def manifesto(self) -> dict[str, dict]:
        if not self.caminho_do_manifesto.exists():
            return {}
        return json.loads(self.caminho_do_manifesto.read_text(encoding="utf-8"))

    def baixar(self, origem: Origem) -> tuple[Recibo, bool]:
        """Devolve o recibo e se houve transferência de fato."""
        anterior = self.manifesto().get(origem.nome)
        destino = self.pasta / origem.nome
        cabecalhos = {"Accept": "text/csv"}
        if anterior and destino.exists():
            cabecalhos["If-None-Match"] = anterior["etag"]
        pedido = urllib.request.Request(origem.url, headers=cabecalhos)
        try:
            resposta = self.abrir(pedido, self.tempo_limite)
        except urllib.error.HTTPError as exc:
            if exc.code == 304 and anterior:
                return Recibo(**anterior), False
            raise
        with resposta:
            recibo = self._gravar(origem, resposta)
        self._registrar(recibo)
        return recibo, True

    def baixar_varios(
        self, origens: Iterable[Origem], avisar: Callable[[str], None] = print
    ) -> list[Recibo]:
        recibos = []
        for origem in origens:
            recibo, novo = self.baixar(origem)
            estado = "baixado" if novo else "sem mudança"
            avisar(f"{recibo.nome}: {estado}, {recibo.bytes / 1e6:.1f} MB")
            recibos.append(recibo)
        return recibos

    def _gravar(self, origem: Origem, resposta) -> Recibo:
        self.pasta.mkdir(parents=True, exist_ok=True)
        destino = self.pasta / origem.nome
        parcial = destino.with_suffix(".parcial")
        resumo = hashlib.sha256()
        total = 0
        try:
            with parcial.open("wb") as saida:
                while pedaco := resposta.read(PEDACO):
                    total += len(pedaco)
                    if total > TAMANHO_MAXIMO:
                        raise CargaRecusada(f"{origem.nome} passou do limite")
                    resumo.update(pedaco)
                    saida.write(pedaco)
            self._conferir(origem, parcial, total, resposta)
            os.replace(parcial, destino)
        finally:
            parcial.unlink(missing_ok=True)
        return Recibo(
            nome=origem.nome,
            url=origem.url,
            bytes=total,
            sha256=resumo.hexdigest(),
            etag=resposta.headers.get("ETag", ""),
            modificado_em=resposta.headers.get("Last-Modified", ""),
            baixado_em=datetime.now(UTC).isoformat(timespec="seconds"),
        )

    @staticmethod
    def _conferir(origem: Origem, arquivo: Path, total: int, resposta) -> None:
        anunciado = resposta.headers.get("Content-Length")
        if anunciado is not None and int(anunciado) != total:
            raise CargaRecusada(
                f"{origem.nome}: anunciou {anunciado} bytes e vieram {total}"
            )
        with arquivo.open("rb") as f:
            inicio = f.read(200).removeprefix(b"\xef\xbb\xbf")
        # Página de erro com código 200 é comum em portal público. O cabeçalho
        # do CSV sempre começa por aspas; HTML começa por "<".
        if not inicio.startswith(b'"'):
            raise CargaRecusada(f"{origem.nome} não parece um CSV da Câmara")

    def _registrar(self, recibo: Recibo) -> None:
        manifesto = self.manifesto()
        manifesto[recibo.nome] = asdict(recibo)
        texto = json.dumps(manifesto, ensure_ascii=False, indent=2, sort_keys=True)
        self.caminho_do_manifesto.write_text(texto + "\n", encoding="utf-8")

    def alterados(self) -> list[str]:
        """Arquivos cujo conteúdo não bate mais com o SHA-256 do manifesto."""
        divergentes = []
        for nome, recibo in self.manifesto().items():
            arquivo = self.pasta / nome
            if not arquivo.exists() or _sha256(arquivo) != recibo["sha256"]:
                divergentes.append(nome)
        return divergentes


def _sha256(arquivo: Path) -> str:
    resumo = hashlib.sha256()
    with arquivo.open("rb") as f:
        while pedaco := f.read(PEDACO):
            resumo.update(pedaco)
    return resumo.hexdigest()
