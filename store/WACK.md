# WACK — verificação pré-envio

A Microsoft informa que o WACK está descontinuado e pode ser usado para verificações locais opcionais. Não substitui certificação. O GitHub Actions tenta executar o kit no MSIX LOCAL-TEST assinado e publica FocusPlayer-WACK (status.json e XML/HTML, quando gerados). Pipeline verde não equivale a aprovação.

Se não houver relatório, no Windows de teste:
1. Instale um Windows SDK que contenha Windows App Certification Kit (selecione o componente no instalador).
2. Instale LOCAL-TEST da mesma compilação do STORE conforme store/README.md.
3. No menu Iniciar, abra Windows App Cert Kit como administrador, selecione Validate a Windows app e Focus Player. Execute os testes aplicáveis, salve XML/HTML.
4. Alternativamente, em PowerShell elevado numa sessão ativa:

```powershell
$kit = Join-Path ([Environment]::GetEnvironmentVariable("ProgramFiles(x86)")) "Windows Kits\10\App Certification Kit\appcert.exe"
$app = Get-AppxPackage -Name "pablopcdsantos.FocusPlayer"
if (-not $app) { throw "Instale primeiro o MSIX LOCAL-TEST." }
& $kit reset
& $kit test -packagefullname $app.PackageFullName -reportoutputpath "$env:USERPROFILE\Desktop\FocusPlayer-WACK.xml"
```

Confira o resultado de cada teste e se os testes aplicáveis rodaram. Falhas de ambiente ou ferramenta obsoleta não equivalem a defeito confirmado; investigar. Não desative segurança do Windows. Envie XML/HTML para revisão.

Referências: https://learn.microsoft.com/en-us/windows/uwp/debug-test-perf/windows-app-certification-kit ; https://learn.microsoft.com/en-us/windows/msix/package/packaging-uwp-apps ; https://learn.microsoft.com/windows/apps/windows-sdk/downloads-archive
