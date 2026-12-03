"""QA Flow — assistente inteligente para gestão de testes de software.

Servidor MCP local para planejamento BDD, registro de execuções e evidências,
consulta de relatórios e análise de resultados. As ações no navegador são
realizadas por ferramentas externas, como o Playwright.
"""

# 1. IMPORTAÇÕES

import os
import re
import shutil
import tempfile
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path
from typing import Literal
from mcp.server.mcpserver import MCPServer

# 2. CONFIGURAÇÕES INICIAIS DO SERVIDOR E DOS RELATÓRIOS

# Identificação do servidor MCP.
mcp = MCPServer("qa-flow")

# Pasta raiz onde ficarão as pastas por objeto de teste e subpastas por cenário
PASTA_BASE = Path(__file__).resolve().parent / "relatorios_testes"

# Status aceitos nos registros de execução.
STATUS_VALIDOS: tuple[str, ...] = ("APROVADO", "REPROVADO", "BLOQUEADO", "EM_ANALISE")

# Tipo literal usado como referência dos status válidos
StatusTipo = Literal["APROVADO", "REPROVADO", "BLOQUEADO", "EM_ANALISE"]

# Extensões de imagem aceitas como evidência visual
EXTENSOES_IMAGEM_VALIDAS: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp")
PADRAO_RELATORIO = re.compile(r"\d{8}_\d{6}_\d{6}_[0-9a-f]{6}_relatorio\.md")
TITULO_EVIDENCIAS = "## Evidências (Prints na pasta do cenário)"

# A cópia de evidências é restrita por padrão à pasta temporária do Playwright.
# Para usar outra pasta, defina PASTA_PRINTS_PLAYWRIGHT com um caminho absoluto.
# Uma configuração inválida bloqueia a cópia, sem impedir o registro do teste.
def _pasta_autorizada_prints() -> Path | None:
    try:
        configuracao = os.environ.get("PASTA_PRINTS_PLAYWRIGHT", "").strip()
        pasta = Path(configuracao).expanduser() if configuracao else (
            Path(tempfile.gettempdir()) / ".playwright-mcp"
        )
        if not pasta.is_absolute():
            return None
        return pasta.resolve()
    except (OSError, ValueError, RuntimeError):
        return None


PASTA_PRINTS_AUTORIZADA = _pasta_autorizada_prints()

# 3. FUNÇÕES AUXILIARES

def _normalizar_segmento(texto: str) -> str:
    """Converte um texto (ex.: nome do sistema ou cenário) em nome seguro para pasta/arquivo."""
    sem_acentos = unicodedata.normalize("NFKD", texto)
    texto_normalizado = "".join(c for c in sem_acentos if not unicodedata.combining(c))

    limpo = "".join(
        c.lower() if c.isalnum() else "_"
        for c in texto_normalizado.strip()
    )

    while "__" in limpo:
        limpo = limpo.replace("__", "_")
    return limpo.strip("_")


def _arquivos_relatorio() -> list[Path]:
    """Localiza somente arquivos de execução na estrutura objeto/cenário/arquivo.

    Ordena pelo carimbo de execução, não pelo nome do sistema.
    """
    base = PASTA_BASE.resolve()
    arquivos = [
        arq for arq in PASTA_BASE.glob("*/*/*_relatorio.md")
        if PADRAO_RELATORIO.fullmatch(arq.name)
        and arq.is_file()
        and arq.resolve().is_relative_to(base)
    ]
    return sorted(arquivos, key=lambda arq: arq.name, reverse=True)


