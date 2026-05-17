"""REPL — leitura interativa de comandos em linguagem natural.

Usa `rich` para output formatado e `prompt_toolkit` para edição/histórico.
Degradado gracioso para input() / print() se as dependências não estiverem
disponíveis (o sistema continua útil mesmo num ambiente mínimo).
"""

from __future__ import annotations

from typing import Callable

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table

    _HAS_RICH = True
except ImportError:
    _HAS_RICH = False

try:
    from prompt_toolkit import PromptSession
    from prompt_toolkit.history import FileHistory

    _HAS_PTK = True
except ImportError:
    _HAS_PTK = False

from ..core.config import HISTORY_FILE
from ..core.orchestrator import Orchestrator, RespostaSistema
from ..nlp.intents import Intent

COMANDOS_META = {
    "/sair": "encerrar o programa",
    "/ajuda": "mostrar esta ajuda",
    "/exemplos": "mostrar frases de exemplo",
    "/aprender": "/aprender <intent> — corrigir a interpretação do último comando",
    "/intents": "listar todas as intenções suportadas",
    "/stats": "estatísticas do módulo de aprendizagem",
}

EXEMPLOS = [
    "abre a pasta Documentos",
    "reproduz o filme Inception",
    "abre o firefox",
    "lista o conteúdo de ~/Downloads",
    "procura o ficheiro relatorio.pdf nos Documentos",
    "cria uma nova pasta chamada projeto2026 nos Documentos",
    "tira um screenshot",
    "sobe o volume em 10",
    "pesquisa no google receita de bolo de chocolate",
    "fecha o spotify",
]


