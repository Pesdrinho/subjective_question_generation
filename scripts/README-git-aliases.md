# 🚀 Git Aliases PowerShell

Sistema completo de aliases Git baseado em funções PowerShell para máxima produtividade no desenvolvimento.

## 📥 Instalação

### Instalação Automática
```powershell
.\scripts\setup-git-aliases.ps1
```

### Opções de Instalação
```powershell
# Instalar aliases
.\scripts\setup-git-aliases.ps1

# Reinstalar (remove e instala novamente)
.\scripts\setup-git-aliases.ps1 -Reinstall

# Remover aliases
.\scripts\setup-git-aliases.ps1 -Uninstall
```

### Verificação da Instalação
Após a instalação, **reinicie o PowerShell** e digite:
```powershell
git-aliases
```

## 🎯 Como Funciona

Este sistema funciona através de **funções PowerShell** que são carregadas automaticamente no seu perfil. Cada "alias" é na verdade uma função que executa comandos Git específicos.

**Exemplo:**
- Quando você digita `gaa`, executa a função `function gaa { git add --all $args }`
- O `$args` permite passar parâmetros adicionais, como nomes de arquivos específicos

## 📋 Lista Completa de Aliases

### 🔧 Comandos Básicos
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `gst` | `git status` | Status do repositório |
| `gs` | `git status -s` | Status resumido |
| `gco` | `git checkout` | Mudar de branch |
| `gbr` | `git branch` | Listar branches |
| `gci` | `git commit` | Fazer commit |
| `gcc` | `git commit -m` | Commit com mensagem |
| `gca` | `git commit -a -m` | Commit de tudo com mensagem |
| `gaa` | `git add --all` | Adicionar todos os arquivos |
| `ga` | `git add` | Adicionar arquivos específicos |

### 💫 Commits Avançados
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `gamend` | `git commit --amend` | Emendar último commit |
| `gamendne` | `git commit --amend --no-edit` | Emendar sem editar mensagem |
| `gfixup` | `git commit --fixup` | Commit de correção |
| `gsquash` | `git commit --squash` | Commit para squash |
| `gwip` | `git commit -m "WIP: work in progress"` | Commit de trabalho em progresso |

### 📊 Logs e Histórico
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `glg` | `git log --oneline --graph --decorate --all` | Log visual com gráfico |
| `glast` | `git log -1 HEAD` | Último commit |
| `ghist` | Log colorido com detalhes | Histórico detalhado e colorido |
| `gtree` | Log em árvore colorida | Visualização em árvore |
| `goneline` | `git log --oneline` | Log em uma linha |

### 🌿 Gestão de Branches
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `gbra` | `git branch -a` | Todas as branches (locais e remotas) |
| `gbrd` | `git branch -d` | Deletar branch |
| `gbrD` | `git branch -D` | Forçar deletar branch |
| `gbrc` | `git checkout -b` | Criar e mudar para nova branch |
| `gbrm` | `git branch -m` | Renomear branch |

### 🔄 Sincronização (Pull/Push)
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `gpl` | `git pull` | Pull básico |
| `gpush` | `git push` | Push básico |
| `gpso` | `git push origin` | Push para origin |
| `gpsom` | `git push origin main` | Push para main |
| `gpsod` | `git push origin develop` | Push para develop |
| `gpom` | `git pull origin main` | Pull da main |
| `gpod` | `git pull origin develop` | Pull da develop |
| `gpf` | `git push --force-with-lease` | Push forçado seguro |
| `gpff` | `git push --force` | Push forçado (cuidado!) |

### ↩️ Reset e Desfazer
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `gunstage` | `git reset HEAD --` | Retirar arquivos do stage |
| `gundo` | `git reset --soft HEAD~1` | Desfazer último commit (mantém mudanças) |
| `gredo` | `git reset 'HEAD@{1}'` | Refazer último reset |
| `ghard` | `git reset --hard` | Reset hard (perde mudanças) |
| `gclean` | `git reset --hard HEAD` | Limpar todas as mudanças |

### 📦 Stash (Área Temporária)
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `gsl` | `git stash list` | Listar stashes |
| `gss` | `git stash save` | Salvar stash |
| `gsp` | `git stash pop` | Aplicar e remover último stash |
| `gsa` | `git stash apply` | Aplicar stash (mantém na lista) |
| `gsd` | `git stash drop` | Remover stash específico |
| `gsc` | `git stash clear` | Limpar todos os stashes |

### 🔍 Visualização de Diferenças
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `gd` | `git diff` | Mostrar diferenças |
| `gdc` | `git diff --cached` | Diff dos arquivos em stage |
| `gds` | `git diff --stat` | Estatísticas das diferenças |
| `gdn` | `git diff --name-only` | Apenas nomes dos arquivos alterados |

### 🔀 Merge e Rebase
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `gmg` | `git merge --no-ff` | Merge sem fast-forward |
| `grb` | `git rebase` | Rebase |
| `grbi` | `git rebase -i` | Rebase interativo |
| `grbc` | `git rebase --continue` | Continuar rebase |
| `grba` | `git rebase --abort` | Abortar rebase |

