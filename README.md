# Sistema Desktop Inteligente — RPA + IA

Sistema desktop que executa tarefas no computador a partir de **comandos em linguagem natural** (português), combinando:

- **NLP simbólico** baseado em regras (verbos, expressões e padrões regex) — funciona 100% offline.
- **RPA** (Robotic Process Automation) — abre pastas, lança aplicações, reproduz mídia, faz screenshots, ajusta o volume, etc.
- **Aprendizagem contínua** — o utilizador pode corrigir uma interpretação e o sistema passa a reconhecer frases semelhantes no futuro.
- **CLI interativa** com histórico e **ícone na bandeja do sistema** para acessos rápidos.

Exemplos:

```text
» abre a pasta Documentos
» reproduz o filme "Inception"
» abre o firefox
» lista o conteúdo da pasta Downloads
» procura o ficheiro "relatorio.pdf"
» cria uma nova pasta chamada projeto2026 nos Documentos
» tira um screenshot
» sobe o volume em 10
» pesquisa no google receita de bolo de chocolate
» fecha o spotify
```

---

## Arquitetura

```
sistema/
├── core/
│   ├── config.py          # Caminhos, aliases de pasta, mapa de aplicações
│   ├── logger.py          # Logging rotativo para ~/.sistema_desktop/data/
│   └── orchestrator.py    # Fluxo: texto → interpretar → executar
├── nlp/
│   ├── intents.py         # Catálogo de intenções e padrões linguísticos
│   ├── entities.py        # Extração de pastas, ficheiros, apps, caminhos
│   ├── interpreter.py     # Motor de pontuação + refinamento
│   └── learning.py        # Correções persistidas + similaridade léxica
├── rpa/
│   ├── executor.py        # Despacha intent → handler
│   └── actions/
│       ├── file_ops.py    # Abrir/criar/listar/eliminar/procurar
│       ├── app_ops.py     # Iniciar/fechar aplicações (resolve aliases)
│       ├── media_ops.py   # Reproduzir vídeo/áudio (busca + xdg-open)
│       └── system_ops.py  # Volume (pactl), screenshot, pesquisa web
├── cli/
│   └── repl.py            # REPL com rich + prompt_toolkit (degradação graciosa)
└── tray/
    └── icon.py            # Ícone na bandeja (pystray + Pillow)
```

### Fluxo de processamento

1. Utilizador escreve uma frase no REPL (ou clica num item do tray).
2. `Interpreter` normaliza (minúsculas + sem acentos), pontua cada intenção pelos verbos/expressões presentes, e adiciona bónus de aprendizagem para frases semelhantes a correções passadas.
3. `extrair_entidades` capta pastas-padrão, aplicações conhecidas, caminhos `~/...`, segmentos entre aspas, URLs e quantidades numéricas.
4. Uma fase de **refinamento tardio** corrige interpretações ambíguas (ex: `"abre o filme X"` → `REPRODUZIR_MEDIA` em vez de `ABRIR_FICHEIRO`).
5. `Executor` despacha a intenção para o handler RPA correspondente, que executa a ação no SO via `subprocess`, `xdg-open`, `pactl`, etc.

### Aprendizagem contínua

Sem ligar a serviços externos. O ficheiro `~/.sistema_desktop/data/learning.json` guarda pares `(frase_normalizada → intenção_correta)`. Em cada interpretação:

- Comparamos a frase atual com as armazenadas usando `SequenceMatcher` (stdlib).
- Acima de um limiar de similaridade (0.72), somamos um bónus à intenção aprendida, proporcional à similaridade e ao número de reforços.
- Frases corrigidas múltiplas vezes ganham peso (curva log-like saturada a 10 reforços).

A correção é feita com `/aprender <intent>` no REPL, logo após uma interpretação errada.

---

## Instalação

```bash
cd ~/Documents/sistema_desktop

# Dependências opcionais para CLI bonita + tray icon:
pip install -r requirements.txt

# Mínimo absoluto (apenas stdlib) — funciona sem instalar nada:
#   apenas o REPL fica em modo "input()/print()", sem tray.
```

Requisitos do sistema (já vêm na maioria dos Linux/Fedora):

- `xdg-open` — para abrir ficheiros/pastas com a app predefinida.
- `pactl` — para controlar volume (PulseAudio/PipeWire).
- `pkill` — para fechar aplicações.
- Uma ferramenta de screenshot (`gnome-screenshot`, `spectacle` ou `flameshot`).

---

## Utilização

### Modo interativo (CLI + tray)

```bash
python main.py
```

Comandos meta do REPL:

