# QA Flow

**Gestão inteligente de testes de software com IA e MCP.**

![Python](https://img.shields.io/badge/Python-3.15.2-3776AB?logo=python&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-servidor%20local-334155)
![Playwright](https://img.shields.io/badge/Playwright-automação-2E8555)
![Testes unitários](https://img.shields.io/badge/testes%20unitários-22%2F22%20aprovados-2E8555)
![Versão](https://img.shields.io/badge/versão-1.0.0-2563EB)

O **QA Flow** é um servidor local baseado no Model Context Protocol (MCP), desenvolvido em Python para apoiar atividades de Quality Assurance (QA). Integrado ao Claude e ao Playwright, permite planejar cenários de teste, documentar execuções, organizar evidências e consultar resultados por meio de instruções em linguagem natural.

O projeto busca reduzir o trabalho manual de documentação e melhorar a rastreabilidade das execuções, mantendo os registros de teste no computador do usuário. O QA Flow não substitui a avaliação de um profissional de qualidade: ele oferece ferramentas para apoiar esse trabalho.

**[🌐 Acessar apresentação interativa do QA Flow](https://anaclaraspsouto.github.io/qa-flow/)**

## Origem e evolução do projeto

O QA Flow nasceu como projeto final do programa **Ser+ Tech**, realizado pela **Núclea em parceria com a Ada**, com foco em Claude, Python e Engenharia de Prompt.

A proposta inicial surgiu da oportunidade de aplicar os conhecimentos adquiridos durante o programa à rotina de Quality Assurance (QA), utilizando inteligência artificial para apoiar o planejamento, a documentação e a análise de testes de software.

Após a conclusão do projeto acadêmico, decidi dar continuidade ao seu desenvolvimento de forma independente, aprimorando suas funcionalidades, segurança, organização e usabilidade.

Atualmente, o QA Flow é um projeto em evolução contínua, com foco em aplicações práticas e nas necessidades reais dos profissionais de qualidade de software.

## O problema que a solução resolve

Durante um ciclo de testes, é comum que cenários, capturas de tela e resultados fiquem distribuídos em arquivos ou conversas diferentes. Isso dificulta a consulta ao histórico, a reprodução de falhas e a consolidação de indicadores.

O QA Flow propõe um fluxo padronizado, do planejamento à análise dos resultados, sem exigir uma nova interface gráfica ou um banco de dados para a versão atual.

## Principais funcionalidades

- **Planejamento BDD:** armazenamento de cenários em Gherkin (Dado, Quando, Então) e dos elementos mapeados na interface.
- **Registro de execuções:** documentação dos passos realizados, comportamento esperado, resultado observado, status e evidências.
- **Organização automática:** separação dos arquivos por sistema e cenário, com identificadores individuais por execução.
- **Consulta ao histórico:** recuperação de relatórios armazenados mesmo em novas conversas.
- **Indicadores:** contagem por status, taxa de aprovação e filtros de pesquisa.
- **Controle de evidências:** cópia de imagens restrita a uma pasta autorizada e verificação da existência dos arquivos vinculados ao relatório.

## Arquitetura

```mermaid
flowchart TD
    U[Profissional de QA] --> C[Claude Desktop]
    C <-->|MCP| P[Playwright MCP]
    C <-->|MCP via stdio| Q[QA Flow - Python]
    P --> S[Sistema em teste]
    P --> E[Pasta de capturas autorizada]
    E -->|Validação do caminho e cópia| Q
    Q <-->|Gravação e consulta| R[Relatórios Markdown e evidências locais]
```

O Claude interpreta as instruções e coordena o uso das ferramentas. O Playwright executa as ações no navegador; o QA Flow registra e consulta as informações recebidas. Os dois servidores MCP são independentes: o QA Flow não controla o navegador diretamente nem verifica por conta própria se as ações descritas pela IA realmente aconteceram.

| Tecnologia | Papel no projeto |
| --- | --- |
| Python | Lógica do servidor, manipulação de arquivos e validação de dados |
| MCP | Comunicação entre o assistente de IA e as ferramentas locais |
| Claude Desktop | Interface de utilização e coordenação das ferramentas |
| Playwright MCP | Automação de navegador, inspeção de páginas e capturas de tela |
| BDD / Gherkin | Documentação dos cenários de teste |
| Markdown | Armazenamento dos planejamentos e relatórios |
| unittest | Testes automatizados das funções do servidor |
| Git e GitHub | Versionamento e evolução do projeto |

## Ferramentas MCP disponíveis

| Ferramenta | Finalidade |
| --- | --- |
| `salvar_planejamento_bdd` | Cria ou atualiza o planejamento de uma funcionalidade, incluindo os cenários e, opcionalmente, elementos mapeados. |
| `registrar_relatorio_teste` | Registra uma execução com status obrigatório, resultados e evidências opcionais. |
| `listar_relatorios` | Lista os caminhos relativos dos relatórios, com filtros por sistema e cenário, do mais recente ao mais antigo. |
| `analisar_relatorios` | Consolida métricas e filtra execuções por sistema, cenário, status, mês/ano (`YYYY-MM`) e termo de busca. |
| `ler_relatorio_detalhado` | Recupera o conteúdo de um relatório pelo caminho relativo e verifica se as evidências referenciadas estão presentes. |

### Status de execução

| Status | Significado |
| --- | --- |
| `APROVADO` | O resultado observado corresponde ao esperado. |
| `REPROVADO` | O resultado observado diverge do esperado. |
| `BLOQUEADO` | Um impedimento impossibilitou a conclusão do teste. |
| `EM_ANALISE` | O resultado ainda é inconclusivo. |

A taxa de aprovação corresponde ao número de execuções aprovadas dividido pelo total de execuções do recorte consultado, multiplicado por 100. Os demais status fazem parte do denominador. A aprovação de um cenário não significa que todo o sistema está livre de defeitos.

## Instalação e configuração

### 1. Pré-requisitos

O ambiente integrado foi validado em Windows, utilizando Python 3.15.2 e o pacote `mcp` 2.3.0. A suíte unitária também foi executada em Linux com o MCP simulado. Não há validação de instalação completa em outros sistemas operacionais nesta versão.

- Python (preferencialmente a versão validada), com `pip` e `venv`.
- Node.js com `npm` e `npx`, para iniciar o Playwright MCP.
- Claude Desktop com suporte a servidores MCP locais.
- Git, caso opte por clonar o repositório.

### 2. Obter o projeto

No Prompt de Comando do Windows (CMD), execute os comandos a seguir. O exemplo utiliza `C:\qa-flow`; escolha outro caminho se necessário e ajuste a configuração do Claude de acordo.

```cmd
cd /d C:\
git clone https://github.com/anaclaraspsouto/qa-flow.git qa-flow
cd /d C:\qa-flow
```

Alternativamente, na página do repositório, selecione **Code > Download ZIP**, extraia os arquivos para uma pasta e acesse essa pasta pelo CMD. Não é necessário clonar ou extrair novamente se os arquivos já estiverem no local desejado.

### 3. Preparar o ambiente Python

Dentro da pasta do projeto, execute:

```cmd
py -3.15 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -c "from mcp.server.mcpserver import MCPServer; print('MCP OK')"
```

Os dois últimos comandos devem retornar `No broken requirements found.` e `MCP OK`. O `requirements.txt` registra as dependências do ambiente utilizado no desenvolvimento. A automação do navegador utiliza o servidor Playwright MCP iniciado via `npx`, e não uma chamada direta à biblioteca Python do Playwright.

Confira também a disponibilidade do Node.js e do `npx`:

```cmd
node --version
npx --version
```

### 4. Preparar a pasta de capturas

Ainda na pasta do projeto:

```cmd
mkdir prints_playwright
```

Se a pasta já existir, não é necessário recriá-la. Ela será utilizada pelo Playwright para gerar capturas e outros arquivos auxiliares, como logs e snapshots da página.

### 5. Criar a configuração do Playwright MCP

Na pasta do projeto, crie `playwright-config.json` (por exemplo, com `notepad playwright-config.json` no CMD) com o conteúdo abaixo:

```json
{
  "filePaths": "absolute",
  "browser": {
    "launchOptions": { "headless": true },
    "contextOptions": {
      "viewport": { "width": 1920, "height": 1080 }
    }
  }
}
```

Esse arquivo local define navegador sem janela visível, viewport inicial fixo e caminhos absolutos nos retornos das ferramentas. Headless continua consumindo recursos do computador. Valide o JSON com `.venv\Scripts\python.exe -m json.tool playwright-config.json`.

### 6. Configurar o Claude Desktop

Feche o Claude Desktop completamente. Pressione `Windows + R`, digite `%APPDATA%\Claude` e pressione Enter. Abra o arquivo `claude_desktop_config.json` em um editor de texto (crie-o, caso não exista).

Adicione a configuração abaixo. Se já houver outros conectores ou preferências nesse arquivo, preserve-os e integre apenas as novas entradas ao objeto `mcpServers` existente.

```json
{
  "mcpServers": {
    "qa-flow": {
      "command": "C:\\qa-flow\\.venv\\Scripts\\python.exe",
      "args": ["C:\\qa-flow\\servidor.py"],
      "env": {
        "PASTA_PRINTS_PLAYWRIGHT": "C:\\qa-flow\\prints_playwright"
      }
    },
    "playwright": {
      "command": "npx",
      "args": [
        "-y",
        "@playwright/mcp@latest",
        "--config",
        "C:\\qa-flow\\playwright-config.json",
        "--output-dir",
        "C:\\qa-flow\\prints_playwright"
      ]
    }
  }
}
```

Salve o arquivo e reabra o Claude Desktop. Verifique se os conectores `qa-flow` e `playwright` estão disponíveis. O QA Flow deve expor cinco ferramentas.

> A opção `@latest` permite que o npm obtenha versões mais recentes do Playwright MCP. A versão exata do pacote npm não foi confirmada na validação E01 e a fixação foi adiada. A compatibilidade pode mudar com atualizações; teste novamente antes de adotar uma versão diferente. A biblioteca Playwright do Python não identifica a versão do servidor MCP npm.

### Capturas, resolução e diagnóstico

- O padrão recomendado é PNG do viewport, escala CSS, com nome automático. Faça rolagem quando necessário para capturar elementos relevantes e confira o carregamento antes de gerar evidências. Use full page apenas quando pertinente; recursos sob demanda podem não aparecer na captura completa.
- É possível solicitar outras dimensões durante a sessão (`browser_resize`), como 1366 × 768, 768 × 1024 ou 390 × 844. Isso testa dimensões do layout, não emulação móvel completa. Restaure 1920 × 1080 ao terminar quando necessário.
- O navegador visível é opcional para investigação manual. Com o Claude fechado, faça backup da configuração e altere `headless` para `false`; para solicitar maximização, use `args: ["--start-maximized"]` em `launchOptions` e `viewport: null` em `contextOptions`. Reabra o Claude. Para retornar ao padrão, restaure o JSON anterior com o Claude fechado. O modo visível maximizado foi validado antes da E01, não revalidado com a nova configuração.
- Não alterne automaticamente para modo visível diante de erros. Se um impedimento impossibilitar concluir o teste, registre BLOQUEADO com os dados disponíveis quando o QA Flow estiver acessível; falha funcional comprovada é REPROVADO e resultado inconclusivo é EM_ANALISE.

Essas orientações de utilização não são todas impostas pelo conector ou pelo código Python. A IA ainda coordena as ações; revise os resultados.

## Demonstração de utilização

A demonstração utiliza o [SauceDemo](https://www.saucedemo.com/), um ambiente público criado para práticas de automação de testes. As credenciais abaixo são públicas e destinadas a essa finalidade.

### Exemplo 1 — Planejar, executar e registrar um teste

Copie o prompt para uma conversa no Claude com os dois conectores habilitados:

```text
Utilize o QA Flow e o Playwright para testar o login no SauceDemo
(https://www.saucedemo.com/).

Objeto de teste: SauceDemo
Funcionalidade: Login
Cenário: Login com credenciais válidas
Usuário: standard_user
Senha: secret_sauce

1. Mapeie os elementos da tela e salve o planejamento BDD em Gherkin.
2. Execute o login e verifique a URL /inventory.html e o título Products.
3. Registre evidências do viewport antes, durante e após o teste, com nomes automáticos.
4. Utilize diretamente os caminhos absolutos retornados pelo Playwright, sem reconstruí-los.
5. Registre o resultado observado com registrar_relatorio_teste,
   incluindo as capturas disponíveis e o status correspondente ao comportamento real.
6. Localize o relatório e consulte a auditoria da evidência.
7. Apresente as métricas do sistema SauceDemo.

Não invente passos, resultados ou caminhos. Caso não seja possível
concluir o teste, informe o impedimento e utilize o status adequado.
```

Quando o cenário for bem-sucedido, o fluxo deve gerar um planejamento BDD, um relatório de execução e cópias das capturas na pasta do cenário. A aprovação deve refletir o comportamento observado, não apenas a expectativa do prompt.

### Exemplo 2 — Consultar o histórico

Em uma nova conversa, sem necessidade de abrir o navegador:

```text
Utilize exclusivamente o QA Flow para analisar os relatórios do SauceDemo.
Apresente as contagens por status, a taxa de aprovação e os relatórios
reprovados, se houver. Consulte um relatório detalhado e verifique se
suas evidências ainda estão presentes. Não execute novos testes.
```

É possível combinar filtros, por exemplo, consultar apenas um cenário ou um determinado mês. O histórico é recuperado dos arquivos locais, e não depende exclusivamente das conversas anteriores.

## Estrutura de arquivos

```text
qa-flow/
├── .gitignore
├── README.md
├── requirements.txt
├── servidor.py
├── testes_unitarios.py
├── playwright-config.json        # Local: configuração do navegador
├── .venv/                        # Local: ambiente Python
├── prints_playwright/            # Local: capturas e arquivos auxiliares
└── relatorios_testes/            # Local: dados de utilização
    └── saucedemo/
        ├── bdd/
        │   └── login.md
        └── login_com_credenciais_validas/
            ├── <id>_relatorio.md
            └── <id>_evidencia_1.png
```

Os nomes dos arquivos acima são ilustrativos. Cada relatório recebe um identificador formado pelo carimbo de data e hora e um código aleatório. Novas execuções são gravadas em arquivos individuais; o planejamento BDD de uma mesma funcionalidade é atualizado no arquivo existente.

As pastas de dados locais não fazem parte do repositório público e são criadas durante a configuração ou a utilização do sistema.

## Validação e qualidade

Na versão inicial, foram aprovados **22 de 22 testes unitários** em Windows e em Linux (com MCP simulado). Os testes abrangem validação de campos, status, filtros, métricas, ordenação, registro de evidências, tratamento de erros e restrições de acesso a arquivos.

Para executar a suíte no Windows, abra o CMD na pasta do projeto:

```cmd
.venv\Scripts\python.exe -m unittest -v testes_unitarios
```

Resultado esperado para a versão 1.0.0:

```text
Ran 22 tests
OK
```

A duração da execução pode variar. Os testes utilizam arquivos temporários e simulam o SDK MCP; não iniciam o Claude nem o navegador.

### Validação integrada

Na evolução E01, o fluxo de login no SauceDemo foi repetido em modo headless, com viewport padrão de 1920 × 1080, caminhos absolutos e três evidências copiadas conforme registros e anexos revisados. Os critérios de URL e conteúdo foram atendidos, sem avisos de cópia no relatório. Um erro de console anterior ao login foi registrado sem investigação da causa. A suíte de 22 testes permaneceu aprovada conforme confirmação no Windows e execução isolada em Linux. A captura de página completa apresentou imagens não carregadas; as capturas do viewport com rolagem funcionaram. A fixação da versão do Playwright MCP permanece pendente.

A tabela abaixo preserva os resultados da validação inicial da versão 1.0.0.

| Cenário validado em Windows | Resultado observado |
| --- | --- |
| Conexão do Claude com o QA Flow | Cinco ferramentas reconhecidas |
| Fluxo funcional de login no SauceDemo | Login aprovado, planejamento e relatório gravados |
| Capturas com pasta de saída configurada | Uma imagem copiada, sem avisos de evidência |
| Consulta e auditoria do relatório | Relatório recuperado e imagem localizada |
| Controle de acesso a evidências | Um caminho válido aceito e quatro inválidos rejeitados |

No teste controlado de segurança, foram rejeitados: uma imagem fora da pasta autorizada, um arquivo com extensão não permitida, uma imagem inexistente e um caminho relativo. O relatório foi mantido com os avisos correspondentes. Esses resultados são registros de validações específicas, não uma garantia de cobertura completa ou de segurança absoluta.

## Segurança e privacidade

- A cópia de evidências exige um caminho absoluto dentro da pasta autorizada. Sem configuração explícita, o padrão é a subpasta `.playwright-mcp` da pasta temporária do sistema.
- São aceitas as extensões `.png`, `.jpg`, `.jpeg` e `.webp`. O controle verifica caminho, extensão e existência do arquivo, não a autenticidade do conteúdo da imagem.
- Uma configuração inválida ou uma falha na cópia gera avisos, sem impedir o registro da execução.
- A leitura detalhada aceita caminhos relativos de relatórios dentro da estrutura prevista e verifica a existência dos arquivos de evidência referenciados.
- O `.gitignore` exclui relatórios, capturas, ambientes virtuais, arquivos de configuração confidenciais e outros arquivos locais da inclusão normal no Git. Confira os arquivos selecionados antes de publicar uma alteração.

O armazenamento local não implica isolamento completo: informações retornadas pelas ferramentas podem ser processadas pelo assistente de IA conforme as configurações e políticas do serviço utilizado. O QA Flow não é uma sandbox, não criptografa os relatórios e não substitui as permissões do sistema operacional. Utilize apenas ambientes e dados para os quais possua autorização, evitando informações sensíveis em prompts, relatórios e capturas.

## Limitações e evolução

O QA Flow está em desenvolvimento contínuo. A versão 1.0.0 utiliza arquivos Markdown locais, não possui interface gráfica própria e depende do assistente para a coordenação das ferramentas e a classificação dos resultados. A auditoria de evidências verifica presença e referências, não a integridade criptográfica dos arquivos.

O roadmap abaixo reúne melhorias planejadas, ainda não implementadas:

- [ ] Atualização de status e histórico de alterações dos relatórios.
- [ ] Consulta estruturada dos sistemas testados e dos planejamentos BDD.
- [ ] Classificação de execuções reais e simulações para separar indicadores.
- [ ] Exportação de resultados em CSV.
- [ ] Comparação entre execuções e visualização de indicadores.

## Referências técnicas

- [Model Context Protocol](https://modelcontextprotocol.io/)
- [Playwright MCP](https://github.com/microsoft/playwright-mcp)
- [Python](https://www.python.org/)
- [Gherkin](https://cucumber.io/docs/gherkin/)

---

**QA Flow** — projeto independente em evolução, com foco em qualidade de software, automação e integração de ferramentas com inteligência artificial.
