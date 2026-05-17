"""Orquestrador — fluxo único: texto → interpretação → execução → feedback.

Esta classe é o "core" do sistema. Tudo o que é fronteira (CLI, tray,
hipotética GUI futura) deve usar esta API e nada mais.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..nlp.interpreter import Comando, Interpreter
from ..nlp.intents import Intent
from ..nlp.learning import Learning
from ..rpa.executor import Executor, Resultado


@dataclass
class RespostaSistema:
    """Combina o que foi compreendido com o que foi feito."""

    comando: Comando
    resultado: Resultado


class Orchestrator:
    def __init__(self) -> None:
        self.learning = Learning()
        self.interpreter = Interpreter(learning=self.learning)
        self.executor = Executor()

    def processar(self, texto: str) -> RespostaSistema:
        comando = self.interpreter.interpretar(texto)
        resultado = self.executor.executar(comando)
        return RespostaSistema(comando=comando, resultado=resultado)

    def ensinar(self, texto: str, intent_correta: Intent) -> None:
        """Regista uma correção para alimentar a aprendizagem contínua."""
        comando = self.interpreter.interpretar(texto)
        self.learning.registar_correcao(comando.frase_normalizada, intent_correta)

    def estatisticas_aprendizagem(self) -> dict:
        return self.learning.estatisticas()
