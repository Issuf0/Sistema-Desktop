"""Operações de sistema — volume, captura de ecrã, navegação web."""

from __future__ import annotations

import shutil
import subprocess
import urllib.parse


def ajustar_volume(direcao: str, quantidade: int | None = None) -> tuple[bool, str]:
    """direcao ∈ {'subir', 'baixar', 'mute'}; quantidade em pontos percentuais."""
    pactl = shutil.which("pactl")
    if not pactl:
        return False, "pactl não disponível — não posso ajustar o volume"

    qtd = quantidade if quantidade is not None else 5

    try:
        if direcao == "mute":
            subprocess.run([pactl, "set-sink-mute", "@DEFAULT_SINK@", "toggle"], check=True)
            return True, "Som comutado (mute toggle)"
        sinal = "+" if direcao == "subir" else "-"
        subprocess.run(
            [pactl, "set-sink-volume", "@DEFAULT_SINK@", f"{sinal}{qtd}%"],
            check=True,
        )
        return True, f"Volume {direcao} em {qtd}%"
    except subprocess.CalledProcessError as exc:
        return False, f"Falha ao ajustar volume: {exc}"


def capturar_ecra() -> tuple[bool, str]:
    for cmd in ("gnome-screenshot", "spectacle", "flameshot"):
        exe = shutil.which(cmd)
        if exe:
            try:
                subprocess.Popen(
                    [exe] if cmd != "flameshot" else [exe, "gui"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                return True, f"A capturar ecrã com {cmd}"
            except OSError as exc:
                return False, f"Falha a executar {cmd}: {exc}"
    return False, "Nenhuma ferramenta de captura de ecrã encontrada"


def pesquisar_web(termo: str) -> tuple[bool, str]:
    if not termo:
        return False, "Pesquisa sem termo — nada a fazer"
    url = f"https://www.google.com/search?q={urllib.parse.quote_plus(termo)}"
    try:
        subprocess.Popen(
            ["xdg-open", url],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return True, f"A pesquisar no Google: {termo}"
    except FileNotFoundError:
        return False, "xdg-open não está disponível"
