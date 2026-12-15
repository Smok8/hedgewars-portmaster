# 🛠️ Cómo se hizo Hedgewars para PortMaster

Port experimental de aprendizaje, firmado como **Smok**. Probado en
Anbernic RG40XX H (Allwinner H700, Mali-G31, 1 GB RAM, 640×480) con
Knulli. Paquete actual: `hedgewars-portmaster-v3.2.zip` (menú propio
para mando, partidas contra la IA y hotseat, interfaz y voces en
español), confirmado instalando y jugando en hardware.

Este documento cuenta el port de principio a fin: la decisión de
arquitectura que lo hace posible, la compilación cruzada, el
protocolo interno que se reutiliza, el menú propio, los bugs cazados
y qué probó cada capa. El diario técnico con los comandos exactos y
la historia versión a versión es [`BUILD.md`](BUILD.md); aquí está
la versión ordenada y reproducible.

## 🦔 Qué es Hedgewars (y el problema)

Hedgewars 1.0.3 es un juego libre de artillería por turnos estilo
Worms: equipos de erizos, terreno destructible, bazucas, granadas y
venganza por turnos. Web oficial: https://hedgewars.org — código
GPL-2.0, imágenes y sonidos GFDL, redistribuible con atribución. Ya
trae español completo upstream (interfaz y voces `Default_es`): este
port no traduce nada, lo activa.

El problema: Hedgewars tiene dos piezas.

- **Frontend** C++/Qt5: menús, editor de equipos, selector de
  mapa/armas, lobby online. Pensado para ratón y 1024×768 mínimo.
- **Motor** `hwengine`: FreePascal + SDL2 (image/mixer/net/ttf),
  PhysFS, Lua 5.1, libpng, zlib y OpenGL fijo. Es el que juega la
  partida.

En una portátil con mando a 640×480 el frontend Qt no encaja: ni por
resolución, ni por entrada, ni por peso. La clave del port es que
frontend y motor hablan por **TCP en localhost** con mensajes de
texto con prefijo de longitud. Es decir: el frontend es
reemplazable.

## 🧩 La decisión de arquitectura: sin Qt

Este port compila **solo el motor** y lo conduce un frontend mínimo
propio en Python, pensado para mando:

```
mando → gptokeyb → menu.py (menú propio, SDL2 vía ctypes)
                        │ elecciones del jugador
                        ▼
                   driver.py ──TCP localhost (protocolo IPC)──▶ hwengine
                        ▲                                        │
                        └──── estadísticas / fin de partida ─────┘
```

- `menu.py` (~500 líneas): menú estilo oficial simplificado a
  640×480, navegación con cruceta y A/B, fondo y logo oficiales.
- `driver.py` (~385 líneas, solo stdlib): hace de frontend —
  escucha en localhost, lanza el motor, le inyecta la configuración
  completa de la partida por IPC y registra lo que el motor devuelve
  (estadísticas, chat, fin de partida, errores).
- Bucle menú → partida → menú, con revancha sin salir al sistema.
  Si el menú no arranca (fallo SDL), se juega una partida
  predefinida y queda en el log: el port no se queda tirado.

Lo que se pierde: el online con lobby/chat (vive en el frontend y
en el servidor), el editor de equipos y de mapas, el selector
visual de mapa. Lo que se conserva: jugar partidas completas contra
la IA o a dos en la misma consola, con la configuración que importa
(tema, tamaño, erizos, salud, dificultad, esquema de armas, tiempo
por turno) elegible desde el mando.

## 🔍 Fuentes y versiones exactas

- Hedgewars **1.0.3** oficial: `hedgewars-src-1.0.3.tar.bz2`,
  SHA-256 `c5c1877c0bae1354c75d2b9527b6f9a9f79e99932e5d08b1f6f7de1708066130`
  (verificado contra el distinfo de FreshPorts). Protocolo IPC 59.
- SDL2_image 2.8.2, SDL2_mixer 2.8.0, SDL2_ttf 2.22.0 oficiales
  (libsdl-org), compilados en versión mínima (abajo).
- gl4es parcheado reutilizado del port de AssaultCube (incluye el
  arreglo del bug de `glMultiDrawArrays(GL_QUADS)`; ver su repo).
