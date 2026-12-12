# Histórico de sessões

O Focus Player registra localmente, ao encerrar uma sessão, uma linha no arquivo:

`%LOCALAPPDATA%\FocusPlayer\sessions.tsv`

Campos separados por tabulação: data/hora local de encerramento, modo (0 normal, 1 leve, 2 moderado, 3 intenso), segundos de vídeo efetivamente reproduzidos, número de interrupções, motivo de encerramento e caminho do vídeo.

O histórico não é enviado a serviços externos. O usuário pode abrir o arquivo em um editor ou planilha. A coleta é local, sem telemetria.

**Limitações:** não é um registro resistente a adulteração; um encerramento abrupto do processo pode impedir a gravação. A contagem de interrupções não representa bloqueio de outros aplicativos. A função de isolamento real do Windows ainda não está implementada.