def _extrair_metadados_relatorio(arquivo: Path) -> dict[str, str]:
    """Lê um arquivo *_relatorio.md e extrai seus campos principais para filtro e análise."""
    texto = arquivo.read_text(encoding="utf-8")
    caminho_rel = arquivo.relative_to(PASTA_BASE).as_posix()

    # Valores padrão extraídos da estrutura de pastas
    partes = arquivo.relative_to(PASTA_BASE).parts
    objeto_pasta = partes[0] if len(partes) >= 3 else "desconhecido"
    cenario_pasta = partes[1] if len(partes) >= 3 else "desconhecido"

    dados = {
        "caminho_relativo": caminho_rel,
        "objeto_pasta": objeto_pasta,
        "cenario_pasta": cenario_pasta,
        "titulo": "",
        "objeto_teste": objeto_pasta,
        "cenario": cenario_pasta,
        "data_hora": "",
        "mes_ano": "",
        "alvo": "",
        "status": "DESCONHECIDO",
        "conteudo_completo": texto,
    }

    for linha in texto.splitlines():
        linha_limpa = linha.strip()
        # O texto observado no navegador não pode alterar os metadados.
        if linha_limpa.startswith("## "):
            break
        if linha_limpa.startswith("# Relatório de Teste:"):
            dados["titulo"] = linha_limpa.replace("# Relatório de Teste:", "").strip()
        elif linha_limpa.startswith("- **Objeto de Teste:**"):
            dados["objeto_teste"] = linha_limpa.replace("- **Objeto de Teste:**", "").strip()
        elif linha_limpa.startswith("- **Cenário:**"):
            dados["cenario"] = linha_limpa.replace("- **Cenário:**", "").strip()
        elif linha_limpa.startswith("- **Data/Hora:**"):
            data_str = linha_limpa.replace("- **Data/Hora:**", "").strip()
            dados["data_hora"] = data_str
            # Extrai YYYY-MM (primeiros 7 caracteres de 'YYYY-MM-DD HH:MM:SS')
            if len(data_str) >= 7:
                dados["mes_ano"] = data_str[:7]
        elif linha_limpa.startswith("- **Alvo (URL/Sistema):**"):
            dados["alvo"] = linha_limpa.replace("- **Alvo (URL/Sistema):**", "").strip()
        elif linha_limpa.startswith("- **Status:**"):
            dados["status"] = linha_limpa.replace("- **Status:**", "").strip().upper()

    return dados

# 4. FERRAMENTAS MCP

@mcp.tool()
def salvar_planejamento_bdd(
    objeto_teste: str,
    funcionalidade: str,
    cenarios_gherkin: str,
    elementos_mapeados: str = "",
) -> str:
    """Salva ou atualiza o arquivo de cenários BDD (Gherkin) da funcionalidade.

    Estrutura criada:
        relatorios_testes/<objeto_teste>/bdd/<funcionalidade>.md

    Quando usar:
        - Após analisar requisitos ou mapear elementos de uma tela com Playwright.
        - Antes ou durante o ciclo de testes para documentar cenários em formato Gherkin
          (Dado / Quando / Então) e seletores/elementos importantes da tela.

    Parâmetros:
        objeto_teste: Nome do sistema/site testado (ex.: 'SauceDemo').
        funcionalidade: Nome da funcionalidade ou tela planejada (ex.: 'Carrinho de Compras').
        cenarios_gherkin: Cenários escritos em sintaxe Gherkin (Cenário, Dado, Quando, Então).
        elementos_mapeados: Lista opcional de elementos/seletores identificados na tela.

    Retorno:
        Confirmação com o caminho do arquivo '.md' de BDD salvo.
    """
    objeto_limpo = _normalizar_segmento(objeto_teste)
    if not objeto_limpo:
        return "Erro de validação: 'objeto_teste' não pode ficar vazio."

    func_limpa = _normalizar_segmento(funcionalidade)
    if not func_limpa:
        return "Erro de validação: 'funcionalidade' não pode ficar vazia ou sem caracteres válidos."

    if not cenarios_gherkin.strip():
        return "Erro de validação: 'cenarios_gherkin' é obrigatório."

    pasta_bdd = PASTA_BASE / objeto_limpo / "bdd"
    pasta_bdd.mkdir(parents=True, exist_ok=True)
    arquivo_bdd = pasta_bdd / f"{func_limpa}.md"

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    bloco_elementos = (
        f"\n## Elementos / Tela Mapeados\n{elementos_mapeados.strip()}\n"
        if elementos_mapeados.strip()
        else ""
    )

    conteudo = (
        f"# Plano de Testes BDD — {objeto_teste.strip()} ({funcionalidade.strip()})\n\n"
        f"- **Objeto de Teste:** {objeto_teste.strip()} (`{objeto_limpo}`)\n"
        f"- **Funcionalidade:** {funcionalidade.strip()} (`{func_limpa}`)\n"
        f"- **Atualizado em:** {agora}\n\n"
        f"## Cenários Gherkin\n```gherkin\n{cenarios_gherkin.strip()}\n```\n"
        f"{bloco_elementos}"
    )

    arquivo_bdd.write_text(conteudo, encoding="utf-8")
    return f"Planejamento BDD salvo com sucesso em: {arquivo_bdd}"

