# Focus Player — distribuição independente do Windows

## Decisão de produto

A distribuição primária será um arquivo ZIP/EXE no GitLab, **sem dependência da Microsoft Store ou MSIX**.

## Estado real do aplicativo

O executável atual é um protótipo Win32 com libVLC 3.x. Ele **não impede** que o usuário utilize o Explorador de Arquivos, outras janelas ou aplicativos. Tela cheia e mensagens não constituem isolamento.

A primeira distribuição é uma **prévia técnica**, não uma versão de bloqueio de distrações validada. O arquivo ZIP exige VLC 3.x x64 instalado.

## Bloqueio de outros aplicativos

Uma aplicação comum executada na sessão Windows do usuário não garante bloqueio de Alt+Tab, aplicativos, shell e recursos administrativos. Para atender ao requisito de impedir outros programas de forma robusta, desenvolver uma modalidade de **sessão restrita administrada pelo Windows** (kiosk/Assigned Access/Shell Launcher, conforme edição e capacidades do Windows).

A configuração deve:
- ser feita com autorização explícita de um administrador;
- funcionar em conta dedicada de foco, sem alterar a conta principal inadvertidamente;
- permitir recuperação administrativa e recursos de emergência;
- ter mecanismo testado de restauração de shell e acesso normal;
- documentar compatibilidade por edição do Windows;
- evitar ganchos globais, bloqueio de Ctrl+Alt+Del, alterações permanentes sem reversão e alegações de bloqueio total sem teste.

O aplicativo não deve alegar isolamento antes da validação funcional em Windows real.

## Como publicar

1. O pipeline na branch main compila o EXE e produz **FocusPlayer-Windows-x64.zip** como artefato.
2. Após validação em Windows, crie uma tag semântica, por exemplo `v0.1.0-alpha.1`, apontando para o commit aprovado.
3. O job `gitlab-release` tenta criar a Release e anexar o ZIP e o checksum.
4. Caso o token de CI não tenha permissão para criar a Release, publique manualmente a partir do artefato validado ou configure um token de projeto com escopo mínimo.
5. Não publique como versão estável até que a reprodução, saída, dependências e segurança sejam testadas.

## Pendências de produto

- UI moderna e acessível (a UI atual é Win32 básica).
- Registro persistente de interrupções por sessão (atualmente há contagem em memória).
- Empacotar libVLC e plugins com revisão de licenças.
- Testes reais de Windows 10/11 x64 e múltiplos monitores.
- Avaliação de compatibilidade e configuração do ambiente restrito.
