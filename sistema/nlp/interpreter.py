"""Interpretador NLP — converte texto livre em Comando estruturado.

Algoritmo:
  1. Normaliza a frase (minúsculas, sem acentos).
  2. Pontua cada intenção registada em PADROES (verbos + expressões).
  3. Aplica padrões aprendidos do utilizador (mecanismo de "aprendizagem
     contínua"): se uma frase semelhante já foi corrigida antes, prefere
     essa intenção.
  4. Extrai entidades com :mod:`entities`.
  5. Devolve um :class:`Comando` com intent, entidades, frase original e
     pontuação de confiança.

O interpretador é determinístico — toda a "IA" é simbólica. Mas o módulo
:mod:`learning` permite-lhe melhorar com o uso real do utilizador.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .entities import Entidades, extrair_entidades, normalizar
from .intents import PADROES, Intent

if TYPE_CHECKING:
    from .learning import Learning


@dataclass
class Comando:
    """Resultado estruturado da interpretação de uma frase."""

    intent: Intent
    entidades: Entidades
    frase_original: str
    frase_normalizada: str
    confianca: float = 0.0
    alternativas: list[tuple[Intent, float]] = field(default_factory=list)

    @property
    def reconhecido(self) -> bool:
        return self.intent != Intent.DESCONHECIDA


class Interpreter:
    """Interpretador principal — stateless quanto à frase, mas consulta Learning."""

    def __init__(self, learning: "Learning | None" = None) -> None:
        self.learning = learning

    def interpretar(self, texto: str) -> Comando:
        if not texto or not texto.strip():
            return Comando(
                intent=Intent.DESCONHECIDA,
                entidades=Entidades(),
                frase_original=texto,
                frase_normalizada="",
            )

        texto_norm = normalizar(texto)
        pontuacoes = self._pontuar_intents(texto_norm)

        # Aprendizagem contínua: se o utilizador já corrigiu uma frase parecida,
        # somamos um bónus à intenção correta. O bónus é alto o suficiente para
        # ultrapassar pontuações fracas, mas não para anular um match forte
        # (impede que uma correção isolada distorça o sistema).
        if self.learning is not None:
            bonus = self.learning.bonus_para(texto_norm)
            for intent_aprendido, peso in bonus.items():
                pontuacoes[intent_aprendido] = pontuacoes.get(intent_aprendido, 0) + peso

        if not pontuacoes:
            intent = Intent.DESCONHECIDA
            confianca = 0.0
            alternativas: list[tuple[Intent, float]] = []
        else:
            ordenadas = sorted(pontuacoes.items(), key=lambda kv: kv[1], reverse=True)
            intent, melhor = ordenadas[0]
            total = sum(pontuacoes.values()) or 1.0
            confianca = melhor / total
            alternativas = [(i, p / total) for i, p in ordenadas[1:4]]

        entidades = extrair_entidades(texto)

        # Heurística de desambiguação tardia: se a intenção é ABRIR_PASTA mas
        # o alvo tem extensão de mídia, promove para REPRODUZIR_MEDIA.
        intent = self._refinar_intent(intent, entidades, texto_norm)

        return Comando(
            intent=intent,
            entidades=entidades,
            frase_original=texto,
            frase_normalizada=texto_norm,
            confianca=confianca,
            alternativas=alternativas,
        )

    # ------------------------------------------------------------------ helpers

    def _pontuar_intents(self, texto_norm: str) -> dict[Intent, float]:
        pontuacoes: dict[Intent, float] = {}
        for padrao in PADROES:
            score = 0.0
            for verbo in padrao.verbos:
                if re.search(rf"\b{re.escape(verbo)}\b", texto_norm):
                    score += 1.0
            for expr in padrao.expressoes:
                if expr in texto_norm:
                    score += 1.5  # expressões compostas valem mais que verbos isolados
            if score > 0:
                score += padrao.prioridade * 0.05
                pontuacoes[padrao.intent] = pontuacoes.get(padrao.intent, 0) + score
        return pontuacoes

    def _refinar_intent(
        self, intent: Intent, entidades: Entidades, texto_norm: str
    ) -> Intent:
        # 1) "abrir filme X" → reproduzir mesmo se "abrir" pesou mais.
        gatilhos_media = ("filme", "video", "serie", "musica", "som", "audio", "cancao", "canção")
        if intent in {Intent.ABRIR_FICHEIRO, Intent.ABRIR_PASTA, Intent.INICIAR_APP}:
            if any(g in texto_norm for g in gatilhos_media) or entidades.ficheiros:
                return Intent.REPRODUZIR_MEDIA

        # 2) "abre [aplicação conhecida]" → INICIAR_APP em vez de ABRIR_PASTA.
        if intent == Intent.ABRIR_PASTA and entidades.aplicacoes and not entidades.pastas:
            return Intent.INICIAR_APP

        # 3) "abrir pasta X" explícito mantém-se como ABRIR_PASTA.
        if "pasta" in texto_norm and intent == Intent.INICIAR_APP and entidades.pastas:
            return Intent.ABRIR_PASTA

        return intent
