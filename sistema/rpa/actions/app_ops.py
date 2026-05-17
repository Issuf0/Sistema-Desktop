"""Iniciar e fechar aplicações."""

from __future__ import annotations

import shutil
import subprocess

from ...core.config import APLICACOES


def resolver_executavel(alias_ou_nome: str) -> str | None:
    """Encontra um executável real no PATH a partir de um nome amigável."""
    if not alias_ou_nome:
        return None
    alias = alias_ou_nome.strip().lower()

    candidatos = APLICACOES.get(alias, [alias_ou_nome])
    for cand in candidatos:
        if shutil.which(cand):
            return cand
    return None


def iniciar_aplicacao(nome: str, args: list[str] | None = None) -> tuple[bool, str]:
    exe = resolver_executavel(nome)
    if not exe:
        return False, f"Não encontrei a aplicação '{nome}' no sistema"
    cmd = [exe] + (args or [])
    try:
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return True, f"A iniciar {exe}"
    except OSError as exc:
        return False, f"Falha ao iniciar {exe}: {exc}"


def fechar_aplicacao(nome: str) -> tuple[bool, str]:
    exe = resolver_executavel(nome) or nome
    pkill = shutil.which("pkill")
    if not pkill:
        return False, "pkill não disponível no sistema"
    try:
        # -f tenta encontrar pela linha de comando completa
        rc = subprocess.run([pkill, "-f", exe], check=False).returncode
    except OSError as exc:
        return False, f"Falha ao terminar {exe}: {exc}"
    if rc == 0:
        return True, f"Aplicação {exe} terminada"
    return False, f"Nenhum processo {exe} encontrado"
