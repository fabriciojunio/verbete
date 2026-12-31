"""O projeto inteiro em sete comandos.

verbete carregar      baixa os arquivos da Câmara que mudaram
verbete transformar   monta a base e roda os testes de dados
verbete treinar       treina, mede e guarda o modelo
verbete monitorar     compara um ano com o que treinou o modelo
verbete painel        gera os números do painel
verbete classificar   indica os temas de uma ementa
verbete servir        sobe a API
"""

from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

from verbete.adaptadores.arquivos import CONJUNTOS, Bronze, CargaRecusada, Origem
from verbete.adaptadores.base import Base, BaseAusente
from verbete.adaptadores.modelo_em_disco import ModeloInvalido

BRONZE = Path("dados/bronze")
ARQUIVO_DA_BASE = Path("dados/verbete.duckdb")
MODELO = Path("modelo")
PRIMEIRO_ANO = 2019


def _anos(texto: str) -> range:
    """Aceita "2024" ou "2019-2026"."""
    partes = texto.split("-")
    try:
        de, ate = int(partes[0]), int(partes[-1])
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"período inválido: {texto!r}") from exc
    if len(partes) > 2 or de > ate:
        raise argparse.ArgumentTypeError(f"período inválido: {texto!r}")
    return range(de, ate + 1)


def carregar(args) -> int:
    bronze = Bronze(args.bronze)
    bronze.baixar_varios(Origem(c, a) for c in CONJUNTOS for a in args.anos)
    alterados = bronze.alterados()
    if alterados:
        print(f"conteúdo diferente do manifesto: {', '.join(alterados)}", file=sys.stderr)
        return 1
    return 0


def transformar(args) -> int:
    projeto = Path(__file__).resolve().parents[2] / "transformacao"
    args.base.parent.mkdir(parents=True, exist_ok=True)
    # Processo separado: dentro deste, o dbt deixaria a base aberta para escrita e
    # nenhuma leitura seguinte conseguiria abrir o arquivo.
    return subprocess.run(
        [
            sys.executable,
            "-c",
            "from dbt.cli.main import cli; cli()",
            "build",
            "--project-dir",
            str(projeto),
            "--profiles-dir",
            str(projeto),
            "--vars",
            json.dumps({"bronze": args.bronze.resolve().as_posix()}),
        ],
        env={**os.environ, "VERBETE_BASE": str(args.base.resolve())},
        check=False,
    ).returncode


def treinar(args) -> int:
    from verbete import __version__
    from verbete.adaptadores.modelo_em_disco import ModeloPronto, salvar
    from verbete.aplicacao.treino import Divisao, comparar

    base = Base(args.base)
    temas = base.temas()
    d = Divisao.por_ano(
        base.corpus(range(PRIMEIRO_ANO, args.teste + 1)), args.teste - 1, args.teste
    )
    r = comparar(d, temas, args.rodadas)
    medida = r["metricas"]["tfidf_linear"]["intervalo"]
    ficha = {
        "versao": f"{__version__}+{args.teste}",
        "treinado_em": date.today().isoformat(),
        "divisao": {**d.tamanhos(), "ano_de_teste": args.teste},
        "teste": medida,
        "ganho_sobre_palavra_chave": r["ganho_sobre_palavra_chave"],
    }
    salvar(ModeloPronto.de(r["modelo"], temas, r["limiares"], ficha), args.modelo)
    f1 = medida["micro_f1"]
    print(
        f"F1 {f1['valor']:.3f} ({f1['de']:.3f} a {f1['ate']:.3f}) em {len(d.teste)} proposições de {args.teste}"
    )
    print(f"modelo em {args.modelo}")
    return 0


def monitorar(args) -> int:
    """Sai com código 2 no alerta, para a rotina agendada poder avisar."""
    from verbete.adaptadores.modelo_em_disco import carregar as abrir
    from verbete.aplicacao.monitoramento import comparar_periodos, precisa_de_atencao

    modelo, base = abrir(args.modelo), Base(args.base)
    teste = modelo.ficha["divisao"]["ano_de_teste"]
    relatorio = comparar_periodos(modelo, base.corpus([teste - 1]), base.corpus([args.ano]))
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    return 2 if precisa_de_atencao(relatorio) else 0


def painel(args) -> int:
    from verbete.aplicacao.painel import gravar, montar

    destino = gravar(montar(Base(args.base), args.resultados), args.saida)
    print(f"{destino}: {destino.stat().st_size / 1024:.0f} KB")
    return 0


def classificar(args) -> int:
    from verbete.adaptadores.modelo_em_disco import carregar as abrir
    from verbete.aplicacao.classificador import normalizar

    modelo = abrir(args.modelo)
    texto = normalizar(args.ementa)
    escores, aceitos = modelo.decidir([texto])
    escolhidos = [j for j in escores[0].argsort()[::-1] if aceitos[0][j]]
    if not escolhidos:
        print("nenhum tema passou do limiar: melhor revisão humana")
        return 0
    for j in escolhidos:
        motivos = ", ".join(m["termo"] for m in modelo.explicar(texto, int(j), 3))
        print(f"{escores[0][j]:.2f}  {modelo.temas[j]}  ({motivos})")
    return 0


def servir(args) -> int:
    import uvicorn

    os.environ.setdefault("VERBETE_MODELO", str(args.modelo))
    uvicorn.run(
        "verbete.interface.api:app_do_ambiente",
        factory=True,
        host=args.endereco,
        port=args.porta,
        server_header=False,
        access_log=False,
        # Ligado, que é o padrão, o servidor troca o endereço do cliente pelo que
        # vier no X-Forwarded-For, e o limite de pedidos deixa de valer.
        proxy_headers=False,
    )
    return 0


def _argumentos() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="verbete", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    comandos = ap.add_subparsers(dest="comando", required=True)

    def novo(funcao, *opcoes):
        p = comandos.add_parser(funcao.__name__)
        p.set_defaults(funcao=funcao)
        for nome, extras in opcoes:
            p.add_argument(nome, **extras)

    base = ("--base", {"type": Path, "default": ARQUIVO_DA_BASE})
    bronze = ("--bronze", {"type": Path, "default": BRONZE})
    modelo = ("--modelo", {"type": Path, "default": MODELO})
    novo(
        carregar,
        bronze,
        ("--anos", {"type": _anos, "default": range(PRIMEIRO_ANO, date.today().year + 1)}),
    )
    novo(transformar, base, bronze)
    novo(
        treinar,
        base,
        modelo,
        ("--teste", {"type": int, "default": date.today().year - 1}),
        ("--rodadas", {"type": int, "default": 1000}),
    )
    novo(monitorar, base, modelo, ("--ano", {"type": int, "default": date.today().year}))
    novo(
        painel,
        base,
        ("--resultados", {"type": Path, "default": Path("resultados/base_completa.json")}),
        ("--saida", {"type": Path, "default": Path("painel/dados.json")}),
    )
    novo(classificar, modelo, ("ementa", {}))
    novo(
        servir,
        modelo,
        ("--endereco", {"default": "127.0.0.1"}),
        ("--porta", {"type": int, "default": 8000}),
    )
    return ap


def main(argumentos: list[str] | None = None) -> int:
    for saida in (sys.stdout, sys.stderr):
        # O terminal do Windows ainda usa outra codificação e quebra o acento.
        if isinstance(saida, io.TextIOWrapper):
            saida.reconfigure(encoding="utf-8")
    args = _argumentos().parse_args(argumentos)
    try:
        return args.funcao(args)
    except (BaseAusente, CargaRecusada, ModeloInvalido, ValueError) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