- FreePascal 3.2.2 con cross-compiler aarch64 construido desde el
  código oficial de FPC (toolchain reutilizada del port de
  OpenSoldat).

## 🔧 Compilación cruzada del motor

El motor es Pascal, así que la pieza delicada es el compilador
cruzado. Piezas de la toolchain:

- `toolchain/bin/fpc`: wrapper de `ppcrossa64` con rutas de units
  restringidas (las units `opengl`, `fcl-image`, `libpng` y `zlib`
  de FPC sí hacen falta; las de SDL/OpenAL de FPC tapan los bindings
  propios del juego).
- `toolchain/aarch64.cmake`: toolchain CMake (gcc/g++ cruzados,
  sysroot arm64 con paquetes de Ubuntu noble, rutas explícitas de
  PhysFS/PNG/ZLIB, `--allow-shlib-undefined`).
- `toolchain/csu_stub.o`: glibc ≥ 2.34 quitó `__libc_csu_init/fini`
  y FPC 3.2.2 aún los referencia; el stub los aporta.
- `patches/0001-nofrontend-option.patch`: el único parche al
  fuente. Añade la opción `NOFRONTEND` para no compilar el frontend
  Qt ni pedir Qt5 LinguistTools (las traducciones `.qm` del
  frontend no hacen falta; el motor usa los `.txt` de locale), y
  arregla un `get_target_property(... LOCATION)` obsoleto en
  `misc/liblua` que CMake 3.28 rechaza.

```bash
FPC=$PWD/toolchain/bin/fpc cmake -S src -B build \
  -DCMAKE_TOOLCHAIN_FILE=$PWD/toolchain/aarch64.cmake \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=$PWD/build/install \
  -DNOSERVER=ON -DNOFRONTEND=ON -DNOVIDEOREC=ON \
  -DLUA_SYSTEM=OFF -DNOVERSIONINFOUPDATE=ON \
  -DCMAKE_Pascal_FLAGS="-k--allow-shlib-undefined -k$PWD/toolchain/csu_stub.o"
cmake --build build -j2
```

`NOVIDEOREC=ON` desactiva la grabación de vídeo (único uso de
ffmpeg) y `NOSERVER=ON` el servidor de red. Resultado:
`hwengine` (2,1 MB, ELF aarch64, stripped), `libhwlua.so.1` y
`libphyslayer.so.1.0`. El motor no enlaza `libGL` directamente: lo
carga vía SDL (`SDL_VIDEO_GL_DRIVER` apunta al gl4es incluido).
Símbolo glibc máximo del conjunto: 2.34, cómodo para Knulli.

Queda anotado un detalle: el RUNPATH conserva una ruta absoluta de
la VM de build además de `$ORIGIN`; en la consola esa ruta no
existe y manda `LD_LIBRARY_PATH`, así que es inofensivo.

### Librerías mínimas a propósito

El firmware pone SDL2, libc, libm y libz. El resto va en
`hedgewars/libs.aarch64/`, y la decisión importante fue compilar
SDL2_image/mixer/ttf **en mínimo** en vez de usar los de Ubuntu:

- image solo PNG (libpng), mixer solo OGG con stb_vorbis y WAV, ttf
  sin harfbuzz. Los de Ubuntu arrastraban fluidsynth, glib, tiff,
  webp, mpg123, opus… (~35 librerías) para formatos que el juego no
  usa: todos los sonidos y música son `.ogg` y todas las imágenes
  `.png`.
- SDL2_net y PhysFS de Ubuntu noble arm64 (solo dependen de
  SDL2/libc); libpng16 y libfreetype (+ brotli, bz2) también.
- `libhwlua.so.1` y `libphyslayer.so.1.0` del propio build.

Cierre verificado con `readelf`: fuera de lo incluido solo quedan
SDL2, libc, libm, libz y el loader. Comandos CMake de los tres SDL
mínimos en `BUILD.md`.

## 🔌 El protocolo IPC y el driver

Del código upstream (`QTfrontend/game.cpp`,
`QTfrontend/net/tcpBase.cpp`, `QTfrontend/net/proto.cpp`,
`hedgewars/uIO.pas`, `hedgewars/hwengine.pas`):

