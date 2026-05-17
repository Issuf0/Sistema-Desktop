"""Reprodução de ficheiros multimédia.

Estratégia:
  1. Se o alvo é um caminho concreto, abrimos com xdg-open.
  2. Se é um nome ("Inception"), procuramos no sistema e abrimos o primeiro
     resultado com extensão de vídeo/áudio.
  3. Se não há nada, devolvemos um diagnóstico claro.
"""

from __future__ import annotations

from pathlib import Path

from ...core.config import EXTENSOES_AUDIO, EXTENSOES_VIDEO
from . import file_ops


def reproduzir(termo: str, raizes: list[Path] | None = None) -> tuple[bool, str, Path | None]:
    """Tenta reproduzir o média designado pelo termo.

    Devolve (sucesso, mensagem, caminho_aberto).
    """
    candidato = Path(termo).expanduser()
    if candidato.exists() and candidato.is_file():
        ok, msg = file_ops.abrir_caminho(candidato.resolve())
        return ok, msg, candidato.resolve()

    resultados = file_ops.procurar(termo, raizes=raizes)
    multimedia = [
        p for p in resultados
        if p.suffix.lower() in EXTENSOES_VIDEO | EXTENSOES_AUDIO
    ]
    if not multimedia:
        if resultados:
            return False, (
                f"Encontrei {len(resultados)} item(s) com '{termo}' mas nenhum é "
                "ficheiro de vídeo/áudio. Especifica o caminho ou abre como ficheiro."
            ), None
        return False, f"Não encontrei nenhum ficheiro multimédia para '{termo}'", None

    alvo = multimedia[0]
    ok, msg = file_ops.abrir_caminho(alvo)
    if len(multimedia) > 1:
        msg += f" (escolhido 1 de {len(multimedia)} resultados)"
    return ok, msg, alvo
