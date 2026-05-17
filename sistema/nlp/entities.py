"""Extração de entidades — pastas, ficheiros, aplicações, alvos de mídia.

A entidade é o "complemento" do comando: a coisa sobre a qual a ação age.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

try:
    from unidecode import unidecode
except ImportError:
    # Fallback usando apenas stdlib: NFD + remoção de combining marks.
    import unicodedata

    def unidecode(text: str) -> str:
        return "".join(
            c for c in unicodedata.normalize("NFD", text)
            if unicodedata.category(c) != "Mn"
        )

from ..core.config import (
    APLICACOES,
    EXTENSOES_AUDIO,
    EXTENSOES_DOC,
    EXTENSOES_IMAGEM,
    EXTENSOES_VIDEO,
    PASTAS_PADRAO,
)


@dataclass
class Entidades:
    """Conjunto de entidades extraídas de uma frase."""

    pastas: list[str] = field(default_factory=list)
    ficheiros: list[str] = field(default_factory=list)
    aplicacoes: list[str] = field(default_factory=list)
    alvos_genericos: list[str] = field(default_factory=list)
    caminhos: list[Path] = field(default_factory=list)
    url: str | None = None
    quantidade: int | None = None  # para "subir volume 20%", por ex.

    def primeiro_alvo(self) -> str | None:
        for grupo in (self.ficheiros, self.aplicacoes, self.alvos_genericos, self.pastas):
            if grupo:
                return grupo[0]
        return None


def normalizar(texto: str) -> str:
    """Minúsculas + sem acentos + espaços colapsados.

    Mantemos a versão normalizada para comparação; a frase original é
    preservada noutro lado para extração de nomes próprios (ex: 'Inception').
    """
    return re.sub(r"\s+", " ", unidecode(texto).lower()).strip()


# Stop-words a remover quando extraímos o "alvo" de uma frase.
_STOPWORDS = {
    "a", "o", "as", "os", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das",
    "no", "na", "nos", "nas", "em", "para", "por", "com", "sem", "e", "ou",
    "que", "se", "me", "te", "lhe", "nos", "vos", "lhes", "este", "esta", "isto",
    "esse", "essa", "isso", "aquele", "aquela", "aquilo",
    "ficheiro", "arquivo", "pasta", "diretorio", "directoria", "diretoria",
    "aplicacao", "programa", "app", "filme", "video", "musica", "som", "audio",
    "favor", "por", "pf", "obrigado", "obrigada",
}


def extrair_entre_aspas(texto: str) -> list[str]:
    """Captura segmentos entre aspas simples/duplas/tipograficas."""
    return re.findall(r"[\"'“”‘’«»]([^\"'“”‘’«»]+)[\"'“”‘’«»]", texto)


def extrair_url(texto: str) -> str | None:
    m = re.search(r"https?://\S+", texto)
    return m.group(0) if m else None


def extrair_quantidade(texto_norm: str) -> int | None:
    """Extrai um número (inteiro) — ex: 'subir volume em 20'."""
    m = re.search(r"\b(\d{1,3})\b", texto_norm)
    return int(m.group(1)) if m else None


def detectar_pastas_padrao(texto_norm: str) -> list[str]:
    """Verifica se a frase menciona uma pasta-alias conhecida."""
    encontradas = []
    for alias in sorted(PASTAS_PADRAO.keys(), key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", texto_norm):
            encontradas.append(alias)
    return encontradas


def detectar_aplicacoes(texto_norm: str) -> list[str]:
    """Procura nomes de aplicações conhecidas na frase."""
    encontradas = []
    for nome in sorted(APLICACOES.keys(), key=len, reverse=True):
        if re.search(rf"\b{re.escape(nome)}\b", texto_norm):
            encontradas.append(nome)
    return encontradas


def detectar_caminhos(texto: str) -> list[Path]:
    """Captura caminhos absolutos/relativos explícitos (com ~ ou /)."""
    caminhos = []
    for token in re.findall(r"(?:~|/)[\w\-./ ]*[\w\-./]", texto):
        try:
            p = Path(token.strip()).expanduser()
            caminhos.append(p)
        except OSError:
            continue
    return caminhos


def detectar_extensao_media(token: str) -> str | None:
    """Retorna 'video', 'audio', 'imagem' ou 'documento' conforme extensão."""
    suf = Path(token).suffix.lower()
    if suf in EXTENSOES_VIDEO:
        return "video"
    if suf in EXTENSOES_AUDIO:
        return "audio"
    if suf in EXTENSOES_IMAGEM:
        return "imagem"
    if suf in EXTENSOES_DOC:
        return "documento"
    return None


def extrair_alvo_apos(texto_norm: str, conectores: tuple[str, ...]) -> str | None:
    """Captura o que vier depois de qualquer um dos conectores.

    Ex: extrair_alvo_apos("abre a pasta documentos", ("pasta",)) → "documentos"
    """
    for c in conectores:
        m = re.search(rf"\b{re.escape(c)}\s+(.+)$", texto_norm)
        if m:
            return _limpar_alvo(m.group(1))
    return None


def _limpar_alvo(texto: str) -> str:
    """Remove stop-words finais/iniciais e pontuação."""
    palavras = re.findall(r"[\wÀ-ÿ-]+", texto)
    # Aparar stop-words só nas pontas, preservando o miolo.
    inicio = 0
    fim = len(palavras)
    while inicio < fim and palavras[inicio] in _STOPWORDS:
        inicio += 1
    while fim > inicio and palavras[fim - 1] in _STOPWORDS:
        fim -= 1
    return " ".join(palavras[inicio:fim]).strip()


def extrair_entidades(texto_original: str) -> Entidades:
    """Pipeline completo de extração de entidades para uma frase."""
    texto_norm = normalizar(texto_original)
    ent = Entidades()

    # 1. Strings entre aspas têm a máxima prioridade como "alvo nomeado".
    aspas = extrair_entre_aspas(texto_original)
    ent.alvos_genericos.extend(aspas)
    for a in aspas:
        tipo = detectar_extensao_media(a)
        if tipo in {"video", "audio", "imagem", "documento"}:
            ent.ficheiros.append(a)

    # 2. URLs.
    ent.url = extrair_url(texto_original)

    # 3. Pastas conhecidas e aplicações conhecidas.
    ent.pastas = detectar_pastas_padrao(texto_norm)
    ent.aplicacoes = detectar_aplicacoes(texto_norm)

    # 4. Caminhos explícitos no sistema de ficheiros.
    ent.caminhos = detectar_caminhos(texto_original)

    # 5. Quantidade numérica.
    ent.quantidade = extrair_quantidade(texto_norm)

    # 6. Alvos genéricos extraídos por conectores comuns (depois de
    #    "chamado/a", "filme", "ficheiro", etc.) — só se ainda não temos nada.
    if not ent.alvos_genericos:
        candidato = extrair_alvo_apos(
            texto_norm,
            ("chamado", "chamada", "chamados", "chamadas",
             "filme", "video", "musica", "som", "audio",
             "ficheiro", "arquivo", "documento", "programa", "aplicacao", "app"),
        )
        if candidato:
            ent.alvos_genericos.append(candidato)

    return ent
