"""Testes para o interpretador NLP — cobrem intents, entidades e aprendizagem.

Executar com:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from sistema.nlp.entities import (
    extrair_entidades,
    extrair_entre_aspas,
    normalizar,
)
from sistema.nlp.intents import Intent
from sistema.nlp.interpreter import Interpreter
from sistema.nlp.learning import Learning


class TestNormalizacao(unittest.TestCase):
    def test_minusculas_e_sem_acentos(self):
        self.assertEqual(normalizar("Abre a Pasta Documentos"), "abre a pasta documentos")
        self.assertEqual(normalizar("Reproduzir Música"), "reproduzir musica")

    def test_espacos_colapsados(self):
        self.assertEqual(normalizar("  abrir   firefox  "), "abrir firefox")


class TestExtracaoEntidades(unittest.TestCase):
    def test_pasta_padrao(self):
        ent = extrair_entidades("abre a pasta Documentos")
        self.assertIn("documentos", ent.pastas)

    def test_aplicacao_conhecida(self):
        ent = extrair_entidades("inicia o firefox")
        self.assertIn("firefox", ent.aplicacoes)

    def test_aspas_capturam_nome_proprio(self):
        ent = extrair_entidades('reproduz o filme "Inception"')
        self.assertIn("Inception", ent.alvos_genericos)

    def test_caminho_explicito(self):
        ent = extrair_entidades("abre /tmp/teste")
        self.assertTrue(any(str(p) == "/tmp/teste" for p in ent.caminhos))

    def test_aspas_diversas(self):
        capturados = extrair_entre_aspas('a "x" e \'y\' e «z»')
        self.assertEqual(set(capturados), {"x", "y", "z"})

    def test_alvo_apos_conector(self):
        ent = extrair_entidades("reproduz o filme Inception")
        self.assertIn("inception", ent.alvos_genericos)


class TestInterpreter(unittest.TestCase):
    def setUp(self):
        self.interp = Interpreter()

    def test_abrir_pasta(self):
        c = self.interp.interpretar("abre a pasta Documentos")
        self.assertEqual(c.intent, Intent.ABRIR_PASTA)
        self.assertIn("documentos", c.entidades.pastas)

    def test_reproduzir_media_explicito(self):
        c = self.interp.interpretar('reproduz o filme "Inception"')
        self.assertEqual(c.intent, Intent.REPRODUZIR_MEDIA)
        self.assertIn("Inception", c.entidades.alvos_genericos)

    def test_iniciar_aplicacao(self):
        c = self.interp.interpretar("abre o firefox")
        # Pode ser INICIAR_APP (preferível) ou ABRIR_PASTA refinado.
        self.assertEqual(c.intent, Intent.INICIAR_APP)
        self.assertIn("firefox", c.entidades.aplicacoes)

    def test_listar_diretorio(self):
        c = self.interp.interpretar("lista o conteúdo da pasta Documentos")
        self.assertEqual(c.intent, Intent.LISTAR_DIRETORIO)

    def test_procurar(self):
        c = self.interp.interpretar('procura o ficheiro "relatorio.pdf"')
        self.assertEqual(c.intent, Intent.PROCURAR_FICHEIRO)
        self.assertIn("relatorio.pdf", c.entidades.alvos_genericos)

    def test_volume_subir(self):
        c = self.interp.interpretar("sobe o volume em 20")
        self.assertEqual(c.intent, Intent.AJUSTAR_VOLUME)
        self.assertEqual(c.entidades.quantidade, 20)

    def test_screenshot(self):
        c = self.interp.interpretar("tira um screenshot")
        self.assertEqual(c.intent, Intent.CAPTURA_ECRA)

    def test_pesquisa_web(self):
        c = self.interp.interpretar("pesquisa no google receita de bolo")
        self.assertEqual(c.intent, Intent.PESQUISAR_WEB)

    def test_desconhecida(self):
        c = self.interp.interpretar("xyz qwe rty")
        self.assertEqual(c.intent, Intent.DESCONHECIDA)

    def test_comando_composto_refinado_para_media(self):
        # "abre" sozinho daria ABRIR_PASTA, mas com "filme" deve virar média.
        c = self.interp.interpretar("abre o filme Matrix")
        self.assertEqual(c.intent, Intent.REPRODUZIR_MEDIA)

    def test_frase_vazia(self):
        c = self.interp.interpretar("")
        self.assertEqual(c.intent, Intent.DESCONHECIDA)
        c2 = self.interp.interpretar("   ")
        self.assertEqual(c2.intent, Intent.DESCONHECIDA)


class TestAprendizagem(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        )
        self.tmp.write("{}")
        self.tmp.close()
        self.learning = Learning(caminho=Path(self.tmp.name))
        self.interp = Interpreter(learning=self.learning)

    def tearDown(self):
        Path(self.tmp.name).unlink(missing_ok=True)

    def test_correcao_persiste(self):
        # Frase ambígua que sem aprendizagem seria interpretada como ABRIR_PASTA.
        frase = "põe a tocar inception"
        self.learning.registar_correcao(
            self.interp.interpretar(frase).frase_normalizada,
            Intent.REPRODUZIR_MEDIA,
        )
        # Recarrega para validar persistência.
        nova = Learning(caminho=Path(self.tmp.name))
        self.assertEqual(len(nova.correcoes), 1)
        self.assertEqual(nova.correcoes[0].intent, Intent.REPRODUZIR_MEDIA.value)

    def test_correcao_influencia_interpretacao(self):
        # Sem correção, "ver Matrix" provavelmente é REPRODUZIR_MEDIA já (verbo "ver").
        # Testamos antes uma frase realmente ambígua: só o nome próprio.
        frase = "matrix agora"
        antes = self.interp.interpretar(frase).intent
        self.learning.registar_correcao(normalizar(frase), Intent.REPRODUZIR_MEDIA)
        depois = self.interp.interpretar(frase).intent
        # Antes era DESCONHECIDA (sem verbo identificável), depois deve ser REPRODUZIR.
        self.assertEqual(antes, Intent.DESCONHECIDA)
        self.assertEqual(depois, Intent.REPRODUZIR_MEDIA)

    def test_reforco_incrementa_contagem(self):
        frase_norm = normalizar("xpto teste")
        self.learning.registar_correcao(frase_norm, Intent.INICIAR_APP)
        self.learning.registar_correcao(frase_norm, Intent.INICIAR_APP)
        self.assertEqual(len(self.learning.correcoes), 1)
        self.assertEqual(self.learning.correcoes[0].contagem, 2)

    def test_ficheiro_corrompido_nao_partido(self):
        Path(self.tmp.name).write_text("{ invalido", encoding="utf-8")
        learning2 = Learning(caminho=Path(self.tmp.name))
        # Não rebenta — começa com lista vazia.
        self.assertEqual(learning2.correcoes, [])


if __name__ == "__main__":
    unittest.main()