1. El frontend escucha en `127.0.0.1:<puerto efímero>` y lanza
   `hwengine --internal --port N --prefix <Data> --user-prefix <user>
   --locale es.txt --width 640 --height 480 --fullscreen ...`
   (`--internal` tiene que ser el primer argumento). El motor
   conecta.
2. Mensajes con prefijo de 1 byte de longitud + payload (máx. 250
   bytes).
3. El motor manda `C` (pide configuración) y luego `?`
   (`SendIPCAndWaitReply`). El frontend responde a `C` con la
   configuración completa y a `?` con `!` (pong). La configuración
   tiene que estar completa **antes** del pong: el motor se bloquea
   esperando y después comprueba que todos los parámetros de init
   estén puestos (`InitStepsFlags = cifAllInited`).
4. La configuración replica `HWGame::commonConfig()` +
   `GameCFGWidget::getFullConfig()` + `HWTeam::teamGameConfig()`:
   `TL` (partida local), `etheme`, `eseed {uuid}`, `e$gmflags`,
   `e$damagepct`, `e$turntime` en ms, `e$inithealth`, `e$sd_turns`,
   `e$casefreq`, `e$minestime`, `e$minesnum`, `e$minedudpct`,
   `e$explosives`, `e$airmines`, `e$healthprob`, `e$hcaseamount`,
   `e$waterrise`, `e$healthdec`, `e$ropepct`, `e$getawaytime`,
   `e$worldedge`, `e$template_filter`, `e$feature_size`,
   `e$mapgen 0` (isla generada), `e$scriptparam`, y por equipo el
   esquema de armas (`eammloadt/eammprob/eammdelay/eammreinf` +
   `eammstore`; el esquema Default son 59 armas, de
   `QTfrontend/weapons.h`) y el equipo con
   `eaddteam <md5> <color decimal> <nombre>`, `egrave`, `efort`,
   `evoicepack Default_es`, `eflag hedgewars` y por erizo
   `eaddhh <dificultad> <salud> <nombre>` + `ehat <sombrero>`
   (dificultad 0 = humano, 1 = IA más dura … 5 = más fácil).
5. Durante la partida el motor manda estadísticas (`i...`), chat
   (`s...`), estado (`q` terminada, `Q` interrumpida, `H` parada) y
   errores fatales (`E...`). En local no hay que responder nada; el
   driver los registra en el log. Salida limpia con `eforcequit` si
   llega SIGTERM.

Son 61 mensajes de configuración en orden y el pong al final. Los
13 esquemas de armas oficiales salen de `cDefaultAmmos`
(`hwconsts.cpp.in` + `weapons.h`): Default, Crazy, Pro Mode,
Shoppa, Clean Slate, Minefield, Thinking with Portals, One of
Everything, Highlander, Balanced Random Weapon, Construction Mode,
Shoppa Pro y HedgeEditor, con etiquetas en español en el menú.

`--raw-quality 498` es el nivel de calidad 2 del frontend
(`translateQuality`): terreno difuminado, sin copos, salpicadura
simple, agua 2D, explosiones simples y menú de armas sin animación.
Pensado para la Mali-G31 y 1 GB de RAM; los tooltips quedan
activados.

## 🎮 El menú propio

- **Render**: SDL2 pelado vía `ctypes` sobre la libSDL2 del
  firmware. pygame no se asume (no consta en el firmware) y tampoco
  se depende de SDL2_image/SDL2_ttf: el fondo y el logo oficiales
  del frontend Qt (`QTfrontend/res/Background.png`,
  `HedgewarsTitle.png`, GFDL) y un atlas de fuente DejaVuSans-Bold
  van pre-renderizados como RGBA crudo en `hedgewars/menu/`
  (generador: `gen-menu-assets.py`, con PIL en la VM de build).
  Resolución lógica 640×480 con `SDL_RenderSetLogicalSize`: en 16:9
  escala con bandas. Texto 26 px en principal, 19 px en
  configuración, resaltado ámbar, panel oscuro semitransparente.
- **Entrada**: teclado vía gptokeyb (cruceta = flechas, A confirma,
  B vuelve, Start = Esc, Select = O). No se leen eventos de mando
  SDL para no duplicar entrada con gptokeyb.