@mcp.tool()
def registrar_relatorio_teste(
    objeto_teste: str,
    nome_cenario: str,
    url_ou_sistema: str,
    passos_executados: str,
    resultado_esperado: str,
    resultado_obtido: str,
    status: StatusTipo,
    caminhos_prints: list[str] | None = None,
) -> str:
    """Registra em Markdown o resultado de um teste e organiza evidências em subpastas.

    Estrutura criada:
        relatorios_testes/<objeto_teste>/<nome_cenario>/<timestamp>_<id>_relatorio.md
        e os prints copiados para a mesma subpasta do cenário.

    Quando usar:
        - Chamar somente APÓS executar e observar o teste (ex.: no navegador via Playwright).
        - Nunca inventar passos, resultados ou evidências que não ocorreram.
        - Usar 'EM_ANALISE' quando o resultado for inconclusivo ou 'BLOQUEADO' quando
          não for possível concluir por impedimento externo (ex.: ambiente fora do ar).

    Parâmetros:
        objeto_teste: Nome do sistema, site ou produto testado (ex.: 'SauceDemo').
        nome_cenario: Nome curto do cenário testado (ex.: 'Login com credenciais válidas').
        url_ou_sistema: URL testada ou identificação da tela/módulo.
        passos_executados: Sequência objetiva das ações reais executadas.
        resultado_esperado: Comportamento esperado definido para o teste.
        resultado_obtido: Evidência objetiva do que realmente aconteceu na execução.
        status: Obrigatório. 'APROVADO', 'REPROVADO', 'BLOQUEADO' ou 'EM_ANALISE'.
        caminhos_prints: Lista opcional de caminhos de arquivos de imagem (.png, .jpg,
            .jpeg, .webp) já salvos pelo Playwright, com caminhos absolutos acessíveis
            ao servidor Python e dentro da pasta autorizada de capturas. Não inventar caminhos nem enviar URLs.

    Retorno:
        Resumo com o caminho do relatório '.md' salvo, prints copiados e eventuais avisos.
    """

    status_normalizado = status.strip().upper()
    if status_normalizado not in STATUS_VALIDOS:
        permitidos = ", ".join(STATUS_VALIDOS)
        return (
            f"Erro de validação: status '{status}' inválido. "
            f"Use apenas um destes valores: {permitidos}."
        )

    objeto_limpo = _normalizar_segmento(objeto_teste)
    if not objeto_limpo:
        return "Erro de validação: 'objeto_teste' não pode ficar vazio ou sem caracteres válidos."

    cenario_limpo = _normalizar_segmento(nome_cenario)
    if not cenario_limpo:
        return "Erro de validação: 'nome_cenario' não pode ficar vazio ou sem caracteres válidos."

    # Valida antes de criar qualquer pasta ou relatório.
    campos = {
        "url_ou_sistema": url_ou_sistema,
        "passos_executados": passos_executados,
        "resultado_esperado": resultado_esperado,
        "resultado_obtido": resultado_obtido,
    }
    for campo, valor in campos.items():
        if not valor.strip():
            return f"Erro de validação: '{campo}' é obrigatório."

    # Impede que campos do cabeçalho insiram outras linhas de metadados.
    for campo, valor in {
        "objeto_teste": objeto_teste,
        "nome_cenario": nome_cenario,
        "url_ou_sistema": url_ou_sistema,
    }.items():
        if len(valor.splitlines()) != 1 or any(c in valor for c in "\r\n"):
            return f"Erro de validação: '{campo}' deve ocupar uma única linha."

    pasta_cenario = PASTA_BASE / objeto_limpo / cenario_limpo
    pasta_cenario.mkdir(parents=True, exist_ok=True)

    agora = datetime.now()
    carimbo_data_hora = agora.strftime("%Y%m%d_%H%M%S_%f")
    codigo_execucao = uuid.uuid4().hex[:6]
    prefixo_execucao = f"{carimbo_data_hora}_{codigo_execucao}"

    prints_salvos: list[str] = []
    avisos_prints: list[str] = []

    if caminhos_prints:
        for indice, caminho_str in enumerate(caminhos_prints, start=1):
            try:
                origem = Path(caminho_str).expanduser()
                if not origem.is_absolute():
                    avisos_prints.append(
                        f"Evidência {indice}: caminho de print deve ser absoluto."
                    )
                    continue

                origem = origem.resolve()
                if PASTA_PRINTS_AUTORIZADA is None:
                    avisos_prints.append(f"Evidência {indice}: pasta autorizada de prints não configurada corretamente.")
                    continue
                if not origem.is_relative_to(PASTA_PRINTS_AUTORIZADA):
                    avisos_prints.append(f"Evidência {indice}: Print fora da pasta autorizada.")
                    continue

                extensao = origem.suffix.lower()
                if extensao not in EXTENSOES_IMAGEM_VALIDAS:
                    avisos_prints.append(
                        f"Evidência {indice}: formato de imagem não suportado. "
                        f"Use {', '.join(EXTENSOES_IMAGEM_VALIDAS)}."
                    )
                    continue

                if not origem.is_file():
                    avisos_prints.append(f"Evidência {indice}: arquivo de print não encontrado.")
                    continue

                nome_print_destino = f"{prefixo_execucao}_evidencia_{indice}{extensao}"
                destino = pasta_cenario / nome_print_destino
                shutil.copy2(origem, destino)
                prints_salvos.append(nome_print_destino)
            except (OSError, ValueError, RuntimeError) as erro:
                # Uma falha de evidência não deve apagar o resultado do teste.
                avisos_prints.append(f"Evidência {indice}: Não foi possível copiar ({type(erro).__name__}).")

    if prints_salvos:
        secao_prints = "\n".join(f"- `{nome_arq}`" for nome_arq in prints_salvos)
    else:
        secao_prints = "- Nenhum print anexado nesta execução."

    secao_avisos = (
        "\n## Avisos sobre prints\n" + "\n".join(f"- {aviso}" for aviso in avisos_prints) + "\n"
        if avisos_prints else ""
    )

    conteudo = (
        f"# Relatório de Teste: {nome_cenario}\n\n"
        f"- **Objeto de Teste:** {objeto_teste} (`{objeto_limpo}`)\n"
        f"- **Cenário:** {nome_cenario} (`{cenario_limpo}`)\n"
        f"- **Data/Hora:** {agora.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"- **Alvo (URL/Sistema):** {url_ou_sistema}\n"
        f"- **Status:** {status_normalizado}\n\n"
        f"## Passos Executados\n{passos_executados}\n\n"
        f"## Resultado Esperado\n{resultado_esperado}\n\n"
        f"## Resultado Obtido\n{resultado_obtido}\n\n"
        f"{TITULO_EVIDENCIAS}\n{secao_prints}\n"
        f"{secao_avisos}"
    )

    nome_relatorio = f"{prefixo_execucao}_relatorio.md"
    arquivo_relatorio = pasta_cenario / nome_relatorio
    arquivo_relatorio.write_text(conteudo, encoding="utf-8")

    resposta = [
        f"Relatório salvo com sucesso em: {arquivo_relatorio}",
        f"Subpasta do cenário: {pasta_cenario}",
        f"Status registrado: {status_normalizado}",
        f"Prints copiados: {len(prints_salvos)}",
        f"Avisos de evidência: {len(avisos_prints)}",
    ]
    if avisos_prints:
        resposta.append("Avisos sobre prints:")
        resposta.extend(f"- {aviso}" for aviso in avisos_prints)

    return "\n".join(resposta)

