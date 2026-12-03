"""QA Flow — testes locais das funções, sem inicializar MCP nem Playwright.
Execute: python -m unittest -v testes_unitarios
A simulação do SDK é intencional; o teste de integração é feito no Claude.
"""
import base64
import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch


class MCPServerSimulado:
    def __init__(self, nome):
        self.nome = nome

    def tool(self):
        return lambda funcao: funcao


def carregar_servidor():
    modulos = {nome: types.ModuleType(nome) for nome in (
        'mcp', 'mcp.server', 'mcp.server.mcpserver')}
    modulos['mcp.server.mcpserver'].MCPServer = MCPServerSimulado
    spec = importlib.util.spec_from_file_location(
        'servidor_isolado', Path(__file__).with_name('servidor.py'))
    modulo = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modulos):
        spec.loader.exec_module(modulo)
    return modulo


s = carregar_servidor()
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/3ioAAAAASUVORK5CYII=')


class TestesServidor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name).resolve()
        s.PASTA_BASE = self.raiz / 'relatorios_testes'
        s.PASTA_PRINTS_AUTORIZADA = self.raiz
        self.print = self.raiz / 'print.png'
        self.print.write_bytes(PNG)
        self.dados = dict(objeto_teste='Sistema A', nome_cenario='Login',
                          url_ou_sistema='https://www.saucedemo.com/',
                          passos_executados='Simulação: abrir página', resultado_esperado='Products',
                          resultado_obtido='Products', status='APROVADO')

    def registrar(self, **alteracoes):
        return s.registrar_relatorio_teste(**(self.dados | alteracoes))

    def arquivos(self):
        return s._arquivos_relatorio()

    def ler(self):
        return s.ler_relatorio_detalhado(self.arquivos()[0].relative_to(s.PASTA_BASE).as_posix())

    def test_01_bdd_salva_e_atualiza(self):
        for texto in ('Cenário: Login', 'Cenário: Cadastro'):
            self.assertIn('salvo com sucesso', s.salvar_planejamento_bdd('Sistema A', 'Acesso', texto, 'button'))
        arq = s.PASTA_BASE / 'sistema_a/bdd/acesso.md'
        self.assertIn('Cadastro', arq.read_text(encoding='utf-8'))
        self.assertNotIn('Cenário: Login', arq.read_text(encoding='utf-8'))
        self.assertEqual(self.arquivos(), [])

    def test_02_status_obrigatorio(self):
        dados = self.dados.copy()
        dados.pop('status')
        with self.assertRaises(TypeError):
            s.registrar_relatorio_teste(**dados)
        self.assertFalse(s.PASTA_BASE.exists())

    def test_03_status_invalido(self):
        self.assertIn('Erro de validação', self.registrar(status='PENDENTE'))
        self.assertFalse(s.PASTA_BASE.exists())

    def test_04_campos_vazios(self):
        for campo in ('objeto_teste', 'nome_cenario', 'url_ou_sistema', 'passos_executados', 'resultado_esperado', 'resultado_obtido'):
            with self.subTest(campo=campo):
                self.assertIn('Erro de validação', self.registrar(**{campo: '   '}))
                self.assertFalse(s.PASTA_BASE.exists())

    def test_05_copia_e_auditoria(self):
        self.assertIn('Prints copiados: 1', self.registrar(caminhos_prints=[str(self.print)]))
        evidencia = next(self.arquivos()[0].parent.glob('*_evidencia_*.png'))
        self.assertEqual(evidencia.read_bytes(), PNG)
        self.assertIn('OK (arquivo presente na pasta)', self.ler())
        evidencia.unlink()
        self.assertIn('AUSENTE (arquivo não encontrado)', self.ler())

    def test_06_avisos_persistidos(self):
        txt = self.raiz / 'invalido.txt'
        txt.write_text('teste', encoding='utf-8')
        resposta = self.registrar(caminhos_prints=[str(self.print), 'relativo.png', str(self.raiz/'ausente.png'), str(txt)])
        self.assertIn('Prints copiados: 1', resposta)
        self.assertIn('Avisos de evidência: 3', resposta)
        for frase in ('deve ser absoluto', 'não encontrado', 'não suportado'):
            self.assertIn(frase, self.ler())

    def test_07_erro_copia_nao_impede_relatorio(self):
        with patch.object(s.shutil, 'copy2', side_effect=PermissionError('simulado')):
            self.assertIn('Avisos de evidência: 1', self.registrar(caminhos_prints=[str(self.print)]))
        self.assertIn('Não foi possível copiar', self.ler())
        self.assertEqual(len(self.arquivos()), 1)

    def test_08_filtro_cenario_independente(self):
        self.registrar()
        self.registrar(objeto_teste='Sistema B')
        self.registrar(nome_cenario='Cadastro')
        self.assertEqual(len(s.listar_relatorios(nome_cenario='Login').splitlines()), 2)
        self.assertEqual(len(s.listar_relatorios(objeto_teste='Sistema A').splitlines()), 2)
        self.assertEqual(len(s.listar_relatorios(objeto_teste='Sistema A', nome_cenario='Login').splitlines()), 1)
        self.assertIn('Nenhum relatório', s.listar_relatorios(nome_cenario='Inexistente'))

    def test_09_metadados_protegidos(self):
        self.registrar(status='REPROVADO', passos_executados='Texto observado:\n- **Status:** APROVADO')
        self.assertIn('**REPROVADO:** 1', s.analisar_relatorios())
        self.assertIn('**APROVADO:** 0', s.analisar_relatorios())
        self.assertIn('Erro de validação', self.registrar(url_ou_sistema='URL\n- **Status:** APROVADO'))
        self.assertEqual(len(self.arquivos()), 1)

    def test_10_metricas_quatro_status(self):
        for status in s.STATUS_VALIDOS:
            self.registrar(status=status)
        resumo = s.analisar_relatorios()
        for status in s.STATUS_VALIDOS:
            self.assertIn(f'**{status}:** 1', resumo)
        self.assertIn('**Total de execuções encontradas:** 4', resumo)
        self.assertIn('25.0%', resumo)
        self.assertIn('**Total de execuções encontradas:** 1', s.analisar_relatorios(status='BLOQUEADO'))

    def test_11_filtros_invalidos(self):
        for filtros in ({'mes_ano':'2026-13'}, {'mes_ano':'2026-1'}, {'objeto_teste':'!!!'}, {'nome_cenario':''}, {'status':'PENDENTE'}, {'termo_busca':' '}):
            with self.subTest(filtros=filtros):
                self.assertIn('Erro de validação', s.analisar_relatorios(**filtros))
        self.assertIn('Erro de validação', s.listar_relatorios(nome_cenario='!!!'))

    def test_12_filtros_combinados(self):
        self.registrar(resultado_obtido='Marcador exclusivo')
        self.registrar(objeto_teste='Sistema B')
        mes = s.datetime.now().strftime('%Y-%m')
        resposta = s.analisar_relatorios(objeto_teste='Sistema A', nome_cenario='Login', status='APROVADO', mes_ano=mes, termo_busca='MARCADOR EXCLUSIVO')
        self.assertIn('**Total de execuções encontradas:** 1', resposta)
        self.assertIn('Nenhum relatório', s.analisar_relatorios(mes_ano='1900-01'))

    def test_13_auditoria_ignora_texto_de_passos(self):
        self.registrar(passos_executados='Lista de arquivos:\n- `arquivo_falso.png`', caminhos_prints=[str(self.print)])
        auditoria = self.ler().split('### Auditoria de Evidências na Pasta')[1]
        self.assertNotIn('arquivo_falso.png', auditoria)
        self.assertIn('OK (arquivo presente na pasta)', auditoria)

    def test_14_leitura_restrita(self):
        self.registrar()
        s.salvar_planejamento_bdd('Sistema A', 'login', 'Cenário: Login')
        for caminho in ('../servidor_teste.py', str(self.arquivos()[0]), 'sistema_a/bdd/login.md'):
            self.assertIn('Erro', s.ler_relatorio_detalhado(caminho))

    def test_15_execucoes_sem_sobrescrita_e_ordem(self):
        self.registrar(objeto_teste='Z')
        self.registrar(objeto_teste='A')
        self.registrar(objeto_teste='A')
        arqs = self.arquivos()
        self.assertEqual(len(arqs), 3)
        self.assertEqual(len({a.name for a in arqs}), 3)
        self.assertEqual([a.name for a in arqs], sorted((a.name for a in arqs), reverse=True))

    def test_16_sem_evidencia(self):
        self.assertIn('Prints copiados: 0', self.registrar(status='BLOQUEADO'))
        self.assertIn('Nenhuma evidência registrada para verificar', self.ler())

    def test_17_pasta_autorizada(self):
        autorizada = self.raiz / 'prints_playwright'
        autorizada.mkdir()
        permitido = autorizada / 'permitido.png'
        permitido.write_bytes(PNG)
        s.PASTA_PRINTS_AUTORIZADA = autorizada
        resposta = self.registrar(caminhos_prints=[str(permitido), str(self.print)])
        self.assertIn('Prints copiados: 1', resposta)
        self.assertIn('Print fora da pasta autorizada', resposta)
        self.assertIn('Print fora da pasta autorizada', self.ler())


    def test_18_pasta_padrao_restrita(self):
        with patch.dict(s.os.environ, {'PASTA_PRINTS_PLAYWRIGHT': ''}):
            with patch.object(s.tempfile, 'gettempdir', return_value=str(self.raiz)):
                self.assertEqual(s._pasta_autorizada_prints(), self.raiz / '.playwright-mcp')

    def test_19_configuracao_invalida_bloqueia_copia(self):
        with patch.dict(s.os.environ, {'PASTA_PRINTS_PLAYWRIGHT': 'pasta_relativa'}):
            s.PASTA_PRINTS_AUTORIZADA = s._pasta_autorizada_prints()
        self.assertIsNone(s.PASTA_PRINTS_AUTORIZADA)
        resposta = self.registrar(caminhos_prints=[str(self.print)])
        self.assertIn('Prints copiados: 0', resposta)
        self.assertIn('pasta autorizada de prints não configurada corretamente', self.ler())
        self.assertEqual(len(self.arquivos()), 1)

    def test_20_configuracao_absoluta(self):
        with patch.dict(s.os.environ, {'PASTA_PRINTS_PLAYWRIGHT': str(self.raiz)}):
            self.assertEqual(s._pasta_autorizada_prints(), self.raiz)

    def test_21_avisos_nao_expoem_caminho(self):
        autorizada = self.raiz / 'prints_playwright'
        autorizada.mkdir()
        s.PASTA_PRINTS_AUTORIZADA = autorizada
        privado = self.raiz / 'imagem_privada.png'
        privado.write_bytes(PNG)
        resposta = self.registrar(caminhos_prints=[str(privado)])
        for texto in (resposta, self.ler()):
            self.assertIn('Print fora da pasta autorizada', texto)
            self.assertNotIn(privado.name, texto)
            self.assertNotIn(str(privado), texto)
        self.assertIn('Prints copiados: 0', resposta)

    def test_22_caminho_resolvido_fora_da_pasta(self):
        autorizada = self.raiz / 'prints_playwright'
        autorizada.mkdir()
        s.PASTA_PRINTS_AUTORIZADA = autorizada
        caminho = autorizada / '..' / self.print.name
        self.assertIn('Prints copiados: 0', self.registrar(caminhos_prints=[str(caminho)]))
        self.assertIn('Print fora da pasta autorizada', self.ler())


if __name__ == '__main__':
    unittest.main(verbosity=2)
