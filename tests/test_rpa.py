"""Testes para o executor RPA — usam tmpdir, sem efeitos colaterais reais."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sistema.nlp.entities import Entidades
from sistema.nlp.interpreter import Comando
from sistema.nlp.intents import Intent
from sistema.rpa.actions import file_ops
from sistema.rpa.executor import Executor


class TestFileOps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_criar_e_listar(self):
        nova = self.root / "subdir"
        ok, _ = file_ops.criar_pasta(nova)
        self.assertTrue(ok)
        ok2, _, items = file_ops.listar_diretorio(self.root)
        self.assertTrue(ok2)
        self.assertIn("subdir", items)

    def test_eliminar_ficheiro(self):
        alvo = self.root / "x.txt"
        alvo.write_text("hello", encoding="utf-8")
        ok, _ = file_ops.eliminar(alvo)
        self.assertTrue(ok)
        self.assertFalse(alvo.exists())

    def test_procurar_encontra_subficheiro(self):
        (self.root / "videos").mkdir()
        (self.root / "videos" / "ferias2024.mp4").write_text("")
        resultados = file_ops.procurar("ferias", raizes=[self.root])
        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0].name, "ferias2024.mp4")

    def test_listar_inexistente(self):
        ok, msg, _ = file_ops.listar_diretorio(self.root / "nao_existe")
        self.assertFalse(ok)


class TestExecutor(unittest.TestCase):
    def setUp(self):
        self.executor = Executor()

    def _comando(self, intent: Intent, **ent_kwargs) -> Comando:
        return Comando(
            intent=intent,
            entidades=Entidades(**ent_kwargs),
            frase_original="(test)",
            frase_normalizada="(test)",
            confianca=1.0,
        )

    def test_handler_desconhecido(self):
        c = self._comando(Intent.DESCONHECIDA)
        r = self.executor.executar(c)
        self.assertFalse(r.sucesso)

    def test_listar_diretorio_cwd(self):
        c = self._comando(Intent.LISTAR_DIRETORIO)
        r = self.executor.executar(c)
        self.assertEqual(r.intent, Intent.LISTAR_DIRETORIO)
        # cwd existe sempre — esperamos sucesso.
        self.assertTrue(r.sucesso)

    def test_eliminar_sem_caminho_explicito_recusa(self):
        c = self._comando(Intent.ELIMINAR, alvos_genericos=["filme"])
        r = self.executor.executar(c)
        self.assertFalse(r.sucesso)
        self.assertIn("segurança", r.mensagem.lower())

    def test_iniciar_app_inexistente(self):
        c = self._comando(Intent.INICIAR_APP, aplicacoes=["xpto-nao-existe"])
        r = self.executor.executar(c)
        self.assertFalse(r.sucesso)

    @patch("sistema.rpa.actions.app_ops.subprocess.Popen")
    @patch("sistema.rpa.actions.app_ops.shutil.which", return_value="/usr/bin/firefox")
    def test_iniciar_firefox_invoca_popen(self, _which, popen):
        c = self._comando(Intent.INICIAR_APP, aplicacoes=["firefox"])
        r = self.executor.executar(c)
        self.assertTrue(r.sucesso)
        popen.assert_called_once()


if __name__ == "__main__":
    unittest.main()
