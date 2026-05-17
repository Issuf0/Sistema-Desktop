"""Configuração central — caminhos, diretórios padrão e mapeamentos."""

from __future__ import annotations

import os
from pathlib import Path

HOME = Path.home()
APP_DIR = Path(os.environ.get("SISTEMA_DESKTOP_DIR", HOME / ".sistema_desktop"))
APP_DIR.mkdir(parents=True, exist_ok=True)

DATA_DIR = APP_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

LEARNING_DB = DATA_DIR / "learning.json"
LOG_FILE = DATA_DIR / "sistema.log"
HISTORY_FILE = DATA_DIR / "history.txt"

# Pastas comuns reconhecidas por alias em linguagem natural.
# Os valores são resolvidos com xdg-user-dir quando disponível.
PASTAS_PADRAO: dict[str, Path] = {
    "documentos": HOME / "Documents",
    "documents": HOME / "Documents",
    "transferencias": HOME / "Downloads",
    "downloads": HOME / "Downloads",
    "descargas": HOME / "Downloads",
    "imagens": HOME / "Pictures",
    "pictures": HOME / "Pictures",
    "fotos": HOME / "Pictures",
    "musica": HOME / "Music",
    "música": HOME / "Music",
    "music": HOME / "Music",
    "videos": HOME / "Videos",
    "vídeos": HOME / "Videos",
    "ambiente de trabalho": HOME / "Desktop",
    "secretaria": HOME / "Desktop",
    "secretária": HOME / "Desktop",
    "desktop": HOME / "Desktop",
    "casa": HOME,
    "home": HOME,
    "pessoal": HOME,
}

# Mapeamentos de nomes humanos → comandos executáveis no Linux.
# Adicionar entradas aqui torna a aplicação reconhecível por nome amigável.
APLICACOES: dict[str, list[str]] = {
    "navegador": ["firefox", "google-chrome", "chromium", "brave-browser"],
    "browser": ["firefox", "google-chrome", "chromium", "brave-browser"],
    "firefox": ["firefox"],
    "chrome": ["google-chrome", "chromium"],
    "terminal": ["gnome-terminal", "konsole", "xterm", "kitty", "alacritty"],
    "consola": ["gnome-terminal", "konsole", "xterm"],
    "editor": ["code", "gedit", "kate", "subl"],
    "vscode": ["code"],
    "code": ["code"],
    "calculadora": ["gnome-calculator", "kcalc", "qalculate-gtk"],
    "calendario": ["gnome-calendar"],
    "calendário": ["gnome-calendar"],
    "calendar": ["gnome-calendar"],
    "ficheiros": ["nautilus", "dolphin", "thunar", "pcmanfm"],
    "arquivos": ["nautilus", "dolphin", "thunar", "pcmanfm"],
    "explorador": ["nautilus", "dolphin", "thunar"],
    "musica_app": ["rhythmbox", "spotify", "audacious"],
    "spotify": ["spotify"],
    "vlc": ["vlc"],
    "leitor de video": ["vlc", "mpv", "totem"],
    "leitor de vídeo": ["vlc", "mpv", "totem"],
    "leitor multimedia": ["vlc", "mpv", "totem"],
    "captura de ecra": ["gnome-screenshot", "spectacle", "flameshot"],
    "captura de ecrã": ["gnome-screenshot", "spectacle", "flameshot"],
    "screenshot": ["gnome-screenshot", "spectacle", "flameshot"],
}

# Extensões reconhecidas como multimédia (vídeo/áudio).
EXTENSOES_VIDEO = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv", ".m4v"}
EXTENSOES_AUDIO = {".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac", ".wma"}
EXTENSOES_IMAGEM = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg"}
EXTENSOES_DOC = {".pdf", ".doc", ".docx", ".odt", ".txt", ".md", ".rtf"}

# Limite de profundidade para buscas no sistema de ficheiros.
PROFUNDIDADE_MAX_BUSCA = 6
LIMITE_RESULTADOS_BUSCA = 50