- **Opciones**: partida rápida vs IA, dos jugadores (hotseat, ambos
  equipos humanos), configurar partida (modo, tema de `Data/Themes`
  —33 temas reales listados en caliente— más «Aleatorio», tamaño de
  mapa `template_filter`, erizos 1–8, salud 50–200, dificultad IA
  1–5, esquema de armas, tiempo por turno 15–120 s), revancha y
  salir. Todo cableado por IPC con los mismos mensajes de
  `commonConfig()`.
- **Persistencia**: ajustes en `hedgewars/user/menu.cfg` (se guardan
  al jugar/salir); `partida.cfg` manda como valores iniciales
  (incluye nombres de equipo, modo, armas y tema; el tema admite
  `Aleatorio`).
- **Límites honestos**: sin editor de equipos ni selector visual de
  mapa (mapa generado por tema/semilla), sin campaña ni online en
  esta versión, sin teclado en pantalla para nombres, y el menú no
  muestra quién ganó (las stats IPC no se parsean en la v3; solo
  «Partida terminada» y revancha).

## 🕹️ Controles en partida: la cadena completa

El motor tiene binds nativos de joystick (`j0b0`, ejes, hats) pero
sin mapeo por defecto útil, y el menú de armas se maneja con
cursor. Se deja todo a gptokeyb como teclado/ratón
(`hedgewars.gptk`), que es la entrada para la que el motor está
diseñado, y los binds nativos quedan sin asignar para que no haya
doble entrada:

| Mando (rótulo RG40XX) | Tecla/ratón | Acción |
|---|---|---|
| Cruceta / stick izquierdo | Flechas | Andar y ángulo de tiro |
| B | Enter | Salto largo |
| A | Backspace | Salto alto (dos veces: hacia atrás) |
| Y (mantener) | Espacio | Disparar / cargar potencia |
| X | Clic derecho | Menú de armas |
| Stick derecho | Ratón | Cursor / cámara |
| RT | Clic izquierdo | Elegir arma / marcar objetivo |
| LT (mantener) | Shift izquierdo | Apuntado preciso |
| L1 | N | Temporizador del arma |
| R1 | Tab | Cambiar de erizo |
| L3 | P | Pausa |
| R3 | H | Buscar erizo / autocámara |
| Select | O | Información del equipo |
| Start | Esc | Menú de salida |

Ojo con los rótulos, que costaron una versión: gptokeyb nombra los
botones por posición (a = sur, b = este, x = oeste, y = norte) y la
RG40XX los rotula al estilo Nintendo (B = sur, A = este, Y = oeste,
X = norte). Por eso el `.gptk` parece cruzado (`a = enter` es el
botón rotulado B) y está comentado línea a línea. Y como hay un
solo `.gptk` para menú y partida, `menu.py` mapea las teclas que
recibe para que en el menú **A confirme y B vuelva** aunque en
partida esos botones salten. Con teclado físico, Enter en el menú
equivale a volver (KP Enter confirma).

`mouse_scale = 2560` ajusta la velocidad del cursor (menor = más
rápido); `deadzone_triggers = 3000`, `mouse_delay = 10`.

## 🚀 El lanzador

`Hedgewars.sh` sigue la plantilla PortMaster (controlfolder,
`get_controls`, libgl, `$GPTOKEYB`, helpers) con las mismas defensas
que el resto de ports de Smok: rutas candidatas para el aplanado de
carpeta de PortMaster, log (`hedgewars/log.txt`) abierto antes de
cualquier salida anticipada con rutas, entorno, `ldd`, banner de
gl4es, RAM libre y versión de python3.

- gl4es incluido con `SDL_VIDEO_GL_DRIVER`/`SDL_VIDEO_EGL_DRIVER`
  apuntando a `gl4es.aarch64/` y variables `LIBGL_ES=1`,
  `LIBGL_VSYNC=1`, `LIBGL_BATCH=1`, `LIBGL_NOERROR=1`,
  `LIBGL_FASTMATH=1` (banner visible en el log a propósito: prueba
  qué backend GLES enganchó de verdad).
- python3 es requisito del menú/driver: el lanzador lo comprueba y
  lo deja en el log; si no estuviera, habría que pasar el driver a
  un binario C pequeño. Knulli lo trae.
- Ajustes y guardados viven dentro del port (`hedgewars/user/`), en
  la tarjeta.

## 📦 Datos, recortes y empaquetado

