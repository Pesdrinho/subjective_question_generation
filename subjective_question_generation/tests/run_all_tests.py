"""
Script para executar todos os testes e gerar relatório de produção.

Este script executa a suíte completa de testes e gera um relatório
detalhado sobre a prontidão do sistema para produção.
"""

import pytest
import sys
import os
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

# Adicionar o diretório src ao path
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.insert(0, str(src_dir))

# Definir diretório de logs
LOGS_DIR = current_dir / "logs" / "tests_logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

class TestReportGenerator:
    """Gerador de relatórios de teste para produção."""
    
    def __init__(self):
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "environment": "test",
            "test_suites": {},
            "summary": {},
            "production_readiness": {},
            "recommendations": []
        }
    
    def run_test_suite(self, test_file: str, description: str) -> Dict[str, Any]:
        """
        Executa uma suíte de testes específica.
        
        Args:
            test_file: Arquivo de teste a ser executado
            description: Descrição da suíte de testes
            
        Returns:
            Resultados da execução
        """
        print(f"\n🧪 EXECUTANDO: {description}")
        print(f"📁 Arquivo: {test_file}")
        print("="*50)
        
        start_time = time.time()
        
        # Definir caminho do arquivo de log XML para a pasta de logs
        suite_name = Path(test_file).stem
        junitxml_path = LOGS_DIR / f"{suite_name}_results.xml"

        # Executar pytest e capturar resultado
        result = pytest.main([
            test_file,
            "-v",
            "--tb=short",
            "--disable-warnings",
            f"--junitxml={junitxml_path}"
        ])
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Determinar status
        status = "PASS" if result == 0 else "FAIL"
        
        suite_result = {
            "file": test_file,
            "description": description,
            "status": status,
            "duration": round(duration, 2),
            "exit_code": result
        }
        
        # Adicionar aos resultados
        self.results["test_suites"][suite_name] = suite_result
        
        print(f"✅ Status: {status}")
        print(f"⏱️  Duração: {duration:.2f}s")
        
        return suite_result
    
    def analyze_production_readiness(self):
        """Analisa a prontidão para produção baseada nos resultados."""
        total_suites = len(self.results["test_suites"])
        passed_suites = sum(1 for suite in self.results["test_suites"].values() 
                           if suite["status"] == "PASS")
        failed_suites = total_suites - passed_suites
        
        # Calcular score geral
        pass_rate = passed_suites / total_suites if total_suites > 0 else 0
        
        # Determinar status de produção
        if pass_rate >= 0.95:
            production_status = "READY"
            confidence = "HIGH"
        elif pass_rate >= 0.80:
            production_status = "MOSTLY_READY"
            confidence = "MEDIUM"
        elif pass_rate >= 0.60:
            production_status = "NEEDS_WORK"
            confidence = "LOW"
        else:
            production_status = "NOT_READY"
            confidence = "VERY_LOW"
        
        self.results["production_readiness"] = {
            "status": production_status,
            "confidence": confidence,
            "pass_rate": round(pass_rate, 3),
            "total_suites": total_suites,
            "passed_suites": passed_suites,
            "failed_suites": failed_suites
        }
        
        # Gerar recomendações
        self._generate_recommendations()
    
    def _generate_recommendations(self):
        """Gera recomendações baseadas nos resultados."""
        readiness = self.results["production_readiness"]
        
        if readiness["status"] == "READY":
            self.results["recommendations"] = [
                "🎉 Sistema pronto para produção!",
                "✅ Todos os testes críticos passaram",
                "🔄 Considere executar testes de carga adicionais",
                "📊 Configure monitoramento em produção"
            ]
        elif readiness["status"] == "MOSTLY_READY":
            self.results["recommendations"] = [
                "⚠️  Sistema quase pronto para produção",
                "🔍 Revisar testes falhando antes do deploy",
                "🛠️  Corrigir problemas menores identificados",
                "🔄 Re-executar testes após correções"
            ]
        elif readiness["status"] == "NEEDS_WORK":
            self.results["recommendations"] = [
                "🚧 Sistema precisa de melhorias antes da produção",
                "❌ Corrigir testes críticos falhando",
                "🔧 Revisar arquitetura e implementação",
                "🧪 Executar testes adicionais após correções"
            ]
        else:
            self.results["recommendations"] = [
                "🚨 Sistema NÃO está pronto para produção",
                "❌ Múltiplos testes críticos falhando",
                "🛑 NÃO fazer deploy até correções",
                "🔧 Revisar completamente o sistema"
            ]
        
        # Adicionar recomendações específicas por suíte falhando
        for suite_name, suite_result in self.results["test_suites"].items():
            if suite_result["status"] == "FAIL":
                self.results["recommendations"].append(
                    f"🔴 Corrigir falhas em: {suite_result['description']}"
                )
    
    def generate_report(self) -> str:
        """Gera relatório final formatado."""
        report = []
        
        # Cabeçalho
        report.append("="*80)
        report.append("🚀 RELATÓRIO DE PRONTIDÃO PARA PRODUÇÃO")
        report.append("   Sistema de Geração de Questões Jurídicas")
        report.append("="*80)
        
        # Timestamp
        report.append(f"📅 Data/Hora: {self.results['timestamp']}")
        
        # Resumo geral
        readiness = self.results["production_readiness"]
        report.append(f"\n📊 RESUMO GERAL:")
        report.append(f"   Status: {readiness['status']}")
        report.append(f"   Confiança: {readiness['confidence']}")
        report.append(f"   Taxa de Sucesso: {readiness['pass_rate']:.1%}")
        report.append(f"   Suítes Totais: {readiness['total_suites']}")
        report.append(f"   Suítes OK: {readiness['passed_suites']}")
        report.append(f"   Suítes Falhas: {readiness['failed_suites']}")
        
        # Detalhes por suíte
        report.append(f"\n🧪 DETALHES DOS TESTES:")
        for suite_name, suite_result in self.results["test_suites"].items():
            status_icon = "✅" if suite_result["status"] == "PASS" else "❌"
            report.append(f"   {status_icon} {suite_result['description']}")
            report.append(f"      Arquivo: {suite_result['file']}")
            report.append(f"      Status: {suite_result['status']}")
            report.append(f"      Duração: {suite_result['duration']}s")
        
        # Recomendações
        report.append(f"\n💡 RECOMENDAÇÕES:")
        for rec in self.results["recommendations"]:
            report.append(f"   {rec}")
        
        # Rodapé
        report.append(f"\n{'='*80}")
        report.append("🔧 Para executar testes individuais:")
        report.append("   pytest tests/test_crews_integration.py -v")
        report.append("   pytest tests/test_state_validation.py -v")
        report.append("   pytest tests/test_flow_manager.py -v")
        report.append("   pytest tests/test_api_endpoints.py -v")
        report.append("="*80)
        
        return "\n".join(report)
    
    def save_report(self, filename: str = None):
        """Salva relatório em arquivo."""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"production_readiness_report_{timestamp}.txt"
        
        # Salvar na pasta de logs
        txt_path = LOGS_DIR / filename
        report_content = self.generate_report()
        
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        # Salvar dados JSON também
        json_filename = filename.replace('.txt', '.json')
        json_path = LOGS_DIR / json_filename
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        return str(txt_path), str(json_path)

