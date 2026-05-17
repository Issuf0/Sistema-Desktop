"""Módulo de aprendizagem contínua — armazena correções e similaridades.

Quando o utilizador corrige uma interpretação, guardamos o par
(frase_normalizada → intenção_correta). Em frases futuras, comparamos a
similaridade léxica e somamos um bónus à intenção aprendida.

A persistência usa um JSON simples; é suficiente para um sistema desktop
single-user e não requer dependências adicionais.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

from ..core.config import LEARNING_DB
from .intents import Intent


@dataclass
class Correcao:
    frase_norm: str
    intent: str
    contagem: int = 1

    def to_dict(self) -> dict:
        return {"frase_norm": self.frase_norm, "intent": self.intent, "contagem": self.contagem}


@dataclass
class Learning:
    caminho: Path = field(default_factory=lambda: LEARNING_DB)
    correcoes: list[Correcao] = field(default_factory=list)
    # Limiar mínimo de similaridade para considerar duas frases equivalentes.
    limiar_similaridade: float = 0.72

    def __post_init__(self) -> None:
        self.carregar()

    # ----------------------------------------------------------- persistência

    def carregar(self) -> None:
        if not self.caminho.exists():
            self.correcoes = []
            return
        try:
            dados = json.loads(self.caminho.read_text(encoding="utf-8"))
            self.correcoes = [Correcao(**c) for c in dados.get("correcoes", [])]
        except (json.JSONDecodeError, TypeError, KeyError):
            # ficheiro corrompido — começa do zero, sem perder dados úteis
            self.correcoes = []

    def gravar(self) -> None:
        payload = {"correcoes": [c.to_dict() for c in self.correcoes]}
        self.caminho.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # --------------------------------------------------------------- ensino

    def registar_correcao(self, frase_norm: str, intent: Intent) -> None:
        """Regista que a frase X deve mapear para a intenção Y.

        Se a frase já existe (similaridade alta), apenas incrementamos o
        contador — frases repetidas tornam o aprendizado mais forte.
        """
        for c in self.correcoes:
            if c.intent == intent.value and self._similar(c.frase_norm, frase_norm):
                c.contagem += 1
                self.gravar()
                return
        self.correcoes.append(Correcao(frase_norm=frase_norm, intent=intent.value))
        self.gravar()

    # --------------------------------------------------------------- consulta

    def bonus_para(self, frase_norm: str) -> dict[Intent, float]:
        """Devolve um dicionário {intent: bónus} com base em frases aprendidas.

        O bónus cresce com a similaridade e com a contagem de reforços, mas
        é limitado para não sobrescrever interpretações claras.
        """
        bonus: dict[Intent, float] = {}
        for c in self.correcoes:
            sim = SequenceMatcher(None, c.frase_norm, frase_norm).ratio()
            if sim < self.limiar_similaridade:
                continue
            try:
                intent = Intent(c.intent)
            except ValueError:
                continue
            # Fórmula: similaridade ponderada × log-like da contagem.
            peso = sim * (1.0 + min(c.contagem, 10) * 0.15)
            bonus[intent] = max(bonus.get(intent, 0.0), peso)
        return bonus

    def _similar(self, a: str, b: str) -> bool:
        return SequenceMatcher(None, a, b).ratio() >= 0.85

    # --------------------------------------------------------------- diagnóstico

    def estatisticas(self) -> dict:
        return {
            "total_correcoes": len(self.correcoes),
            "reforcos_totais": sum(c.contagem for c in self.correcoes),
            "por_intent": {
                intent.value: sum(c.contagem for c in self.correcoes if c.intent == intent.value)
                for intent in Intent
            },
        }