### 🌐 Repositórios Remotos
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `grv` | `git remote -v` | Ver repositórios remotos |
| `gra` | `git remote add` | Adicionar remoto |
| `grr` | `git remote remove` | Remover remoto |

### 🏷️ Tags
| Alias | Comando Git | Descrição |
|-------|-------------|-----------|
| `gtl` | `git tag -l` | Listar tags |
| `gtd` | `git tag -d` | Deletar tag |
| `gta` | `git tag -a` | Criar tag anotada |

### 🛠️ Utilitários Inteligentes
| Alias | Funcionalidade | Descrição |
|-------|----------------|-----------|
| `gwhoami` | Mostra configuração do usuário | Exibe nome e email configurados |
| `gignore <tipo>` | Gera .gitignore | Baixa .gitignore online para tipo específico |

### 🚀 Workflows Avançados
| Alias | Funcionalidade | Descrição |
|-------|----------------|-----------|
| `gsync` | Sincronização automática | Atualiza main e develop automaticamente |
| `gupdate` | Atualização inteligente | Atualiza branch atual com rebase |
| `gfeature <nome>` | Criação de feature | Cria branch `feature/nome` a partir da develop |
| `ghotfix <nome>` | Criação de hotfix | Cria branch `hotfix/nome` a partir da main |
| `grelease <nome>` | Criação de release | Cria branch `release/nome` a partir da develop |

### 🧹 Limpeza e Manutenção
| Alias | Funcionalidade | Descrição |
|-------|----------------|-----------|
| `gprune` | `git fetch --prune` | Limpa referências remotas obsoletas |
| `gcleanup` | Limpeza inteligente | Remove branches locais já merged |

### 📖 Ajuda
| Alias | Funcionalidade | Descrição |
|-------|----------------|-----------|
| `git-aliases` | Lista todos os aliases | Mostra esta documentação no terminal |

## 💡 Exemplos Práticos

### Workflow Diário Básico
```powershell
# Verificar status
gst

# Adicionar todos os arquivos
gaa

# Fazer commit
gcc "Adiciona nova funcionalidade"

# Push para origin
gpso
```

### Criando Nova Feature
```powershell
# Criar nova branch de feature
gfeature nova-funcionalidade

# Trabalhar na feature...
gaa
gcc "Implementa parte da funcionalidade"

# Push da feature
gpso
```

### Sincronização de Branches
```powershell
# Sincronizar main e develop
gsync

# Atualizar branch atual
gupdate
```

### Visualização de Histórico
```powershell
# Ver log visual
glg

# Ver último commit
glast

# Ver histórico detalhado
ghist
```

### Gestão de Stash
```powershell
# Guardar trabalho temporariamente
gss "Trabalho em progresso"

# Trocar de branch
gco outra-branch

# Voltar e recuperar trabalho
gco minha-branch
gsp
```

## 🔧 Resolução de Conflitos

Durante o desenvolvimento, alguns aliases tiveram que ser ajustados para evitar conflitos com comandos nativos do PowerShell:

| Conflito Original | Comando PowerShell | Solução Adotada |
|-------------------|-------------------|-----------------|
| `gcm` | `Get-Command` | `gcc` (git commit -m) |
| `gci` | `Get-ChildItem` | Mantido para `git commit` |

## 🚨 Dicas Importantes

### ⚠️ Comandos Destrutivos
Alguns aliases podem causar perda de dados. Use com cuidado:
- `ghard` - Reset hard (perde mudanças não commitadas)
- `gclean` - Limpa todas as mudanças
- `gpff` - Push forçado (pode sobrescrever histórico)

### 💡 Boas Práticas
- Sempre use `gst` antes de operações destrutivas
- Prefira `gpf` (force-with-lease) ao invés de `gpff`
- Use `gss` para salvar trabalho antes de trocar de branch
- Execute `gsync` regularmente para manter branches atualizadas

## 🔄 Atualizações e Manutenção

### Reinstalar Aliases
```powershell
.\scripts\setup-git-aliases.ps1 -Reinstall
```

### Remover Completamente
```powershell
.\scripts\setup-git-aliases.ps1 -Uninstall
```

### Adicionar Novos Aliases
1. Edite o arquivo `git-aliases.ps1`
2. Adicione sua função: `function meuAlias { git comando $args }`
3. Execute: `.\scripts\setup-git-aliases.ps1 -Reinstall`

## 📈 Benefícios do Sistema

**Produtividade:** Comandos 60-80% mais curtos que Git tradicional
**Inteligência:** Workflows automatizados e validações
**Segurança:** Proteções contra comandos destrutivos
**Flexibilidade:** Fácil personalização e extensão
**Compatibilidade:** Funciona em qualquer projeto Git

## 🎯 Próximos Passos

Após a instalação:
1. **Reinicie o PowerShell**
2. Digite `git-aliases` para ver todos os comandos
3. Teste com `gst` (equivale a `git status`)
4. Comece usando os aliases básicos: `gaa`, `gcc`, `gps`
5. Gradualmente incorpore workflows avançados: `gfeature`, `gsync`

---

💡 **Dica:** Mantenha este documento como referência ou use `git-aliases` no terminal para consulta rápida! 