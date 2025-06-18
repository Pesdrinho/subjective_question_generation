# Subjective Question Generation

Sistema de geração de questões subjetivas utilizando IA para auxiliar em avaliações e estudos.

## 🚀 Git Aliases PowerShell

Este projeto inclui um sistema completo de aliases Git baseado em **funções PowerShell** para máxima produtividade no desenvolvimento.

### 📥 Instalação Rápida dos Aliases

```powershell
.\scripts\setup-git-aliases.ps1
```

**Importante:** Após a instalação, **reinicie o PowerShell** para usar os aliases.

### 🎯 Como Funciona

O sistema funciona através de funções PowerShell que são carregadas automaticamente no seu perfil. Cada "alias" é uma função que executa comandos Git específicos.

**Exemplo:** `gaa` executa `function gaa { git add --all $args }`

### 🎮 Aliases Mais Úteis

**Básicos:**
- `gst` - Status do repositório (`git status`)
- `gaa` - Adicionar todos os arquivos (`git add --all`)
- `gcc "mensagem"` - Commit com mensagem (`git commit -m`)
- `gps` - Push (`git push`)

**Workflows Avançados:**
- `gfeature <nome>` - Criar branch de feature (GitFlow)
- `gsync` - Sincronizar branches main e develop
- `gcleanup` - Limpar branches já merged
- `glg` - Log visual com gráfico

### 📚 Documentação Completa

Para ver todos os 70+ aliases disponíveis: **[README-git-aliases.md](README-git-aliases.md)**

### 🔧 Opções do Sistema

```powershell
# Instalar aliases
.\scripts\setup-git-aliases.ps1

# Reinstalar (atualizar)
.\scripts\setup-git-aliases.ps1 -Reinstall

# Remover aliases
.\scripts\setup-git-aliases.ps1 -Uninstall

# Ver lista completa (após instalação)
git-aliases
```

### 💡 Vantagens sobre Git Config Aliases

- **Inteligência:** Funções com lógica e validações
- **Flexibilidade:** Parâmetros dinâmicos com `$args`
- **Feedback Visual:** Mensagens coloridas e informativas
- **Workflows Completos:** Automação de GitFlow
- **Resolução de Conflitos:** Evita conflitos com comandos PowerShell nativos

## 🛠️ Configuração do Projeto

### Requisitos
- PowerShell 5.0+ (Windows)
- Git configurado
- Python 3.8+

### Instalação
```bash
pip install -r requirements.txt
```

## 📖 Uso

Detalhes sobre como usar o sistema de geração de questões serão documentados aqui.

## 🤝 Contribuição

1. Faça um fork do projeto
2. Crie uma branch para sua feature: `gfeature nova-funcionalidade`
3. Commit suas mudanças: `gcc "Adiciona nova funcionalidade"`
4. Push para a branch: `gps`
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT.