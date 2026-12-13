#ifndef FOCUS_EXIT_CONFIRMATION_H
#define FOCUS_EXIT_CONFIRMATION_H
#include <windows.h>

/* Returns TRUE only after the user manually retypes the long phrase.
   The caller must verify the media player is still active before quitting. */
BOOL focus_confirm_early_exit(HWND owner);
void focus_cancel_exit_dialog(void);
#endif