`Data/` va casi completo. Recortes seguros y documentados: idiomas
distintos de español/inglés (el motor carga `en.txt` y luego
`es.txt`) y los `CMakeLists.txt` de build. Quedan ~164 MB de datos
(la música son 84 MB y se conserva entera). Portada hecha con arte
oficial (mapa Castle + sprite de erizo); `screenshot.png` 640×480
de vista previa de mapa oficial.

**La fuente que no se podía recortar**: la v1 quitó
`wqy-zenhei.ttc` (16,8 MB, «solo para locales CJK») y el motor murió
en hardware con código 54 antes de conectar por IPC:

```
Loading /Fonts/wqy-zenhei.ttc (12pt)... TTF_OpenFontRW: Passed a NULL font source
```

`FontzInit` en `uVariables.pas` define 6 fuentes (3 DejaVu + 3 wqy)
salvo compilación con `MOBILE`: la carga siempre, la uses o no. La
v2 la restauró (la alternativa, parchear la carga o compilar con
`-dMOBILE`, ahorra 17 MB pero toca tipos y arriesga otros caminos).
Auditoría del resto de recortes contra el fuente: solo faltaban
además locales no es/en y `CMakeLists.txt`; por prudencia se
restauraron también los pequeños de es/en (`tips_*`, `campaigns_en`,
`missions_en`).

El paquete se crea con método determinista (python `zipfile`: todo
deflate, timestamps 1980, sin campos extra, orden fijo con
`Hedgewars.sh`/`README.md`/`gameinfo.xml`/`port.json` primero).
Nunca con el `zip` del sistema: campos extra y entradas sin
comprimir ya dieron un paquete que el autoinstall rechazó.

Y la regla de oro de `port.json`: `"version": 4` **fijo siempre**.
Ese campo es la versión del esquema de PortMaster (máximo 4), no la
del paquete; la versión del paquete va en el nombre del zip.
Subirlo por paquete (v3.1 llevaba 7) hace que PortMaster rechace el
autoinstall sin extraer nada. Correlación perfecta en las pruebas:
v3 (version 3) instaló; v3.1 (7), v5 (5) y v6 (6) dieron FAILURE;
v3.2 (version 4) instala bien, confirmado en hardware.

### Historia de versiones

| Versión | Qué cambió | Estado |
|---|---|---|
| v1 | Motor + driver, partida predefinida | Crash: fuente CJK recortada |
| v2 | Fuente restaurada | ✅ Arranca y se juega vs IA |
| v3 | Menú propio completo, hotseat, revancha | ✅ Probada y elogiada |
| v4 | A/B y X/Y intercambiados en partida | No llegó a probarse |
| v5/v6 | «Todo lo que el motor permite sin Qt» | No autoinstalaban; aparcadas |
| v3.1 | Contenido v3 con A confirmando en el menú | FAILURE de autoinstall |
| v3.2 | Igual que v3.1, `port.json` version 4 | ✅ Versión actual |

La v5 merece una nota: se investigó e implementó casi todo lo que
el motor permite sin Qt (campaña/misiones/entrenamiento/desafíos,
editor de equipos por presets, 50 mapas fijos, estilos
multijugador, 25 flags, pantalla de resultado, repetición y
guardado `.hwd`/`.hws`, ayuda y audio configurable), verificado en
VM contra un motor falso IPC. Pero no autoinstalaba — hoy sabemos
que era el `version` de `port.json`, no el zip — y la decisión fue
quedarse con la v3 sencilla de partidas rápidas, que es la que se
comparte. El detalle completo de la v5 queda en `BUILD.md` por si
se retoma; el online con lobby/chat seguiría necesitando el
frontend de red y su servidor, y el editor de mapas un editor
nuevo para mando.

Huellas de la v3.2: 3.390 entradas, 169.497.735 bytes, MD5
`795b53ec4932cab1275b494802afa912`, SHA-256
`e35818bb9eef425601c7e0097f74585312518ad98b8061dac7143fef592e4597`.
Es el contenido exacto de la v3.1 con solo `port.json` corregido;
nombre nuevo para no confundirla con la v3.1 rota.

## 🧪 Pruebas: qué probó cada capa y qué no

**En la VM de build**:

