"""Operações sobre o sistema de ficheiros.

Estas funções usam o XDG (xdg-open) para abrir, e operações Python nativas
para listar/criar/eliminar.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from ...core.config import (
    LIMITE_RESULTADOS_BUSCA,
    PASTAS_PADRAO,
    PROFUNDIDADE_MAX_BUSCA,
)


def resolver_pasta(alias_ou_caminho: str) -> Path | None:
    """Traduz 'documentos', '~/x', '/etc' em Path absoluto."""
    if not alias_ou_caminho:
        return None
    alias = alias_ou_caminho.strip().lower()
    if alias in PASTAS_PADRAO:
        return PASTAS_PADRAO[alias]
    p = Path(alias_ou_caminho).expanduser()
    if p.exists():
        return p.resolve()
    return None


def abrir_caminho(caminho: Path) -> tuple[bool, str]:
    """Abre caminho no gestor de ficheiros / aplicação predefinida via xdg-open."""
    if not caminho.exists():
        return False, f"Caminho não existe: {caminho}"
    try:
        subprocess.Popen(
            ["xdg-open", str(caminho)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return True, f"A abrir {caminho}"
    except FileNotFoundError:
        return False, "xdg-open não está disponível neste sistema"


def listar_diretorio(caminho: Path, max_items: int = 50) -> tuple[bool, str, list[str]]:
    if not caminho.exists():
        return False, f"Pasta não existe: {caminho}", []
    if not caminho.is_dir():
        return False, f"Não é uma pasta: {caminho}", []
    try:
        items = sorted(os.listdir(caminho))
    except PermissionError:
        return False, f"Sem permissão para ler {caminho}", []
    return True, f"{len(items)} itens em {caminho}", items[:max_items]


def criar_pasta(caminho: Path) -> tuple[bool, str]:
    try:
        caminho.mkdir(parents=True, exist_ok=False)
        return True, f"Pasta criada: {caminho}"
    except FileExistsError:
        return False, f"Já existe: {caminho}"
    except PermissionError:
        return False, f"Sem permissão para criar {caminho}"


def eliminar(caminho: Path, recursivo: bool = False) -> tuple[bool, str]:
    if not caminho.exists():
        return False, f"Não existe: {caminho}"
    try:
        if caminho.is_dir():
            if recursivo:
                shutil.rmtree(caminho)
            else:
                caminho.rmdir()
        else:
            caminho.unlink()
        return True, f"Eliminado: {caminho}"
    except OSError as exc:
        return False, f"Falha ao eliminar {caminho}: {exc}"


def procurar(
    termo: str,
    raizes: list[Path] | None = None,
    profundidade_max: int = PROFUNDIDADE_MAX_BUSCA,
    limite: int = LIMITE_RESULTADOS_BUSCA,
) -> list[Path]:
    """Busca insensível a caixa por nomes que contenham o termo.

    A busca é feita em Python para evitar dependências externas e funcionar
    em qualquer Linux. Aceita várias raízes para alargar o âmbito.
    """
    termo_lower = termo.lower()
    raizes = raizes or [Path.home()]
    encontrados: list[Path] = []

    for raiz in raizes:
        if not raiz.exists():
            continue
        raiz_resolvida = raiz.resolve()
        raiz_depth = len(raiz_resolvida.parts)
        for dirpath, dirnames, filenames in os.walk(raiz_resolvida, followlinks=False):
            current_depth = len(Path(dirpath).parts) - raiz_depth
            if current_depth > profundidade_max:
                dirnames.clear()
                continue
            # Ignora pastas ocultas e ambientes virtuais comuns para acelerar.
            dirnames[:] = [
                d for d in dirnames
                if not d.startswith(".") and d not in {"node_modules", "__pycache__", "venv", ".venv"}
            ]
            for nome in filenames + dirnames:
                if termo_lower in nome.lower():
                    encontrados.append(Path(dirpath) / nome)
                    if len(encontrados) >= limite:
                        return encontrados
    return encontrados