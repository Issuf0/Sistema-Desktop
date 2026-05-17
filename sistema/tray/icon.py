"""Ícone na bandeja do sistema.

Acessos rápidos para o utilizador clicar em vez de escrever:
  • Abrir pasta Documentos / Downloads / etc.
  • Tirar screenshot
  • Sair

A barra de tarefas continua a funcionar em paralelo com o REPL — útil
para deixar o sistema "residente" e disparar ações com o rato.
"""

from __future__ import annotations

import threading
from pathlib import Path

# pystray pode falhar de várias formas no Linux:
#   - ImportError se o pacote não está instalado;
#   - ValueError se o backend (AppIndicator3/AyatanaAppIndicator3) não está
#     disponível no sistema (comum em Fedora/Wayland sem libappindicator);
#   - outras OSError/RuntimeError em ambientes sem display.
# Capturamos amplamente para que o sistema continue utilizável sem tray.
try:
    from PIL import Image, ImageDraw
    import pystray
    from pystray import Menu, MenuItem

    _DISPONIVEL = True
except Exception:  # noqa: BLE001 — falha de import/backend = tray indisponível
    _DISPONIVEL = False

from ..core.config import PASTAS_PADRAO
from ..core.orchestrator import Orchestrator


def tray_disponivel() -> bool:
    return _DISPONIVEL


def _gerar_icone() -> "Image.Image":
    """Cria um ícone simples 64×64 — círculo ciano com um 'S' branco."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    desenhador = ImageDraw.Draw(img)
    desenhador.ellipse((2, 2, 62, 62), fill=(20, 160, 200, 255))
    # Letra 'S' centrada (sem fonte externa — usa a padrão do PIL).
    desenhador.text((22, 16), "S", fill=(255, 255, 255, 255))
    return img


class TrayIcon:
    """Ícone na bandeja que dispara ações via orchestrator."""

    def __init__(self, orchestrator: Orchestrator) -> None:
        if not _DISPONIVEL:
            raise RuntimeError(
                "Tray indisponível — instala pystray e Pillow (ver requirements.txt)"
            )
        self.orchestrator = orchestrator
        self._icon: pystray.Icon | None = None
        self._thread: threading.Thread | None = None

    # ----------------------------------------------------------- vida

    def iniciar(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._correr_bloqueante, daemon=True)
        self._thread.start()

    def parar(self) -> None:
        if self._icon is not None:
            self._icon.stop()

    def _correr_bloqueante(self) -> None:
        menu = self._construir_menu()
        self._icon = pystray.Icon(
            name="sistema_desktop",
            icon=_gerar_icone(),
            title="Sistema Desktop Inteligente",
            menu=menu,
        )
        self._icon.run()

    # ----------------------------------------------------------- menu

    def _construir_menu(self) -> "Menu":
        pastas = [
            ("Documentos", "documentos"),
            ("Transferências", "transferencias"),
            ("Imagens", "imagens"),
            ("Música", "musica"),
            ("Vídeos", "videos"),
            ("Ambiente de trabalho", "desktop"),
        ]
        # Só mostra entradas para pastas que de facto existem.
        items_pastas = [
            MenuItem(
                titulo,
                self._abrir(alias),
            )
            for titulo, alias in pastas
            if alias in PASTAS_PADRAO and Path(PASTAS_PADRAO[alias]).exists()
        ]

        return Menu(
            MenuItem("Abrir pasta", Menu(*items_pastas)),
            MenuItem("Captura de ecrã", self._captura),
            MenuItem("Pesquisar no Google…", self._pesquisar_clipboard),
            Menu.SEPARATOR,
            MenuItem("Sair", self._sair),
        )

    # ----------------------------------------------------------- handlers

    def _abrir(self, alias: str):
        def _h(_icon, _item):
            self.orchestrator.processar(f"abrir pasta {alias}")
        return _h

    def _captura(self, _icon, _item):
        self.orchestrator.processar("tirar um screenshot")

    def _pesquisar_clipboard(self, _icon, _item):
        # Lê o clipboard via xclip/wl-paste se disponível.
        import shutil
        import subprocess

        clip = ""
        for cmd in (["wl-paste"], ["xclip", "-selection", "clipboard", "-o"]):
            if shutil.which(cmd[0]):
                try:
                    clip = subprocess.check_output(cmd, text=True, timeout=2).strip()
                    break
                except subprocess.SubprocessError:
                    continue
        if clip:
            self.orchestrator.processar(f"pesquisar no google {clip}")

    def _sair(self, icon, _item):
        icon.stop()