- Motor y librerías: ELF aarch64 stripped, NEEDED y glibc máxima
  ≤ 2.34, cierre de dependencias verificado con `readelf`.
- Driver contra un **motor falso** que habla el protocolo IPC:
  handshake `C`/`?`, 61 mensajes de configuración en el orden de
  `commonConfig()` y pong final. La misma técnica probó después la
  v5 (variables de misión `V?/V!`, grabación y reproducción).
- Motor real bajo QEMU aarch64 con SDL dummy: arranca, inicializa
  SDL/TTF/image y solo se detiene al crear la ventana OpenGL porque
  el driver dummy no tiene GL, como era de esperar.
- Lógica `MenuState` pura testeada (navegación, hotseat, cambios de
  tema/armas/dificultad/turno, volver/salir, revancha),
  `build_config` para IA/hotseat/Aleatorio, render SDL con driver
  dummy y capturas de menú principal y configuración revisadas
  visualmente, y bucle completo menú → motor falso → menú →
  revancha con persistencia de `user/menu.cfg`. Ojo: en el menú
  SIGTERM/SIGINT vuelven a `SIG_DFL` (el handler amable solo vale
  en partida).
- `bash -n` del lanzador, `py_compile` de menú y driver, paquete
  con `testzip` limpio y huellas; atribución pública solo como
  Smok.

**En hardware real** (RG40XX H, Knulli), iterando con logs:

- v1: crash por la fuente CJK (arriba) → v2 confirmada jugando
  contra la IA.
- v3: menú OK, partida jugable, rápida contra IA, hotseat,
  configuración y revancha probados y elogiados.
- v3.1: el botón de aceptar del menú quedó en la A rotulada, pero
  el paquete no autoinstalaba → diagnóstico del `version` de
  `port.json`.
- v3.2: autoinstall correcto confirmado; es la versión que se
  comparte.

**Sin probar / fuera de alcance**:

- Otros dispositivos y firmwares (16:9 escala con bandas, sin
  verificar; ROCKNIX, ArkOS).
- Legibilidad: la letra a 640×480 es pequeña (mínima oficial
  1024×768); se juega, pero es el límite conocido del port.
- Online, campaña y editor: no están en esta versión (ver arriba).
- La v5 completa en hardware: quedó aparcada sin probar entera.

## 🔁 Reproducir el paquete desde cero

1. Descarga Hedgewars 1.0.3 oficial y verifica su SHA-256; aplica
   `patches/0001-nofrontend-option.patch`.
2. Prepara la toolchain: FPC 3.2.2 cruzado aarch64, sysroot arm64,
   `csu_stub.o` y el CMake toolchain (detalle en `BUILD.md`).
3. Compila el motor con `NOSERVER=ON NOFRONTEND=ON NOVIDEOREC=ON`
   y los SDL2_image/mixer/ttf mínimos; junta las librerías de
   `libs.aarch64/` y el gl4es parcheado.
4. Genera los assets del menú con `gen-menu-assets.py` y monta el
   paquete: `Hedgewars.sh`, `hedgewars/` con motor, `menu.py`,
   `driver.py`, `hedgewars.gptk`, `partida.cfg`, `Data/` (con la
   fuente CJK y los locales es/en), `port.json` con version 4 fijo,
   `gameinfo.xml`, portada y captura 640×480.
5. Empaqueta determinista con python `zipfile` (nunca `zip` del
   sistema) y verifica: `testzip`, entradas, huellas, `bash -n`,
   `py_compile`, cierre de dependencias con `readelf`.
6. Instala por autoinstall y prueba en hardware: menú con A/B,
   partida rápida vs IA, hotseat, configuración, revancha, salida
   limpia y `log.txt` sin errores.

## 📚 Fuentes y créditos

- Hedgewars y su equipo: https://hedgewars.org (código GPL-2.0,
  imágenes y sonidos GFDL; capturas oficiales de Wuzzy).
- FreePascal, SDL2 y gl4es (ptitSeb): las piezas que hacen posible
  el motor en la Mali.
- PortMaster y gptokeyb: el ecosistema del mando.
- Port experimental de aprendizaje de **Smok**, sin afiliación con
  el proyecto oficial. Diario técnico completo en
  [`BUILD.md`](BUILD.md). ¡A explotar erizos! 💥
