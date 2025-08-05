#!/usr/bin/env python3
"""
Script para testar se os prompts de quesitos variáveis estão funcionando corretamente.
"""

import sys
import yaml
from pathlib import Path

def test_prompts_quesitos():
    """Testa o carregamento dos prompts de quesitos variáveis."""
    
    config_base = Path('src/subjective_question_generation/question_config')
    
    print('🔍 TESTANDO CARREGAMENTO DOS PROMPTS DE QUESITOS:')
    print('=' * 60)
    
    # Lista de arquivos para testar
    arquivos_teste = [
        ('Padrão', config_base / 'padrao' / 'prompts.yaml'),
        ('Parecer', config_base / 'parecer' / 'prompts.yaml'),
        ('Contestação', config_base / 'peca' / 'contestacao' / 'prompts.yaml'),
        ('Petição Inicial', config_base / 'peca' / 'peticao_inicial' / 'prompts.yaml'),
        ('Recurso Especial', config_base / 'peca' / 'recurso_especial' / 'prompts.yaml'),
        ('Recurso Extraordinário', config_base / 'peca' / 'recurso_extraordinario' / 'prompts.yaml'),
    ]
    
    resultados = []
    
    for nome, arquivo in arquivos_teste:
        print(f'\n📂 Testando: {nome}')
        print(f'   Arquivo: {arquivo}')
        
        try:
            if not arquivo.exists():
                print(f'   ❌ Arquivo não encontrado!')
                resultados.append((nome, False, 'Arquivo não encontrado'))
                continue
                
            with open(arquivo, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            prompt_quesitos = data.get('gerar_quesitos_variaveis', '')
            
            if not prompt_quesitos:
                print(f'   ❌ Chave gerar_quesitos_variaveis não encontrada!')
                resultados.append((nome, False, 'Chave não encontrada'))
                continue
            
            print(f'   ✅ Prompt carregado: {len(prompt_quesitos)} chars')
            
            # Verificar se contém formato JSON
            if 'json' in prompt_quesitos.lower() and '```json' in prompt_quesitos:
                print(f'   📝 Contém formato JSON ✓')
                resultados.append((nome, True, f'{len(prompt_quesitos)} chars'))
            else:
                print(f'   ⚠️  Prompt existe mas não contém formato JSON adequado')
                resultados.append((nome, False, 'Sem formato JSON'))
                
        except Exception as e:
            print(f'   ❌ Erro: {e}')
            resultados.append((nome, False, str(e)))
    
    # Resumo final
    print('\n' + '=' * 60)
    print('📊 RESUMO DOS TESTES:')
    print('=' * 60)
    
    sucessos = 0
    for nome, sucesso, detalhe in resultados:
        status = '✅' if sucesso else '❌'
        print(f'{status} {nome:<20} - {detalhe}')
        if sucesso:
            sucessos += 1
    
    print(f'\n🎯 RESULTADO: {sucessos}/{len(resultados)} arquivos com prompts válidos')
    
    if sucessos == len(resultados):
        print('🎉 TODOS OS PROMPTS ESTÃO FUNCIONANDO!')
        return True
    else:
        print('⚠️  ALGUNS PROMPTS PRECISAM DE CORREÇÃO')
        return False

if __name__ == '__main__':
    test_prompts_quesitos() 