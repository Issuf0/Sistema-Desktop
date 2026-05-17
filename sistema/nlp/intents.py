"""Definição das intenções suportadas e padrões linguísticos associados.

Cada intenção tem uma lista de verbos/expressões-gatilho em português.
O interpretador usa esta tabela para tokenizar e identificar a ação principal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Intent(str, Enum):
    ABRIR_PASTA = "abrir_pasta"
    ABRIR_FICHEIRO = "abrir_ficheiro"
    REPRODUZIR_MEDIA = "reproduzir_media"
    INICIAR_APP = "iniciar_app"
    FECHAR_APP = "fechar_app"
    LISTAR_DIRETORIO = "listar_diretorio"
    PROCURAR_FICHEIRO = "procurar_ficheiro"
    CRIAR_PASTA = "criar_pasta"
    ELIMINAR = "eliminar"
    AJUSTAR_VOLUME = "ajustar_volume"
    CAPTURA_ECRA = "captura_ecra"
    PESQUISAR_WEB = "pesquisar_web"
    DESCONHECIDA = "desconhecida"


@dataclass
class PadraoIntent:
    """Verbos e expressões que identificam uma intenção."""

    intent: Intent
    verbos: list[str] = field(default_factory=list)
    # Padrões compostos verificados sobre a frase completa (já normalizada).
    expressoes: list[str] = field(default_factory=list)
    # Quanto maior, mais prioritária — usada para desempate.
    prioridade: int = 0


# As palavras devem estar já em minúsculas e sem acentos (a normalização
# acontece no interpretador antes da comparação).
PADROES: list[PadraoIntent] = [
    PadraoIntent(
        Intent.REPRODUZIR_MEDIA,
        verbos=["reproduzir", "reproduz", "tocar", "toca", "play", "ouvir", "ouve", "ver"],
        expressoes=[
            "pôr a tocar", "por a tocar", "dar play", "colocar a tocar",
            "ver o filme", "ver o video", "ver o vídeo", "ver a serie", "ver a série",
        ],
        prioridade=20,
    ),
    PadraoIntent(
        Intent.CAPTURA_ECRA,
        verbos=["capturar", "captura", "fotografar", "screenshot", "printar", "print"],
        expressoes=["tirar print", "tirar uma foto do ecra", "captura de ecra", "captura de ecrã"],
        prioridade=18,
    ),
    PadraoIntent(
        Intent.AJUSTAR_VOLUME,
        verbos=[
            "subir", "sobe", "baixar", "baixa", "aumentar", "aumenta",
            "diminuir", "diminui", "silenciar", "silencia", "mute",
        ],
        expressoes=["pôr no mudo", "por no mudo", "tirar o som"],
        prioridade=15,
    ),
    PadraoIntent(
        Intent.PESQUISAR_WEB,
        verbos=["pesquisar", "pesquisa", "googlar", "procurar na web", "buscar na web"],
        expressoes=["pesquisar no google", "procurar no google", "buscar no google"],
        prioridade=14,
    ),
    PadraoIntent(
        Intent.PROCURAR_FICHEIRO,
        verbos=["procurar", "procura", "encontrar", "encontra", "buscar", "busca", "localizar"],
        expressoes=["onde esta", "onde está"],
        prioridade=13,
    ),
    PadraoIntent(
        Intent.CRIAR_PASTA,
        verbos=["criar", "cria"],
        expressoes=["nova pasta", "novo diretorio", "novo diretório"],
        prioridade=12,
    ),
    PadraoIntent(
        Intent.ELIMINAR,
        verbos=["eliminar", "elimina", "apagar", "apaga", "remover", "remove", "deletar", "deleta"],
        prioridade=11,
    ),
    PadraoIntent(
        Intent.LISTAR_DIRETORIO,
        verbos=["listar", "lista", "mostrar", "mostra", "ver"],
        expressoes=["o que tem em", "conteudo de", "conteúdo de"],
        prioridade=8,
    ),
    PadraoIntent(
        Intent.FECHAR_APP,
        verbos=["fechar", "fecha", "encerrar", "encerra", "terminar", "termina", "matar"],
        expressoes=["sair de"],
        prioridade=10,
    ),
    PadraoIntent(
        Intent.INICIAR_APP,
        verbos=["iniciar", "inicia", "lançar", "lanca", "executar", "executa", "correr",
                "arrancar", "arranca", "começar", "comeca"],
        expressoes=["abrir aplicação", "abrir aplicacao", "abrir programa"],
        prioridade=7,
    ),
    PadraoIntent(
        Intent.ABRIR_PASTA,
        verbos=["abrir", "abre", "navegar", "navega", "ir para", "ir a"],
        expressoes=["abrir pasta", "abrir directoria", "abrir diretoria", "abrir diretorio",
                    "abrir diretório", "ir para a pasta"],
        prioridade=5,
    ),
    PadraoIntent(
        Intent.ABRIR_FICHEIRO,
        verbos=["abrir", "abre"],
        expressoes=["abrir ficheiro", "abrir arquivo", "abrir documento"],
        prioridade=4,
    ),
]