@mcp.tool()
def listar_relatorios(objeto_teste: str | None = None, nome_cenario: str | None = None) -> str:
    """Lista os relatórios '.md' salvos, com filtro opcional por objeto de teste e/ou cenário.

    Parâmetros:
        objeto_teste: Filtro opcional pelo nome do sistema/objeto de teste.
        nome_cenario: Filtro opcional pelo nome do cenário.

    Retorno:
        Lista dos caminhos relativos dos relatórios encontrados ou mensagem amigável.
    """
    objeto = _normalizar_segmento(objeto_teste) if objeto_teste is not None else None
    cenario = _normalizar_segmento(nome_cenario) if nome_cenario is not None else None
    if objeto == "" or cenario == "":
        return "Erro de validação: filtro de objeto ou cenário inválido."

    arquivos = []
    for arq in _arquivos_relatorio():
        partes = arq.relative_to(PASTA_BASE).parts
        if objeto is not None and partes[0] != objeto:
            continue
        if cenario is not None and partes[1] != cenario:
            continue
        arquivos.append(arq)

    if not arquivos:
        return "Nenhum relatório de execução encontrado para os filtros informados."

    return "\n".join(f"- {arq.relative_to(PASTA_BASE).as_posix()}" for arq in arquivos)

@mcp.tool()
def analisar_relatorios(
    objeto_teste: str | None = None,
    nome_cenario: str | None = None,
    status: str | None = None,
    mes_ano: str | None = None,
    termo_busca: str | None = None,
) -> str:
    """Filtra e consolida métricas dos relatórios salvos (contagens por status, taxa de aprovação e lista).

    Quando usar:
        - Quando forem solicitadas métricas ou resumos (ex.: 'quantos testes aprovados/reprovados
          tivemos esse mês?', 'quais testes do SauceDemo falharam?', 'resumo do cenário login').

    Parâmetros:
        objeto_teste: Filtra pelo sistema/objeto testado (ex.: 'SauceDemo').
        nome_cenario: Filtra pelo cenário (ex.: 'Teste de Login').
        status: Filtra por status ('APROVADO', 'REPROVADO', 'BLOQUEADO' ou 'EM_ANALISE').
        mes_ano: Filtra por mês/ano no formato 'YYYY-MM' (ex.: '2026-12').
        termo_busca: Filtra relatórios que contenham uma palavra/frase específica no texto.

    Retorno:
        Resumo quantitativo por status, percentual de aprovação e listagem dos testes filtrados.
    """
    status_filtro: str | None = None
    if status is not None:
        status_filtro = status.strip().upper()
        if status_filtro not in STATUS_VALIDOS:
            return f"Erro de validação: status '{status}' inválido. Use: {', '.join(STATUS_VALIDOS)}."

    objeto_filtro = _normalizar_segmento(objeto_teste) if objeto_teste is not None else None
    cenario_filtro = _normalizar_segmento(nome_cenario) if nome_cenario is not None else None
    mes_filtro = mes_ano.strip() if mes_ano is not None else None
    termo_filtro = termo_busca.strip().lower() if termo_busca is not None else None
    if objeto_filtro == "" or cenario_filtro == "" or termo_filtro == "":
        return "Erro de validação: filtro de objeto, cenário ou termo inválido."
    if mes_filtro is not None:
        if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", mes_filtro) or mes_filtro[:4] == "0000":
            return "Erro de validação: 'mes_ano' deve estar no formato YYYY-MM, com mês válido."

    arquivos = _arquivos_relatorio()
    if not arquivos:
        return "Nenhum relatório de execução encontrado para analisar."

    filtrados: list[dict[str, str]] = []
    for arq in arquivos:
        dados = _extrair_metadados_relatorio(arq)

        if objeto_filtro and dados["objeto_pasta"] != objeto_filtro:
            continue
        if cenario_filtro and dados["cenario_pasta"] != cenario_filtro:
            continue
        if status_filtro and dados["status"] != status_filtro:
            continue
        if mes_filtro and dados["mes_ano"] != mes_filtro:
            continue
        if termo_filtro and termo_filtro not in dados["conteudo_completo"].lower():
            continue

        filtrados.append(dados)

    if not filtrados:
        return "Nenhum relatório corresponde aos filtros informados."

    contagem = {st: 0 for st in STATUS_VALIDOS}
    outros = 0
    for item in filtrados:
        st = item["status"]
        if st in contagem:
            contagem[st] += 1
        else:
            outros += 1

    total = len(filtrados)
    taxa_aprovacao = (contagem["APROVADO"] / total) * 100

    linhas = [
        "## Resumo da Análise de Testes",
        f"- **Total de execuções encontradas:** {total}",
        f"- **APROVADO:** {contagem['APROVADO']}",
        f"- **REPROVADO:** {contagem['REPROVADO']}",
        f"- **BLOQUEADO:** {contagem['BLOQUEADO']}",
        f"- **EM_ANALISE:** {contagem['EM_ANALISE']}",
        f"- **Status desconhecido:** {outros}",
        f"- **Taxa de aprovação no recorte:** {taxa_aprovacao:.1f}%",
        "- Critério: aprovados / total de execuções do recorte (inclui os demais status).",
        "",
        "## Execuções Correspondentes",
    ]

    for item in filtrados:
        linhas.append(
            f"- [{item['status']}] {item['data_hora']} | {item['objeto_pasta']}/{item['cenario_pasta']} "
            f"-> `{item['caminho_relativo']}`"
        )

    return "\n".join(linhas)

