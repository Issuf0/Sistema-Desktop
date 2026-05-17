#!/usr/bin/env python3
"""Ponto de entrada — inicia REPL (CLI) e, opcionalmente, ícone na tray.

Uso:
  python main.py                  # CLI + tray (se disponível)
  python main.py --sem-tray       # só CLI
  python main.py --comando "..."  # executa uma única instrução e sai
"""

from __future__ import annotations

import argparse
import sys

from sistema.cli.repl import REPL
from sistema.core.orchestrator import Orchestrator
from sistema.tray.icon import TrayIcon, tray_disponivel


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sistema Desktop Inteligente — RPA + IA",
    )
    parser.add_argument(
        "--sem-tray",
        action="store_true",
        help="Não iniciar o ícone na bandeja do sistema",
    )
    parser.add_argument(
        "--comando",
        "-c",
        type=str,
        default=None,
        help="Executar uma única instrução e sair",
    )
    args = parser.parse_args(argv)

    orquestrador = Orchestrator()

    # Modo "one-shot": útil para automação ou testes a partir do shell.
    if args.comando:
        resposta = orquestrador.processar(args.comando)
        marca = "OK" if resposta.resultado.sucesso else "FALHA"
        print(f"[{marca}] intent={resposta.comando.intent.value} "
              f"confianca={resposta.comando.confianca:.0%}")
        print(resposta.resultado.mensagem)
        return 0 if resposta.resultado.sucesso else 1

    tray: TrayIcon | None = None
    if not args.sem_tray and tray_disponivel():
        try:
            tray = TrayIcon(orquestrador)
            tray.iniciar()
        except Exception as exc:  # noqa: BLE001
            print(f"(aviso: não foi possível iniciar o tray: {exc})", file=sys.stderr)
            tray = None

    repl = REPL(orquestrador)
    try:
        repl.correr()
    finally:
        if tray is not None:
            tray.parar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
