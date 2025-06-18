# Git Aliases PowerShell Functions
# Este arquivo contém funções PowerShell que servem como aliases para comandos Git

# === BÁSICOS ===
function gst { git status $args }
function gs { git status -s $args }
function gco { git checkout $args }
function gbr { git branch $args }
function gci { git commit $args }
function gcc { git commit -m $args }
function gca { git commit -a -m $args }
function gaa { git add --all $args }
function ga { git add $args }

# === COMMITS AVANÇADOS ===
function gamend { git commit --amend $args }
function gamendne { git commit --amend --no-edit $args }
function gfixup { git commit --fixup $args }
function gsquash { git commit --squash $args }
function gwip { git commit -m "WIP: work in progress" $args }

# === LOGS E HISTÓRICO ===
function glg { git log --oneline --graph --decorate --all $args }
function glast { git log -1 HEAD $args }
function ghist { git log --pretty=format:'%C(yellow)%h%Creset -%C(auto)%d%Creset %s %Cgreen(%cr) %C(bold blue)<%an>%Creset' --abbrev-commit $args }
function gtree { git log --graph --pretty=format:'%C(red)%h%C(reset) -%C(yellow)%d%C(reset) %s %C(green)(%cr) %C(bold blue)<%an>%C(reset)' --abbrev-commit --all $args }
function goneline { git log --oneline $args }

# === BRANCHES ===
function gbra { git branch -a $args }
function gbrd { git branch -d $args }
function gbrD { git branch -D $args }
function gbrc { git checkout -b $args }
function gbrm { git branch -m $args }

# === PULL E PUSH (SEM CONFLITOS) ===
function gpl { git pull $args }
function gpush { git push $args }
function gpusho { git push origin $args }
function gpushom { git push origin main $args }
function gpushod { git push origin develop $args }
function gpullom { git pull origin main $args }
function gpullod { git pull origin develop $args }
function gforce { git push --force-with-lease $args }
function gforcef { git push --force $args }

# === RESET E DESFAZER ===
function gunstage { git reset HEAD -- $args }
function gundo { git reset --soft HEAD~1 $args }
function gredo { git reset 'HEAD@{1}' $args }
function ghard { git reset --hard $args }
function gclean { git reset --hard HEAD $args }

# === STASH ===
function gsl { git stash list $args }
function gss { git stash save $args }
function gsp { git stash pop $args }
function gsa { git stash apply $args }
function gsd { git stash drop $args }
function gsc { git stash clear $args }

# === DIFF ===
function gd { git diff $args }
function gdc { git diff --cached $args }
function gds { git diff --stat $args }
function gdn { git diff --name-only $args }

# === MERGE E REBASE ===
function gmg { git merge --no-ff $args }
function grb { git rebase $args }
function grbi { git rebase -i $args }
function grbc { git rebase --continue $args }
function grba { git rebase --abort $args }

# === REMOTES ===
function grv { git remote -v $args }
function gra { git remote add $args }
function grr { git remote remove $args }

# === TAGS ===
function gtl { git tag -l $args }
function gtd { git tag -d $args }
function gta { git tag -a $args }

# === UTILITÁRIOS ===
function gwhoami { 
    Write-Host "Git User Configuration:" -ForegroundColor Yellow
    Write-Host "Name: $(git config user.name)" -ForegroundColor White
    Write-Host "Email: $(git config user.email)" -ForegroundColor White
}

function gignore {
    param([string]$type)
    if ($type) {
        $url = "https://www.toptal.com/developers/gitignore/api/$type"
        Invoke-WebRequest -Uri $url -OutFile ".gitignore"
        Write-Host "Generated .gitignore for: $type" -ForegroundColor Green
    } else {
        Write-Host "Usage: gignore <type>" -ForegroundColor Yellow
        Write-Host "Example: gignore python" -ForegroundColor White
    }
}

# === WORKFLOW ESPECÍFICO ===
function gsync {
    Write-Host "Sincronizando branches principais..." -ForegroundColor Yellow
    git checkout main
    git pull origin main
    git checkout develop  
    git pull origin develop
    Write-Host "Sincronização concluída!" -ForegroundColor Green
}

function gupdate {
    $currentBranch = git branch --show-current
    Write-Host "Atualizando branch: $currentBranch" -ForegroundColor Yellow
    git fetch --all
    git pull --rebase origin $currentBranch
}

function gfeature {
    param([string]$name)
    if ($name) {
        git checkout develop
        git pull origin develop
        git checkout -b "feature/$name"
        Write-Host "Branch feature/$name criada com sucesso!" -ForegroundColor Green
    } else {
        Write-Host "Usage: gfeature <nome>" -ForegroundColor Yellow
        Write-Host "Example: gfeature nova-funcionalidade" -ForegroundColor White
    }
}