@mcp.tool()
def ler_relatorio_detalhado(caminho_relativo: str) -> str:
    """Lê o conteúdo completo de um relatório específico e verifica se os prints existem na pasta.

    Parâmetros:
        caminho_relativo: Caminho relativo dentro de 'relatorios_testes', conforme retornado por
            'listar_relatorios' ou 'analisar_relatorios' (ex.: 'saucedemo/teste_de_login/20261201_..._relatorio.md').

    Retorno:
        Conteúdo completo do relatório e verificação da existência dos arquivos de evidência.
    """
    if not PASTA_BASE.exists():
        return "A pasta de relatórios ainda não existe."

    # Aceita apenas caminhos relativos para arquivos de relatório gerados pelo servidor.
    relativo = Path(caminho_relativo)
    if (relativo.is_absolute() or len(relativo.parts) != 3
            or ".." in relativo.parts or not PADRAO_RELATORIO.fullmatch(relativo.name)):
        return "Erro de validação: informe um caminho relativo de relatório válido."

    base_resolvida = PASTA_BASE.resolve()
    alvo = (PASTA_BASE / relativo).resolve()
    if base_resolvida not in alvo.parents or not alvo.is_file():
        return f"Erro: relatório '{caminho_relativo}' não encontrado dentro de 'relatorios_testes'."

    conteudo = alvo.read_text(encoding="utf-8")
    pasta_cenario = alvo.parent

    # Audita exclusivamente a última seção de evidências escrita pelo servidor,
    # ignorando listas de arquivos que apareçam nos passos ou resultados.
    prints_verificados: list[str] = []
    prefixo = relativo.name.removesuffix("_relatorio.md")
    padrao_evidencia = re.compile(
        re.escape(prefixo) + r"_evidencia_[0-9]+\.(?:png|jpg|jpeg|webp)"
    )
    _, separador, secao = conteudo.rpartition("\n" + TITULO_EVIDENCIAS + "\n")
    if separador:
        for linha in secao.splitlines():
            linha_s = linha.strip()
            if linha_s.startswith("## "):
                break
            if linha_s.startswith("- `") and linha_s.endswith("`"):
                nome_arquivo = linha_s[3:-1]
                if not padrao_evidencia.fullmatch(nome_arquivo):
                    prints_verificados.append(f"- {nome_arquivo}: REFERÊNCIA INVÁLIDA")
                    continue
                evidencia = pasta_cenario / nome_arquivo
                existe = evidencia.is_file() and evidencia.resolve().parent == pasta_cenario
                status_arq = "OK (arquivo presente na pasta)" if existe else "AUSENTE (arquivo não encontrado)"
                prints_verificados.append(f"- {nome_arquivo}: {status_arq}")

    rodape = "\n\n---\n### Auditoria de Evidências na Pasta\n"
    rodape += "\n".join(prints_verificados) if prints_verificados else "- Nenhuma evidência registrada para verificar."

    return conteudo + rodape


# 5. INICIALIZAÇÃO DO SERVIDOR

if __name__ == "__main__":
    mcp.run(transport="stdio")