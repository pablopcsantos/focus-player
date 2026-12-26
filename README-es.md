# FocusPlayer

*Otros idiomas: [Português](README.md) · [English](README-en.md)*

---

Reproductor de vídeos locales para Windows 10/11 x64, con interfaz oscura Qt/PySide6 y libVLC. Durante la sesión, el vídeo ocupa toda la pantalla y permanece por encima de las ventanas normales para reducir las distracciones.

**Repositorio oficial:** [pablopcsantos/focus-player](https://github.com/pablopcsantos/focus-player). El desarrollo y la compilación utilizan GitHub y GitHub Actions. La identidad del producto en Microsoft Store permanece intacta.

## Probar el programa

Abra [Actions](https://github.com/pablopcsantos/focus-player/actions/workflows/store.yml), seleccione una ejecución finalizada de la rama `main` y descargue el artefacto deseado (es necesario iniciar sesión en GitHub). Extraiga el ZIP externo antes de utilizar sus archivos.

| Artefacto | Finalidad |
| --- | --- |
| `FocusPlayer-MSIX-LOCAL-TEST` | Instalar en su equipo de pruebas. Incluye MSIX firmado, certificado público temporal, instrucciones y SHA-256. |
| `FocusPlayer-MSIX-STORE` | Enviar a Partner Center. MSIX sin firma; no se instala directamente. |
| `FocusPlayer-Store-Art` | Icono 300×300, arte hero 16:9 en Full HD/4K y fuentes vectoriales para la ficha. |
| `FocusPlayer-Source-Preview` | Vista previa del código con iniciador y captura de interfaz; requiere Python 3.11+ x64 y VLC 3.x x64. |

Para probar el MSIX, siga `LEIA-ME-TESTE-LOCAL.txt` incluido en el artefacto. Confíe en el certificado público únicamente en **Personas de confianza (Equipo local)** del equipo de pruebas. No envíe el paquete de pruebas para publicación. Ambos MSIX incluyen VLC y el entorno Python/Qt, sin instalar esas dependencias por separado. El error 0x800B010A es esperado al abrir el MSIX de la tienda antes de contar con una firma de confianza.

## Funcionamiento

- Inicio compacto con Abrir vídeo, Duración, Iniciar y Configuración, sin selector de modos ni historial.
- Reproducción a pantalla completa y siempre en primer plano; regreso a la ventana compacta al finalizar.
- Duración (0–240 minutos) es solo un objetivo de tiempo reproducido; las pausas no cuentan. Cero desactiva el objetivo y alcanzarlo no detiene el vídeo.
- Confirmación para pausar y transcripción manual exacta de una frase configurable de 40–500 caracteres para finalizar antes de tiempo, sin pegar texto.
- En Configuración → Reproducción, ajusta el retroceso del botón y la flecha izquierda (1–3600 s, 10 s por defecto) y la apertura de la ventana al iniciar sesión en Windows (MSIX). Usa − y + para pasos de 0,05×.
- Revisión de fragmentos vistos, velocidad 0,25–4x, volumen 0–200%, silencio, pistas de audio, subtítulos externos, proporción y captura de fotogramas.
- Portugués de Brasil, español e inglés. Preferencias guardadas localmente; se conservan las frases personalizadas.

El primer plano es una ayuda visual, no un bloqueo de Windows. Otros programas pueden seguir ejecutándose y las pantallas de seguridad u otras ventanas prioritarias pueden superponerse. Ctrl+Alt+Del y la recuperación del sistema siguen disponibles.

## Compilación y publicación

El flujo [FocusPlayer - Microsoft Store](.github/workflows/store.yml) ejecuta pruebas de dominio y manifiesto, pruebas de interfaz Qt sin pantalla, empaquetado Windows x64 con PyInstaller onedir y MakeAppx, y verificación de la firma del paquete de pruebas. Se activa con cambios en main o manualmente en Actions > Run workflow. Se conserva el MSIX de producción antes de firmar una copia independiente. No se distribuye ninguna clave privada.

La identidad oficial y la versión candidata `1.0.3.0` están en [store/identity.json](store/identity.json). El responsable de la aplicación confirmó el nombre reservado `FocusPlayer` (sin espacio), usado en ambos campos DisplayName del MSIX y en la interfaz. Solo se admite Windows 10/11 Desktop x64.

**Estado:** las pruebas automatizadas y el empaquetado Windows del flujo de identidad visual finalizaron correctamente. El autor informó de una prueba local satisfactoria en Windows (sin detallar cada escenario ni si VLC estaba instalado por separado). **Publicación pendiente:** confirmar la reproducción sin VLC externo, revisar las licencias Qt/libVLC y plugins, WACK, capturas reales, privacidad y envío a Partner Center. Los artefactos de CI no equivalen a la aprobación de Microsoft. Consulte [la guía de publicación y pruebas](store/README.md).

## Estructura

`modern/` (reproductor Qt, traducciones y reglas de concentración), `assets/` (icono), `scripts/` (empaquetado/pruebas), `store/` (MSIX, identidad, ficha y firma local), `tests/` y `.github/workflows/` (CI). Los antiguos mecanismos de aislamiento Win32 y las políticas de bloqueo no forman parte de esta implementación. Se conserva el historial Git.

Documentación (algunas guías están en portugués): [interfaz](docs/GUI-FOCUS-DARK.md), [código Qt](modern/README.md), [licencias](docs/LICENCAS-E-DISTRIBUICAO.md), [privacidad](docs/PRIVACIDADE.md).

## Artes de Microsoft Store

El icono del ejecutable y del MSIX utiliza el acabado grafito/lima actualizado. El artefacto `FocusPlayer-Store-Art` contiene los PNG de la ficha y las fuentes SVG. Consulte [la guía de artes y capturas](store/ARTES.md). Todavía hacen falta capturas reales del programa instalado; no utilice imágenes promocionales como capturas.


## Preparación para la certificación

[Política de privacidad pública](https://github.com/pablopcsantos/focus-player/blob/main/docs/PRIVACIDADE.md) · [Revisión de licencias](docs/LICENCAS-E-DISTRIBUICAO.md) · [Notas de certificación](store/CERTIFICATION-NOTES.md) · [WACK](store/WACK.md). El flujo recopila inventario y avisos en `FocusPlayer-License-Audit` e intenta comprobaciones opcionales WACK en `FocusPlayer-WACK`. WACK está obsoleto; revise los informes reales. La revisión técnica no autoriza la redistribución: resuelva los impedimentos de licencias antes del envío.

## 👤 Autoría y desarrollo

Aplicación de escritorio para reproducir vídeos desarrollada de forma independiente por Pablo Phillipe Cândido dos Santos, destinada a apoyar sesiones de estudio con menos distracciones mediante la reproducción a pantalla completa y la confirmación de finalización anticipada.

Se utilizaron herramientas de inteligencia artificial generativa como recurso auxiliar durante el desarrollo, manteniéndose bajo la responsabilidad del autor la concepción, implementación, integración y verificación del proyecto.

Currículo Lattes: [http://lattes.cnpq.br/9500873674712528](http://lattes.cnpq.br/9500873674712528)