| Comando | Descrição |
|---|---|
| `/ajuda` | Lista de comandos do REPL |
| `/exemplos` | Mostra frases de exemplo |
| `/intents` | Lista as intenções suportadas |
| `/aprender <intent>` | Corrige a interpretação do último comando |
| `/stats` | Estatísticas da aprendizagem |
| `/sair` | Encerra o programa |

### Modo one-shot

Executa uma única instrução e sai. Devolve código `0` se a ação correu bem, `1` caso contrário — pronto para usar em scripts e atalhos de teclado.

#### Pastas e ficheiros

```bash
python main.py -c "abre a pasta Documentos"
python main.py -c "abre a pasta Transferências"
python main.py -c "abre /etc/hosts"
python main.py -c "lista o conteúdo da pasta Downloads"
python main.py -c "cria uma nova pasta chamada projeto2026 nos Documentos"
python main.py -c "procura o ficheiro relatorio.pdf"
python main.py -c "elimina ~/Downloads/temp.zip"
```

#### Aplicações

```bash
python main.py -c "abre o firefox"
python main.py -c "lança o vscode"
python main.py -c "inicia a calculadora"
python main.py -c "abre o Terminal"
python main.py -c "fecha o spotify"
```

#### Multimédia

```bash
python main.py -c 'reproduz o filme "Inception"'
python main.py -c "põe a tocar Bohemian Rhapsody"
python main.py -c "abre ~/Videos/ferias2024.mp4"
```

#### Sistema

```bash
python main.py -c "tira um screenshot"
python main.py -c "sobe o volume em 10"
python main.py -c "baixa o volume em 5"
python main.py -c "silenciar"
```

#### Web

```bash
python main.py -c "pesquisa no google receita de bolo de chocolate"
python main.py -c "googla horário do comboio Lisboa Porto"
```

#### Combinar com atalhos do shell

```bash
# Alias rápidos (em ~/.bashrc ou ~/.zshrc)
alias sd='python ~/Documents/sistema_desktop/main.py -c'
sd "abre a pasta Documentos"
sd "tira um screenshot"

# Em pipelines:
sd "procura o ficheiro fatura" && echo "encontrado"
```

### Sem tray icon

```bash
python main.py --sem-tray
```

---

## Intenções suportadas

| Intenção | Exemplo |
|---|---|
| `abrir_pasta` | `abre a pasta Documentos` |
| `abrir_ficheiro` | `abre o ficheiro "relatorio.pdf"` |
| `reproduzir_media` | `reproduz o filme "Inception"` |
| `iniciar_app` | `abre o firefox` / `lança o vscode` |
| `fechar_app` | `fecha o spotify` |
| `listar_diretorio` | `lista o conteúdo dos Documentos` |
| `procurar_ficheiro` | `procura o ficheiro "notas.txt"` |
| `criar_pasta` | `cria nova pasta chamada projeto` |
| `eliminar` | `elimina ~/Downloads/old.zip` (só com caminho explícito) |
| `ajustar_volume` | `sobe o volume em 10` / `silenciar` |
| `captura_ecra` | `tira um screenshot` |
| `pesquisar_web` | `pesquisa no google receitas de bacalhau` |

---

## Tornar reconhecíveis novas aplicações ou pastas

Edita [sistema/core/config.py](sistema/core/config.py):

- `PASTAS_PADRAO` — adiciona aliases como `"projeto": Path("/home/eu/projetos/atual")`.
- `APLICACOES` — adiciona aliases como `"editor de imagem": ["gimp", "krita"]`. A primeira opção encontrada no `PATH` é usada.

---

## Testes

```bash
python -m unittest discover -s tests -v
```

32 testes cobrem normalização, extração de entidades, interpretação por intent, aprendizagem (persistência + influência) e operações RPA (com tmpdirs e mocks para evitar efeitos colaterais).

---

## Decisões de design

- **Sem dependência de LLM**: o sistema é determinístico e auditável. A "IA" está no módulo `learning`, que reforça padrões observados.
- **Degradação graciosa**: se `rich`, `prompt_toolkit`, `unidecode`, `pystray` ou `Pillow` não estiverem instalados, o sistema continua funcional (apenas com UX reduzida).
- **Segurança**: `eliminar` recusa alvos não-explícitos (sem caminho `/...` ou `~/...`). Operações destrutivas exigem que o utilizador seja específico.
- **Sem comentários ruidosos**: cada módulo tem um docstring que explica o porquê; os nomes em português refletem o domínio.

---

## Trabalho futuro (não implementado)

- Confirmação interativa para `eliminar` no REPL.
- Plug-in de spaCy português para parsing morfológico (atualmente opcional, não usado).
- Modo "ditado" via reconhecimento de fala (Whisper/Vosk).
- Integração com `notify-send` para feedback de ações disparadas pelo tray.
