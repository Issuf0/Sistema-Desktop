"""Executor RPA — recebe um Comando e despacha para a ação correspondente.

Este é o ponto onde a intenção (alto nível) vira chamada de sistema (baixo
nível). O executor não decide o "o quê" — só o "como executar".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..core.logger import get_logger
from ..nlp.interpreter import Comando
from ..nlp.intents import Intent
from .actions import app_ops, file_ops, media_ops, system_ops

log = get_logger("sistema.rpa")


@dataclass
class Resultado:
    """Resultado da execução de um comando."""

    sucesso: bool
    mensagem: str
    intent: Intent
    detalhes: dict[str, Any] = field(default_factory=dict)


class Executor:
    """Despacha intenções para handlers RPA.

    A tabela `_handlers` torna trivial adicionar novas intenções: basta
    registar mais uma entrada.
    """

    def __init__(self) -> None:
        self._handlers = {
            Intent.ABRIR_PASTA: self._abrir_pasta,
            Intent.ABRIR_FICHEIRO: self._abrir_ficheiro,
            Intent.REPRODUZIR_MEDIA: self._reproduzir_media,
            Intent.INICIAR_APP: self._iniciar_app,
            Intent.FECHAR_APP: self._fechar_app,
            Intent.LISTAR_DIRETORIO: self._listar_diretorio,
            Intent.PROCURAR_FICHEIRO: self._procurar,
            Intent.CRIAR_PASTA: self._criar_pasta,
            Intent.ELIMINAR: self._eliminar,
            Intent.AJUSTAR_VOLUME: self._ajustar_volume,
            Intent.CAPTURA_ECRA: self._captura_ecra,
            Intent.PESQUISAR_WEB: self._pesquisar_web,
        }

    def executar(self, comando: Comando) -> Resultado:
        handler = self._handlers.get(comando.intent)
        if handler is None:
            return Resultado(
                sucesso=False,
                mensagem="Não consegui perceber a tua instrução. Podes reformular?",
                intent=Intent.DESCONHECIDA,
            )
        log.info("intent=%s entidades=%s", comando.intent.value, comando.entidades)
        try:
            return handler(comando)
        except Exception as exc:  # noqa: BLE001 — última linha de defesa
            log.exception("falha na execução de %s", comando.intent.value)
            return Resultado(
                sucesso=False,
                mensagem=f"Erro inesperado: {exc}",
                intent=comando.intent,
            )

    # ----------------------------------------------------------- handlers

    def _abrir_pasta(self, c: Comando) -> Resultado:
        alvo = self._melhor_alvo_pasta(c)
        if alvo is None:
            return Resultado(False, "Não percebi que pasta deseja abrir", c.intent)
        ok, msg = file_ops.abrir_caminho(alvo)
        return Resultado(ok, msg, c.intent, {"caminho": str(alvo)})

    def _abrir_ficheiro(self, c: Comando) -> Resultado:
        # Tenta primeiro caminho explícito, depois alvos nomeados via busca.
        for cam in c.entidades.caminhos:
            if cam.exists() and cam.is_file():
                ok, msg = file_ops.abrir_caminho(cam)
                return Resultado(ok, msg, c.intent, {"caminho": str(cam)})

        nome = c.entidades.primeiro_alvo()
        if not nome:
            return Resultado(False, "Não percebi que ficheiro abrir", c.intent)
        resultados = file_ops.procurar(nome)
        if not resultados:
            return Resultado(False, f"Não encontrei nenhum ficheiro com '{nome}'", c.intent)
        ok, msg = file_ops.abrir_caminho(resultados[0])
        if len(resultados) > 1:
            msg += f" (escolhido 1 de {len(resultados)})"
        return Resultado(ok, msg, c.intent, {"caminho": str(resultados[0])})

    def _reproduzir_media(self, c: Comando) -> Resultado:
        alvo = c.entidades.primeiro_alvo()
        if not alvo and c.entidades.caminhos:
            alvo = str(c.entidades.caminhos[0])
        if not alvo:
            return Resultado(False, "Não percebi o nome do média a reproduzir", c.intent)
        ok, msg, caminho = media_ops.reproduzir(alvo, raizes=self._raizes_busca(c))
        return Resultado(ok, msg, c.intent, {"caminho": str(caminho) if caminho else None})

    def _iniciar_app(self, c: Comando) -> Resultado:
        alvo = (
            c.entidades.aplicacoes[0]
            if c.entidades.aplicacoes
            else c.entidades.primeiro_alvo()
        )
        if not alvo:
            return Resultado(False, "Não percebi que aplicação iniciar", c.intent)
        ok, msg = app_ops.iniciar_aplicacao(alvo)
        return Resultado(ok, msg, c.intent, {"app": alvo})

    def _fechar_app(self, c: Comando) -> Resultado:
        alvo = (
            c.entidades.aplicacoes[0]
            if c.entidades.aplicacoes
            else c.entidades.primeiro_alvo()
        )
        if not alvo:
            return Resultado(False, "Não percebi que aplicação fechar", c.intent)
        ok, msg = app_ops.fechar_aplicacao(alvo)
        return Resultado(ok, msg, c.intent, {"app": alvo})

    def _listar_diretorio(self, c: Comando) -> Resultado:
        alvo = self._melhor_alvo_pasta(c) or Path.cwd()
        ok, msg, items = file_ops.listar_diretorio(alvo)
        return Resultado(ok, msg, c.intent, {"caminho": str(alvo), "items": items})

    def _procurar(self, c: Comando) -> Resultado:
        termo = c.entidades.primeiro_alvo()
        if not termo:
            return Resultado(False, "Não percebi o que procurar", c.intent)
        resultados = file_ops.procurar(termo, raizes=self._raizes_busca(c))
        return Resultado(
            sucesso=bool(resultados),
            mensagem=f"{len(resultados)} resultado(s) para '{termo}'",
            intent=c.intent,
            detalhes={"termo": termo, "resultados": [str(p) for p in resultados]},
        )

    def _criar_pasta(self, c: Comando) -> Resultado:
        nome = c.entidades.primeiro_alvo()
        if not nome:
            return Resultado(False, "Não percebi o nome da pasta a criar", c.intent)
        # Resolve para uma pasta-pai conhecida se mencionada, senão usa cwd.
        pai = (
            file_ops.resolver_pasta(c.entidades.pastas[0])
            if c.entidades.pastas
            else Path.cwd()
        )
        alvo = (pai or Path.cwd()) / nome
        ok, msg = file_ops.criar_pasta(alvo)
        return Resultado(ok, msg, c.intent, {"caminho": str(alvo)})

    def _eliminar(self, c: Comando) -> Resultado:
        # Política conservadora: só elimina se houver caminho explícito.
        # Eliminação de "filme X" exigiria interatividade que adiamos para a CLI.
        if not c.entidades.caminhos:
            return Resultado(
                False,
                "Por segurança, só elimino caminhos explícitos (~/... ou /...). Indica o caminho.",
                c.intent,
            )
        alvo = c.entidades.caminhos[0]
        ok, msg = file_ops.eliminar(alvo, recursivo=alvo.is_dir())
        return Resultado(ok, msg, c.intent, {"caminho": str(alvo)})

    def _ajustar_volume(self, c: Comando) -> Resultado:
        texto = c.frase_normalizada
        if "mute" in texto or "silenc" in texto or "mudo" in texto or "tirar o som" in texto:
            direcao = "mute"
        elif any(v in texto for v in ("subir", "sobe", "aumentar", "aumenta")):
            direcao = "subir"
        elif any(v in texto for v in ("baixar", "baixa", "diminuir", "diminui")):
            direcao = "baixar"
        else:
            return Resultado(False, "Não percebi a direção do volume", c.intent)
        ok, msg = system_ops.ajustar_volume(direcao, c.entidades.quantidade)
        return Resultado(ok, msg, c.intent)

    def _captura_ecra(self, c: Comando) -> Resultado:
        ok, msg = system_ops.capturar_ecra()
        return Resultado(ok, msg, c.intent)

    def _pesquisar_web(self, c: Comando) -> Resultado:
        termo = c.entidades.primeiro_alvo() or c.entidades.url or ""
        if not termo and c.entidades.url:
            termo = c.entidades.url
        if not termo:
            # Fallback: pesquisa pela frase inteira depois do verbo.
            tokens = c.frase_original.split(maxsplit=1)
            termo = tokens[1] if len(tokens) > 1 else ""
        ok, msg = system_ops.pesquisar_web(termo)
        return Resultado(ok, msg, c.intent, {"termo": termo})

    # ----------------------------------------------------------- helpers

    def _melhor_alvo_pasta(self, c: Comando) -> Path | None:
        if c.entidades.caminhos:
            for cam in c.entidades.caminhos:
                if cam.exists() and cam.is_dir():
                    return cam
        if c.entidades.pastas:
            return file_ops.resolver_pasta(c.entidades.pastas[0])
        candidato = c.entidades.primeiro_alvo()
        if candidato:
            return file_ops.resolver_pasta(candidato)
        return None

    def _raizes_busca(self, c: Comando) -> list[Path]:
        """Devolve raízes onde fará sentido procurar, dadas as pistas da frase."""
        raizes: list[Path] = []
        for alias in c.entidades.pastas:
            p = file_ops.resolver_pasta(alias)
            if p:
                raizes.append(p)
        return raizes or [Path.home()]