class REPL:
    def __init__(self, orchestrator: Orchestrator | None = None) -> None:
        self.orchestrator = orchestrator or Orchestrator()
        self.console = Console() if _HAS_RICH else None
        self.session: PromptSession | None = None
        if _HAS_PTK:
            self.session = PromptSession(history=FileHistory(str(HISTORY_FILE)))
        self._ultima_resposta: RespostaSistema | None = None
        self._on_event: Callable[[str], None] | None = None  # hook opcional p/ tray

    def registar_observador(self, callback: Callable[[str], None]) -> None:
        """Permite que o tray (ou outra UI) receba notificações de eventos."""
        self._on_event = callback

    # ----------------------------------------------------------- loop

    def correr(self) -> None:
        self._cabecalho()
        while True:
            try:
                linha = self._ler("» ")
            except (EOFError, KeyboardInterrupt):
                self._imprimir("\n[bold]Até à próxima![/bold]")
                return
            linha = linha.strip()
            if not linha:
                continue
            if linha.startswith("/"):
                if self._executar_meta(linha):
                    return
                continue
            self._processar(linha)

    # ----------------------------------------------------------- entrada

    def _ler(self, prompt: str) -> str:
        if self.session is not None:
            return self.session.prompt(prompt)
        return input(prompt)

    # ----------------------------------------------------------- meta

    def _executar_meta(self, linha: str) -> bool:
        """Devolve True se o programa deve sair."""
        partes = linha.split(maxsplit=1)
        comando = partes[0].lower()
        argumento = partes[1] if len(partes) > 1 else ""

        if comando == "/sair":
            self._imprimir("[bold]Até à próxima![/bold]")
            return True
        if comando == "/ajuda":
            self._mostrar_ajuda()
        elif comando == "/exemplos":
            self._mostrar_exemplos()
        elif comando == "/intents":
            self._mostrar_intents()
        elif comando == "/stats":
            self._mostrar_stats()
        elif comando == "/aprender":
            self._aprender(argumento)
        else:
            self._imprimir(f"[yellow]Comando desconhecido:[/yellow] {comando}")
        return False

    def _mostrar_ajuda(self) -> None:
        if not _HAS_RICH:
            for k, v in COMANDOS_META.items():
                print(f"  {k:<12} — {v}")
            return
        tabela = Table(title="Comandos do REPL", show_header=True, header_style="bold cyan")
        tabela.add_column("Comando")
        tabela.add_column("Descrição")
        for k, v in COMANDOS_META.items():
            tabela.add_row(k, v)
        self.console.print(tabela)

    def _mostrar_exemplos(self) -> None:
        self._imprimir("[bold cyan]Exemplos[/bold cyan] (escreve qualquer frase em linguagem natural):")
        for ex in EXEMPLOS:
            self._imprimir(f"  • {ex}")

    def _mostrar_intents(self) -> None:
        self._imprimir("[bold cyan]Intenções suportadas[/bold cyan]:")
        for i in Intent:
            if i == Intent.DESCONHECIDA:
                continue
            self._imprimir(f"  • {i.value}")

    def _mostrar_stats(self) -> None:
        stats = self.orchestrator.estatisticas_aprendizagem()
        self._imprimir(f"[bold cyan]Aprendizagem[/bold cyan]: {stats['total_correcoes']} correções, "
                       f"{stats['reforcos_totais']} reforços totais.")
        por_intent = {k: v for k, v in stats["por_intent"].items() if v > 0}
        if por_intent:
            self._imprimir("Reforços por intent:")
            for intent, n in sorted(por_intent.items(), key=lambda kv: kv[1], reverse=True):
                self._imprimir(f"  • {intent}: {n}")

    def _aprender(self, argumento: str) -> None:
        if not self._ultima_resposta:
            self._imprimir("[yellow]Ainda não há comando para corrigir.[/yellow]")
            return
        if not argumento:
            self._imprimir(
                "[yellow]Uso:[/yellow] /aprender <intent>   (ex: /aprender reproduzir_media)\n"
                "Lista de intents disponíveis com /intents"
            )
            return
        try:
            intent = Intent(argumento.strip().lower())
        except ValueError:
            self._imprimir(f"[red]Intent inválida:[/red] {argumento}")
            return
        self.orchestrator.ensinar(self._ultima_resposta.comando.frase_original, intent)
        self._imprimir(
            f"[green]✓[/green] Aprendido: «{self._ultima_resposta.comando.frase_original}» → {intent.value}"
        )

    # ----------------------------------------------------------- processamento

    def _processar(self, frase: str) -> None:
        resposta = self.orchestrator.processar(frase)
        self._ultima_resposta = resposta
        self._renderizar(resposta)
        if self._on_event:
            self._on_event(resposta.resultado.mensagem)

    def _renderizar(self, r: RespostaSistema) -> None:
        ent = r.comando.entidades
        intent_str = r.comando.intent.value
        if not _HAS_RICH:
            print(f"  ↳ intent: {intent_str} (confiança {r.comando.confianca:.0%})")
            if ent.pastas:
                print(f"  ↳ pastas: {ent.pastas}")
            if ent.aplicacoes:
                print(f"  ↳ apps:   {ent.aplicacoes}")
            if ent.alvos_genericos:
                print(f"  ↳ alvos:  {ent.alvos_genericos}")
            marca = "✓" if r.resultado.sucesso else "✗"
            print(f"  {marca} {r.resultado.mensagem}")
            if r.resultado.detalhes.get("items"):
                for item in r.resultado.detalhes["items"][:20]:
                    print(f"     - {item}")
            return

        cor_intent = "green" if r.comando.reconhecido else "red"
        legenda = (
            f"[{cor_intent}]{intent_str}[/{cor_intent}]"
            f"  ·  confiança [bold]{r.comando.confianca:.0%}[/bold]"
        )
        ent_linhas = []
        if ent.pastas:
            ent_linhas.append(f"  • pastas: {', '.join(ent.pastas)}")
        if ent.aplicacoes:
            ent_linhas.append(f"  • aplicações: {', '.join(ent.aplicacoes)}")
        if ent.ficheiros:
            ent_linhas.append(f"  • ficheiros: {', '.join(ent.ficheiros)}")
        if ent.alvos_genericos:
            ent_linhas.append(f"  • alvos: {', '.join(ent.alvos_genericos)}")
        if ent.caminhos:
            ent_linhas.append(f"  • caminhos: {', '.join(str(p) for p in ent.caminhos)}")
        if ent.quantidade is not None:
            ent_linhas.append(f"  • quantidade: {ent.quantidade}")
        corpo = legenda + ("\n" + "\n".join(ent_linhas) if ent_linhas else "")

        self.console.print(Panel(corpo, title="Interpretação", border_style=cor_intent))

        marca = "[green]✓[/green]" if r.resultado.sucesso else "[red]✗[/red]"
        self.console.print(f"  {marca} {r.resultado.mensagem}")

        items = r.resultado.detalhes.get("items")
        if items:
            for item in items[:20]:
                self.console.print(f"     [dim]· {item}[/dim]")
        resultados = r.resultado.detalhes.get("resultados")
        if resultados:
            for p in resultados[:10]:
                self.console.print(f"     [dim]· {p}[/dim]")
            if len(resultados) > 10:
                self.console.print(f"     [dim]... +{len(resultados) - 10} restantes[/dim]")

    # ----------------------------------------------------------- output

    def _cabecalho(self) -> None:
        if not _HAS_RICH:
            print("Sistema Desktop Inteligente — RPA + IA")
            print("Escreve uma instrução em linguagem natural. /ajuda para opções.")
            return
        self.console.print(
            Panel.fit(
                "[bold]Sistema Desktop Inteligente[/bold] — [cyan]RPA + IA[/cyan]\n"
                "Escreve uma instrução em linguagem natural.\n"
                "[dim]/ajuda · /exemplos · /intents · /stats · /sair[/dim]",
                border_style="cyan",
            )
        )

    def _imprimir(self, msg: str) -> None:
        if _HAS_RICH:
            self.console.print(msg)
        else:
            # Remove tags de markup ricos para não poluir terminal puro.
            import re
            print(re.sub(r"\[/?[^\]]+\]", "", msg))