function ghotfix {
    param([string]$name)
    if ($name) {
        git checkout main
        git pull origin main
        git checkout -b "hotfix/$name"
        Write-Host "Branch hotfix/$name criada com sucesso!" -ForegroundColor Green
    } else {
        Write-Host "Usage: ghotfix <nome>" -ForegroundColor Yellow
        Write-Host "Example: ghotfix correcao-critica" -ForegroundColor White
    }
}

function grelease {
    param([string]$name)
    if ($name) {
        git checkout develop
        git pull origin develop
        git checkout -b "release/$name"
        Write-Host "Branch release/$name criada com sucesso!" -ForegroundColor Green
    } else {
        Write-Host "Usage: grelease <nome>" -ForegroundColor Yellow
        Write-Host "Example: grelease v1.2.0" -ForegroundColor White
    }
}

# === LIMPEZA ===
function gprune { git fetch --prune $args }

function gcleanup {
    Write-Host "Limpando branches já merged..." -ForegroundColor Yellow
    $branches = git branch --merged | Where-Object { $_ -notmatch '\*|\s*(main|develop)\s*$' }
    if ($branches) {
        $branches | ForEach-Object { 
            $branch = $_.Trim()
            git branch -d $branch
            Write-Host "Removida: $branch" -ForegroundColor Red
        }
        Write-Host "Limpeza concluída!" -ForegroundColor Green
    } else {
        Write-Host "Nenhuma branch para limpar." -ForegroundColor Cyan
    }
}

# === FUNÇÃO DE AJUDA ===
function git-aliases {
    Write-Host @"
🚀 Git Aliases PowerShell - Lista Completa

=== BÁSICOS ===
gst          - git status
gs           - git status -s  
gco          - git checkout
gbr          - git branch
gci          - git commit
gcc          - git commit -m
gca          - git commit -a -m
gaa          - git add --all
ga           - git add

=== COMMITS AVANÇADOS ===
gamend       - git commit --amend
gamendne     - git commit --amend --no-edit
gfixup       - git commit --fixup
gsquash      - git commit --squash
gwip         - git commit -m "WIP: work in progress"

=== LOGS E HISTÓRICO ===
glg          - git log --oneline --graph --decorate --all
glast        - git log -1 HEAD
ghist        - git log colorido com detalhes
gtree        - git log em árvore colorida
goneline     - git log --oneline

=== BRANCHES ===
gbra         - git branch -a
gbrd         - git branch -d
gbrD         - git branch -D
gbrc         - git checkout -b
gbrm         - git branch -m

=== PULL E PUSH (SEM CONFLITOS) ===
gpl          - git pull
gpush        - git push
gpusho       - git push origin
gpushom      - git push origin main
gpushod      - git push origin develop
gpullom      - git pull origin main
gpullod      - git pull origin develop
gforce       - git push --force-with-lease
gforcef      - git push --force

=== RESET E DESFAZER ===
gunstage     - git reset HEAD --
gundo        - git reset --soft HEAD~1
gredo        - git reset 'HEAD@{1}'
ghard        - git reset --hard
gclean       - git reset --hard HEAD

=== STASH ===
gsl          - git stash list
gss          - git stash save
gsp          - git stash pop
gsa          - git stash apply
gsd          - git stash drop
gsc          - git stash clear

=== DIFF ===
gd           - git diff
gdc          - git diff --cached
gds          - git diff --stat
gdn          - git diff --name-only

=== MERGE E REBASE ===
gmg          - git merge --no-ff
grb          - git rebase
grbi         - git rebase -i
grbc         - git rebase --continue
grba         - git rebase --abort

=== REMOTES ===
grv          - git remote -v
gra          - git remote add
grr          - git remote remove

=== TAGS ===
gtl          - git tag -l
gtd          - git tag -d
gta          - git tag -a

=== UTILITÁRIOS ===
gwhoami      - git config user.name && git config user.email
gignore      - gerar .gitignore online

=== WORKFLOW ESPECÍFICO ===
gsync        - sincronizar main e develop
gupdate      - atualizar branch atual
gfeature     - criar branch de feature
ghotfix      - criar branch de hotfix
grelease     - criar branch de release

=== LIMPEZA ===
gprune       - git fetch --prune
gcleanup     - limpar branches já merged

💡 Dica: Use git-aliases para ver esta lista novamente!
"@ -ForegroundColor Cyan
} 