def main():
    """Função principal para executar todos os testes."""
    print("🚀 INICIANDO ANÁLISE DE PRONTIDÃO PARA PRODUÇÃO")
    print("   Sistema de Geração de Questões Jurídicas")
    print("="*50)
    
    # Verificar se estamos no diretório correto
    tests_dir = Path(__file__).parent
    if not tests_dir.exists():
        print(f"❌ Diretório de testes não encontrado: {tests_dir}")
        sys.exit(1)
    
    # Mudar para o diretório de testes
    os.chdir(tests_dir)
    
    # Criar gerador de relatórios
    reporter = TestReportGenerator()
    
    # Definir suítes de teste
    test_suites = [
        ("conftest.py", "🔧 Configurações e Fixtures"),
        ("test_crews_integration.py", "🤖 Integração das Crews com Conditional Tasks"),
        ("test_state_validation.py", "🔍 Validação de Estados do Fluxo"),
        ("test_flow_manager.py", "⚡ Gerenciador de Fluxo Principal"),
        ("test_api_endpoints.py", "🌐 Endpoints da API REST")
    ]
    
    # Executar cada suíte
    total_start_time = time.time()
    
    for test_file, description in test_suites:
        if Path(test_file).exists():
            try:
                reporter.run_test_suite(test_file, description)
            except Exception as e:
                print(f"❌ Erro ao executar {test_file}: {e}")
                # Adicionar resultado de falha
                suite_name = Path(test_file).stem
                reporter.results["test_suites"][suite_name] = {
                    "file": test_file,
                    "description": description,
                    "status": "ERROR",
                    "duration": 0,
                    "exit_code": -1,
                    "error": str(e)
                }
        else:
            print(f"⚠️  Arquivo de teste não encontrado: {test_file}")
    
    total_duration = time.time() - total_start_time
    
    # Analisar prontidão para produção
    print(f"\n🔍 ANALISANDO PRONTIDÃO PARA PRODUÇÃO...")
    reporter.analyze_production_readiness()
    
    # Gerar e exibir relatório
    print(f"\n📋 GERANDO RELATÓRIO...")
    report_content = reporter.generate_report()
    print("\n" + report_content)
    
    # Salvar relatório
    try:
        txt_file, json_file = reporter.save_report()
        print(f"\n💾 RELATÓRIOS SALVOS:")
        print(f"   📄 Texto: {txt_file}")
        print(f"   📊 JSON: {json_file}")
    except Exception as e:
        print(f"⚠️  Erro ao salvar relatório: {e}")
    
    # Estatísticas finais
    print(f"\n⏱️  TEMPO TOTAL: {total_duration:.2f}s")
    
    # Determinar código de saída
    readiness_status = reporter.results["production_readiness"]["status"]
    if readiness_status in ["READY", "MOSTLY_READY"]:
        print("🎉 SISTEMA APROVADO PARA PRODUÇÃO!")
        sys.exit(0)
    else:
        print("🚨 SISTEMA REQUER CORREÇÕES ANTES DA PRODUÇÃO!")
        sys.exit(1)

if __name__ == "__main__":
    main() 