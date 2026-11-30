# Phase 1 — Windows 11 : WSL 2 et Ubuntu

Terminal : **PowerShell**. Les vérifications se font en session normale ; les installations demandent **PowerShell en administrateur** (clic droit → Exécuter en tant qu'administrateur).

## 1. Vérifier Windows et la machine

```powershell
Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion, OsBuildNumber, OsArchitecture, CsTotalPhysicalMemory
```

À vérifier : Windows 11, build ≥ 22621, RAM ≥ 8 Go (16 Go recommandés).

Virtualisation : `Ctrl + Maj + Échap` → onglet **Performance** → **CPU** → ligne **Virtualisation** = **Activé**. Si « Désactivé » : redémarrer dans le BIOS/UEFI (touche `F2`, `Suppr` ou `F12` au boot selon le fabricant) et activer **Intel VT-x / AMD-V** (parfois appelé SVM ou « Virtualization Technology »).

## 2. Installer WSL 2 (PowerShell administrateur)

```powershell
wsl --install
```

Installe WSL 2 + Ubuntu par défaut. **Redémarrer le PC** à la fin.

```powershell
wsl --update
wsl --set-default-version 2
```

## 3. Vérifier

```powershell
wsl --version
wsl --status
wsl --list --verbose
```

Résultat attendu : `wsl --list --verbose` montre Ubuntu avec **VERSION 2**. Si VERSION 1 :

```powershell
wsl --set-version Ubuntu 2
```

## 4. Première ouverture d'Ubuntu

Menu Démarrer → **Ubuntu** : créer un nom d'utilisateur Linux et un mot de passe. Puis :

```bash
sudo apt update && sudo apt upgrade -y
```

## Dépannage

| Erreur | Solution |
|---|---|
| `wsl --install` échoue / « fonctionnalité non activée » | PowerShell admin : `dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart` puis `dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart`, redémarrer, relancer `wsl --install` |
| Erreur 0x80370102 | Virtualisation désactivée dans le BIOS (voir §1) |
| Erreur de mise à jour du noyau | `wsl --update` en admin, redémarrer |
| `wsl --list` vide après install | Redémarrer le PC, puis `wsl --install -d Ubuntu` |

**Ne pas continuer tant que `wsl --list --verbose` n'affiche pas VERSION 2.**
