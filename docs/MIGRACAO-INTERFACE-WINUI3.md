# Estratégia de interface — Focus Player

## Decisão: adotar WinUI 3 em uma migração controlada

O aplicativo principal atual usa **Win32 puro em C** e libVLC 3.x. Ele é compilado via MinGW no GitLab CI e funciona no Windows 11 Home. As melhorias de botões feitas com GDI não substituem um framework de interface atual.

A recomendação para o próximo ciclo visual é **WinUI 3**, da Microsoft, com componentes **Fluent Design**: Button, TextBox, Slider, MenuFlyout, InfoBar, TeachingTip e layout responsivo. A documentação oficial recomenda WinUI 3 para modernizar integralmente o UI de apps desktop. Referências:
- https://learn.microsoft.com/en-us/windows/apps/winui/
- https://learn.microsoft.com/en-us/windows/apps/desktop/modernize/
- https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/migrate-to-windows-app-sdk/migration-decision-guide

**Limite atual:** WinUI 3 requer um frontend em **C# ou C++/WinRT**, Windows App SDK/MSBuild e um processo Windows de compilação/validação. Não é uma biblioteca C simples que possa ser ligada à compilação cruzada MinGW atual. Migrar UI diretamente agora, sem pipeline Windows e sem extrair o controle de reprodução, colocaria em risco a versão funcional.

## Plano técnico incremental

1. **Preservar o player existente**, sem alterar o isolamento por desktop ou sua recuperação.
2. Extrair os serviços puros de reprodução e disciplina da UI Win32 atual (estado, linha do tempo, seleção de faixa, temporização, regras de seek, saídas antecipadas).
3. Expor uma API nativa estável ao frontend (C ABI compatível com P/Invoke / C++/WinRT) para reproduzir vídeo, navegar nas faixas e receber eventos.
4. Construir frontend WinUI 3 com identidade Focus Player (base escura, ciano/azul, botões sem gradientes excessivos, controles responsivos, texto claro, estados hover/focus/disabled e acessibilidade).
5. Configurar CI Windows com Visual Studio/MSBuild e empacotamento independente da Microsoft Store.
6. Testar conversão de foco, diálogo de frase digitada e sobreposição TOPMOST num Windows 11 Home real, incluindo DPI, acessibilidade e recuperação.
7. Só substituir o frontend atual depois de validar a paridade funcional: **nenhuma perda das restrições já implementadas**.

## Melhorias implementadas na interface atual

- Entrada de duração sem a moldura 3D anterior, com fundo escuro e borda arredondada, usando temas nativos do Windows (`uxtheme`).
- Layout ajustável para não ultrapassar telas com escalonamento alto.
- Caixa modal para confirmação antecipada com texto longo, campo de digitação próprio e botão de encerramento habilitado apenas com frase exata.
- Linha do tempo, volume e controles de faixas/pistas via libVLC 3.x.

**Estado:** WinUI 3 **selecionado como direção técnica**, não migrado. Os controles atuais seguem baseados em Win32; não os descrever como WinUI 3.
