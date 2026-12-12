# Licenças e distribuição

- O arquivo `vlc-master.zip` enviado contém `COPYING` (GPL v2) e `COPYING.LIB` (LGPL v2.1). O README indica que a libVLC é um motor incorporável em outros aplicativos.
- Integrar apenas bibliotecas VLC necessárias; não importar a árvore completa do player sem motivo técnico e revisão de licenças.
- Antes de distribuir binários: inventariar plugins, codecs e dependências, preservar avisos/licenças, disponibilizar fontes e modificações exigidas, e assegurar as condições de substituição ou relink exigidas pela LGPL quando aplicáveis.
- A distribuição gratuita não dispensa obrigações de licenciamento ou regras da Microsoft Store.
- Preferir MSIX, com identificação fornecida pelo Partner Center, sem chaves privadas no repositório.
- Antes da submissão verificar políticas de segurança e usabilidade. Em particular, não limitar atalhos globais nem impedir acesso aos mecanismos do Windows.
- O nome do produto não deve implicar associação ou endosso da VideoLAN.

Referências:
- https://docs.videolan.me/vlc-user/en/support/faq/legalconcerns.html
- https://learn.microsoft.com/en-us/windows/apps/publish/store-policies
- https://learn.microsoft.com/en-us/windows/apps/distribute-through-store/how-to-distribute-your-win32-app-through-microsoft-store
