# Hedgewars para PortMaster — diario técnico de build

Port experimental de aprendizaje de Smok. Diario cronológico: empieza
como build de validación (comprobar en la RG40XX H —H700, Mali-G31,
1 GB RAM, 640×480, Knulli— que el motor arranca con gl4es, que una
partida inyectada por IPC se juega con el mando y que el texto se lee a
640×480) y sigue versión a versión hasta la v3.2 confirmada en
hardware. La versión ordenada y reproducible es `COMO-SE-HIZO.md`; las
secciones marcadas como históricas conservan los pendientes de su
momento, ya resueltos después.

## Decisión de arquitectura: sin frontend Qt

Hedgewars tiene dos piezas:

- **Frontend** C++/Qt5: menús, editor de equipos, selector de mapa/armas,
  lobby online.
- **Motor** `hwengine`: FreePascal + SDL2 (image/mixer/net/ttf), PhysFS,
  Lua 5.1, libpng, zlib y OpenGL fijo. Es el que juega la partida.

Frontend y motor hablan por **TCP en localhost** con mensajes de texto con
prefijo de longitud. Por eso el port compila solo el motor y lo conduce un
driver mínimo en Python (`port/hedgewars/driver.py`, solo stdlib) que hace
de frontend para una partida predefinida. Se pierde la parte gráfica de
configuración y el online; se conserva jugar contra la IA (y en el futuro
hotseat) con la partida editable en `partida.cfg`.

## Fuentes

- Hedgewars **1.0.3** oficial: `hedgewars-src-1.0.3.tar.bz2`,
  SHA-256 `c5c1877c0bae1354c75d2b9527b6f9a9f79e99932e5d08b1f6f7de1708066130`
  (verificado contra el distinfo de FreshPorts). Protocolo 59.
- SDL2_image 2.8.2, SDL2_mixer 2.8.0, SDL2_ttf 2.22.0 oficiales
  (libsdl-org), compilados en versión mínima (ver abajo).
- gl4es parcheado reutilizado del port de AssaultCube (incluye el arreglo
  del bug de `glMultiDrawArrays(GL_QUADS)`).

Licencias: código GPL-2.0, imágenes/sonidos GFDL 1.2, redistribuible con
atribución. Español completo upstream (interfaz, voces `Default_es`).

## Compilación cruzada del motor

Reutiliza la toolchain de OpenSoldat: FreePascal 3.2.2 con cross-compiler
aarch64 construido desde el código oficial de FPC, sysroot arm64 con
paquetes de Ubuntu noble y el stub `csu_stub.o` (glibc ≥ 2.34 quitó
`__libc_csu_init/fini` y FPC 3.2.2 aún los referencia).

Piezas en `~/workspace/hedgewars/`:

- `toolchain/bin/fpc`: wrapper de `ppcrossa64` con rutas de units
  restringidas (las units `opengl`, `fcl-image`, `libpng` y `zlib` de FPC
  sí hacen falta; las de SDL/OpenAL de FPC tapan los bindings propios).
- `toolchain/aarch64.cmake`: toolchain CMake (gcc/g++ cruzados, sysroot,
  rutas explícitas de PhysFS/PNG/ZLIB, `--allow-shlib-undefined`).
- `patches/0001-nofrontend-option.patch`: añade la opción `NOFRONTEND`
  para no compilar el frontend Qt ni pedir Qt5 LinguistTools, y arregla
  un `get_target_property(... LOCATION)` obsoleto en `misc/liblua` que
  CMake 3.28 rechaza.

Configuración y build:

```bash
cd ~/workspace/hedgewars
FPC=$PWD/toolchain/bin/fpc cmake -S src -B build \
  -DCMAKE_TOOLCHAIN_FILE=$PWD/toolchain/aarch64.cmake \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=$PWD/build/install \
  -DNOSERVER=ON -DNOFRONTEND=ON -DNOVIDEOREC=ON \
  -DLUA_SYSTEM=OFF -DNOVERSIONINFOUPDATE=ON \
  -DCMAKE_Pascal_FLAGS="-k--allow-shlib-undefined -k$PWD/toolchain/csu_stub.o"
cmake --build build -j2
```

`NOVIDEOREC=ON` desactiva la grabación de vídeo (único uso de ffmpeg).
Resultado en `build/bin/`: `hwengine` (2,1 MB, ELF aarch64, stripped),
`libhwlua.so.1` y `libphyslayer.so.1.0`. El motor no enlaza `libGL`
directamente: lo carga vía SDL (`SDL_VIDEO_GL_DRIVER` apunta al gl4es
incluido). Símbolo glibc máximo: 2.34 (en Knulli ya funcionó hasta 2.38).
El RUNPATH conserva una ruta absoluta de la VM de build además de
`$ORIGIN`; en la consola esa ruta no existe y manda `LD_LIBRARY_PATH`,
así que es inofensivo pero queda anotado.

## Librerías incluidas (mínimas a propósito)

El firmware pone SDL2, libc, libm y libz (probado en AssaultCube y
OpenSoldat). El resto va en `hedgewars/libs.aarch64/`:

- SDL2_image/mixer/ttf **compilados en mínimo** en vez de usar los de
  Ubuntu: image solo PNG (libpng), mixer solo OGG con stb_vorbis y WAV,
  ttf sin harfbuzz. Los de Ubuntu arrastraban fluidsynth, glib, tiff,
  webp, mpg123, opus… (~35 librerías) para formatos que el juego no usa:
  todos los sonidos/música son `.ogg` y todas las imágenes `.png`.
- SDL2_net y PhysFS de Ubuntu noble arm64 (solo dependen de SDL2/libc).
- libpng16, libfreetype (+ brotli, bz2) de Ubuntu noble arm64.
- `libhwlua.so.1` y `libphyslayer.so.1.0` del propio build.

Cierre completo verificado con `readelf`: fuera de lo incluido solo quedan
SDL2, libc, libm, libz y el loader. Glibc máximo del conjunto: 2.34.

Comandos de los SDL mínimos (con `PKG_CONFIG_LIBDIR`/`PKG_CONFIG_SYSROOT_DIR`
apuntando al sysroot):

```bash
cmake -S SDL2_image-2.8.2 -B sdl-build/image \
  -DCMAKE_TOOLCHAIN_FILE=$PWD/toolchain/aarch64.cmake -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_SHARED_LIBS=ON -DSDL2IMAGE_VENDORED=OFF -DSDL2IMAGE_BACKEND_STB=OFF \
  -DSDL2IMAGE_DEPS_SHARED=OFF -DSDL2IMAGE_JPG=OFF -DSDL2IMAGE_TIF=OFF \
  -DSDL2IMAGE_WEBP=OFF -DSDL2IMAGE_AVIF=OFF -DSDL2IMAGE_JXL=OFF \
  -DSDL2IMAGE_SAMPLES=OFF -DSDL2IMAGE_TESTS=OFF
cmake -S SDL2_mixer-2.8.0 -B sdl-build/mixer \
  -DCMAKE_TOOLCHAIN_FILE=$PWD/toolchain/aarch64.cmake -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_SHARED_LIBS=ON -DSDL2MIXER_VENDORED=OFF -DSDL2MIXER_VORBIS=STB \
  -DSDL2MIXER_FLAC=OFF -DSDL2MIXER_MOD=OFF -DSDL2MIXER_MP3=OFF \
  -DSDL2MIXER_MIDI=OFF -DSDL2MIXER_OPUS=OFF -DSDL2MIXER_WAVPACK=OFF \
  -DSDL2MIXER_GME=OFF -DSDL2MIXER_CMD=OFF -DSDL2MIXER_SAMPLES=OFF
cmake -S SDL2_ttf-2.22.0 -B sdl-build/ttf \
  -DCMAKE_TOOLCHAIN_FILE=$PWD/toolchain/aarch64.cmake -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_SHARED_LIBS=ON -DSDL2TTF_VENDORED=OFF -DSDL2TTF_HARFBUZZ=OFF \
  -DSDL2TTF_SAMPLES=OFF
```

## Protocolo IPC y driver

Del código upstream (`QTfrontend/game.cpp`, `QTfrontend/net/tcpBase.cpp`,
`QTfrontend/net/proto.cpp`, `hedgewars/uIO.pas`, `hedgewars/hwengine.pas`):

1. El frontend escucha en `127.0.0.1:<puerto efímero>` y lanza
   `hwengine --internal --port N --prefix <Data> --user-prefix <user>
   --locale es.txt --width 640 --height 480 --fullscreen ...`
   (`--internal` tiene que ser el primer argumento). El motor conecta.
2. Mensajes con prefijo de 1 byte de longitud + payload (máx. 250 bytes).
3. El motor manda `C` (pide configuración) y luego `?`
   (`SendIPCAndWaitReply`). El frontend responde a `C` con la
   configuración completa y a `?` con `!` (pong). La configuración tiene
   que estar completa **antes** del pong: el motor se bloquea esperando y
   después comprueba que todos los parámetros de init estén puestos
   (`InitStepsFlags = cifAllInited`).
4. Configuración (igual que `HWGame::commonConfig()` +
   `GameCFGWidget::getFullConfig()` + `HWTeam::teamGameConfig()`):
   `TL` (partida local), `etheme`, `eseed {uuid}`, `e$gmflags 8192`
   (esquema Default: solo orden aleatorio), `e$damagepct`, `e$turntime`
   en ms, `e$inithealth`, `e$sd_turns`, `e$casefreq`, `e$minestime`,
   `e$minesnum`, `e$minedudpct`, `e$explosives`, `e$airmines`,
   `e$healthprob`, `e$hcaseamount`, `e$waterrise`, `e$healthdec`,
   `e$ropepct`, `e$getawaytime`, `e$worldedge`, `e$template_filter`,
   `e$feature_size`, `e$mapgen 0` (isla generada), `e$scriptparam`, y por
   equipo: `eammloadt/eammprob/eammdelay/eammreinf` (esquema de armas
   Default de `QTfrontend/weapons.h`, 59 armas) + `eammstore`, y el
   equipo con `eaddteam <md5> <color decimal> <nombre>`, `egrave`,
   `efort`, `evoicepack Default_es`, `eflag hedgewars` y por erizo
   `eaddhh <dificultad> <salud> <nombre>` + `ehat <sombrero>`
   (dificultad 0 = humano, 1 = IA más dura … 5 = más fácil).
5. Durante la partida el motor manda estadísticas (`i...`), chat (`s...`),
   estado (`q` terminada, `Q` interrumpida, `H` parada) y errores
   fatales (`E...`). En local no hay que responder nada; el driver los
   registra en el log. Salida limpia con `eforcequit` si llega SIGTERM.

El driver se probó contra un motor falso que habla el protocolo (envía
`C`/`?`, recibe los 61 mensajes de configuración en orden y el pong al
final). El motor real se ejecutó bajo QEMU aarch64 con SDL dummy:
arranca, inicializa SDL, SDL_ttf y SDL_image, y solo se detiene al crear
la ventana OpenGL porque el driver dummy no tiene GL, como era de
esperar; la ventana GL y el IPC completo quedan para el hardware real.

`--raw-quality 498` es el nivel de calidad 2 del frontend
(`translateQuality`): terreno difuminado, sin copos, salpicadura simple,
agua 2D, explosiones simples y menú de armas sin animación. Pensado para
la Mali-G31 y 1 GB de RAM; los tooltips quedan activados.

## Controles

El motor tiene binds nativos de joystick (`j0b0`, ejes, hats) pero sin
mapeo por defecto útil, y el menú de armas se maneja con cursor. Se deja
todo a gptokeyb como teclado/ratón (`hedgewars/hedgewars.gptk`), que es la
entrada para la que el motor está diseñado, y los binds nativos quedan sin
asignar para que no haya doble entrada:

- Cruceta / stick izquierdo: andar y ángulo (flechas).
- B (rótulo Nintendo): salto largo (Enter). A: salto alto (Backspace;
  dos veces, hacia atrás). Ojo: gptokeyb nombra por posición y la RG40XX
  rotula al estilo Nintendo; el `.gptk` va comentado línea a línea y en
  el menú A confirma / B vuelve (ver secciones v3.1/v3.2).
- Y mantenido: disparar/cargar potencia (Space).
- X: menú de armas (botón derecho). Stick derecho: cursor/cámara.
  RT: clic para elegir arma o marcar objetivo (botón izquierdo).
- LT mantenido: apuntado preciso (Shift). L1: temporizador (N).
  R1: cambiar de erizo (Tab). L3: pausa (P). R3: buscar erizo (H).
  Select: info (O). Start: menú de salida (Esc).

## Datos y recortes

`Data/` completo salvo recortes seguros y documentados: fuente
`wqy-zenhei.ttc` (17 MB, solo para locales CJK; el español usa
DejaVuSans-Bold), idiomas distintos de español/inglés (el motor carga
`en.txt` y luego `es.txt`), y los `CMakeLists.txt` de build. Quedan
~164 MB de datos (la música son 84 MB y se conserva entera para validar
audio). Portada hecha con arte oficial (mapa Castle + sprite de erizo);
`screenshot.png` es vista previa de mapa oficial a 640×480.

## Riesgos conocidos (histórico, build de validación)

1. **Legibilidad a 640×480**: la mínima oficial es 1024×768. Es el riesgo
   principal del hito. En la consola 16:9 se puede subir la resolución en
   `partida.cfg`.
2. **RAM**: el mínimo oficial es 1 GiB con frontend; el motor solo debería
   ir más ligero, pero hay que medirlo en la RG40XX H (el lanzador anota
   RAM libre antes/después en `log.txt`).
3. **python3 en el firmware**: PortMaster y Knulli/ROCKNIX lo traen, pero
   el lanzador lo comprueba y lo deja en el log; si no estuviera, el
   driver habría que pasarlo a un binario C pequeño.
4. **gl4es**: el motor carga OpenGL vía SDL; el banner de gl4es en
   `log.txt` confirma qué backend GLES enganchó de verdad.
5. Nombre de tecla `enter` en gptokeyb para el salto largo: si A no
   saltara, probar `return` en `hedgewars.gptk`.

## Qué tenía que probar Smok (histórico, ya probado)

1. Instalar el zip por autoinstall y lanzar Hedgewars desde Ports.
2. ¿Entra en la partida? ¿Se lee el texto a 640×480 (nombres, salud,
   menú de armas con Y + stick derecho + RT)?
3. Controles: andar, ángulo, salto A/B, disparo con X mantenido,
   temporizador L1, cambio de erizo R1, pausa L3, salida con Start.
4. ¿La IA juega su turno y la partida puede terminarse? ¿Audio y música?
5. Rendimiento y si sale limpio a la lista de Ports.

Si algo falla: mandar `hedgewars/log.txt` (banner gl4es, `ldd`, mensajes
del driver y del motor, RAM libre).

## Verificación hecha en la VM

- Motor y librerías: ELF aarch64, stripped, NEEDED y glibc máxima ≤ 2.34.
- Driver contra motor falso IPC: handshake `C`/`?`, 61 mensajes de
  configuración en el orden de `commonConfig()` y pong final.
- `bash -n` del lanzador y `py_compile` del driver.
- Paquete: entradas, `testzip`, tamaño y SHA-256 al final del proceso;
  sin «Smok» en README/port.json/launcher/gameinfo (porter: Smok).
- Pendiente entonces de hardware: todo lo demás. Era una build de
  validación; la confirmación llegó con v2/v3 y la v3.2 (abajo).

## Crash v1 en hardware y corrección v2 (2026-12-12)

Primera prueba en la RG40XX H (Knulli): el motor arrancó, SDL/TTF/image
OK, mando detectado, fuentes DejaVu cargadas, y murió con código 54 antes
de conectar por IPC:

```
Loading /Fonts/wqy-zenhei.ttc (12pt)... TTF_OpenFontRW: Passed a NULL font source
```

Causa: la v1 recortó la fuente CJK `wqy-zenhei.ttc` (16,8 MB) como
"segura", pero el motor la carga siempre al inicio: `FontzInit` en
`uVariables.pas` define 6 fuentes (3 DejaVu + 3 wqy) salvo compilación
con `MOBILE`. Sin el archivo, PhysFS devuelve NULL y SDL_ttf aborta.

Corrección elegida (opción a): restaurar `wqy-zenhei.ttc` en
`Data/Fonts/`. Es lo más simple y seguro; la alternativa (parchear la
carga de fuentes o compilar con `-dMOBILE`) ahorra 17 MB pero toca
código/tipos (`THWFont` en `uTypes.pas`) y arriesga otros caminos.
El paquete crece ~17 MB.

Auditoría del resto de recortes de `Data` contra
`src/share/hedgewars/Data`: lo único ausente además de la fuente eran
`CMakeLists.txt` (inofensivos) y locales que no son es/en. El motor no
referencia `tips_*`, `campaigns_*` ni `missions_*` (son del frontend
Qt), pero por prudencia se restauraron los pequeños de es/en
(`tips_es.xml`, `tips_en.xml`, `campaigns_en.txt`, `missions_en.txt`).
`Locale/es.txt`, `es.lua` y `en.txt` ya estaban. Gráficos, temas
(Nature incluido), sonidos y voces `Default_es` estaban completos.

La v2 es idéntica a la v1 salvo esos archivos, `version: 2` en
port.json y la nota en el README. Pendiente de retest en hardware:
que pase de la carga de fuentes, conecte por IPC y entre en partida.

## Menú completo simplificado v3 (2026-12-12)

La v2 se confirmó en hardware (arranca y se juega contra la IA); al
terminar la partida salía al sistema. La v3 añade menú estilo oficial
simplificado para mando y 640×480, en Python como se pidió:

- **Bucle menú → partida → menú** en `driver.py`: el menú se muestra
  antes de cada partida y al terminar se vuelve a él, con opción
  Revancha. Solo se sale al sistema desde el menú (Salir / Start /
  Select). Si el menú no arranca (fallo SDL), se juega una partida
  predefinida como en v2 y queda en el log: el port no se queda tirado.
- **Render**: SDL2 pelado vía `ctypes` sobre la libSDL2 del firmware.
  pygame no se asume (no está en la VM y no consta en el firmware) y
  tampoco se depende de SDL2_image/SDL2_ttf: fondo y logo oficiales del
  frontend Qt (`QTfrontend/res/Background.png`, `HedgewarsTitle.png`,
  GFDL) y un atlas de fuente DejaVuSans-Bold van pre-renderizados como
  RGBA crudo en `hedgewars/menu/` (generador:
  `~/workspace/hedgewars/gen-menu-assets.py`, con PIL en la VM).
  Resolución lógica 640×480 con `SDL_RenderSetLogicalSize`: en 16:9
  escala con bandas. Texto 26 px en principal, 19 px en configuración,
  resaltado ámbar, panel oscuro semitransparente.
- **Entrada**: teclado vía gptokeyb (cruceta = flechas, A = Enter,
  B = Backspace, Start = Esc, Select = O, X = Space también confirma).
  No se leen eventos de mando SDL para no duplicar entrada con gptokeyb.
- **Opciones**: partida rápida vs IA, dos jugadores (hotseat, ambos
  equipos humanos dificultad 0), configurar partida (modo, tema de
  `Data/Themes` —33 temas reales listados en caliente— más «Aleatorio»,
  tamaño de mapa `template_filter`, erizos 1–8, salud 50–200,
  dificultad IA 1–5, esquema de armas, tiempo por turno 15–120 s),
  revancha y salir. Todo cableado por IPC con los mismos mensajes de
  `commonConfig()`; los 13 esquemas de armas oficiales salen de
  `cDefaultAmmos` (`hwconsts.cpp.in` + `weapons.h`): Default, Crazy,
  Pro Mode, Shoppa, Clean Slate, Minefield, Thinking with Portals, One
  of Everything, Highlander, Balanced Random Weapon, Construction Mode,
  Shoppa Pro y HedgeEditor, con etiquetas en español en el menú.
- **Persistencia**: ajustes en `hedgewars/user/menu.cfg` (se guardan al
  jugar/salir); `partida.cfg` sigue mandando como valores iniciales y
  gana claves nuevas compatibles (`mode`, `weapons`, `team1_name`,
  `team2_name`, `team2_hotseat_name`; tema admite `Aleatorio`).
- **Límites honestos**: sin editor de equipos ni selector visual de
  mapa (mapa generado por tema/semilla), sin campaña ni online, sin
  teclado en pantalla para nombres (se editan en `partida.cfg`), y el
  menú no muestra quién ganó (las stats IPC no se parsean; solo
  «Partida terminada» y revancha).
- **Verificación en VM**: lógica `MenuState` pura testeada (navegación,
  hotseat, cambios de tema/armas/dificultad/turno, volver/salir,
  revancha), `build_config` para ia/hotseat/Aleatorio con 61 mensajes
  y dificultades correctas, render SDL con driver dummy + capturas de
  menú principal y configuración revisadas visualmente, y bucle
  completo menú → motor falso IPC → menú → revancha con persistencia
  de `user/menu.cfg`. Ojo: en el menú SIGTERM/SIGINT vuelven a
  `SIG_DFL` (el handler amable de `run_match` solo vale en partida).
  Pendiente de hardware: navegación real con mando, KMSDRM del menú,
  hotseat, vuelta al menú tras batalla y salida limpia.

## v4 — botones A/B y X/Y intercambiados en partida

Probada la v3 en hardware (menú OK, partida jugable), el tester pidió
intercambiar las parejas A/B y X/Y porque se sentían cambiadas. Nuevo
mapeo en partida: **B** salto largo (Enter), **A** salto alto
(Backspace; dos veces salto hacia atrás), **Y** mantener para
disparar/cargar (Space), **X** menú de armas (botón derecho ratón).
Resto igual.

Ojo con el mapeo compartido: hay un solo `hedgewars.gptk` para menú y
partida, y el menú lee por SDL las teclas que gptokeyb genera. Para que
la navegación del menú siga siendo **A confirmar / B volver**, en
`menu.py` `KEY_ACTIONS` ahora mapea Backspace (lo que envía A) a
`confirm` y Return (lo que envía B) a `back`; Space (Y) también
confirma y X (botón derecho) no hace nada en el menú. Con teclado
físico, Enter en el menú equivale a volver (KP Enter confirma).

## v5 — todo lo que el motor permite sin Qt

Investigado en el frontend upstream (`QTfrontend/game.cpp`,
`ui/widget/gamecfgwidget.cpp`, `model/gameSchemeModel.cpp`, `team.cpp`,
`ui/page/pagegamestats.cpp`, `net/tcpBase.cpp`, `hwform.cpp`) y en el
motor (`hedgewars/uIO.pas`, `uCommandHandlers.pas`, `uConsts.pas`,
`uLand.pas`, `uScript.pas`). Implementado y cableado por IPC:

1. **Campaña/misiones/entrenamiento**: `SendTrainingConfig`/
   `SendCampaignConfig` = `TL` + equipo de misión
   (`esetmissteam`/`eaddmisshh`, 8 erizos, salud 100, con la
   personalización del equipo 1) + `eseed` + `escript
   Missions/.../*.lua`. Menú: 2 campañas (misiones desde
   `campaign.ini`), entrenamiento (5), desafíos (15) y escenarios (13),
   orden de `order.cfg`, etiquetas en español salvo nombres de misión
   de campaña (inglés en los datos; no hay `missions_es.txt` upstream).
   Variables de progreso `V?/V!` (campaña) y `v?/v!` (misión): el motor
   manda `V?<nombre>\0` / `V!<nombre> <valor>\0` (sin espacio tras `?`,
   con NUL final, `uScript.pas`) y espera `V.<valor>`; se persisten en
   `user/mission-vars.cfg` en vez del `.hwt` del frontend.
2. **Equipos**: nombre (lista de presets; sin teclado en pantalla),
   sombrero (298 de `Data/Graphics/Hats`, A salta de 10 en 10), voz
   (15 packs, `Default_es` primero), color (9 de
   `HW_TEAMCOLOR_ARRAY`), tumba (39), fuerte (17) y bandera (curada:
   hedgewars/spain/pirata/calaveras). Mismos mensajes que
   `HWTeam::teamGameConfig()`. Ambos equipos; el 2 sirve para IA y
   hotseat (nombre según modo).
3. **Mapas**: 50 mapas fijos (`emap <nombre>` + `e$mapgen 5` como el
   frontend; el motor carga el mapa porque `emap` fija la ruta actual,
   `uLand.pas`; tema desde la primera línea de `map.cfg`). Generados:
   isla (0), laberinto (1) y perlin (2) con `e$maze_size`, fuertes (4).
   Sin vista previa visual: elegir por nombre.
4. **Opciones de juego**: estilos multijugador (`escript
   Scripts/Multiplayer/<estilo>.lua`, 21 scripts, primer mensaje tras
   `TL` como en `getFullConfig`), los 25 flags de
   `getGameFlags()` (Rey, artillería, vampirismo, karma, gravedad
   baja, sin/más viento, etc.) y los 15 numéricos del esquema (daño,
   muerte súbita, cajas, minas/defectuosas, barriles, minas aéreas,
   salud de caja, agua, cuerda, huida, borde del mundo). Todo en
   «Opciones avanzadas» con scroll; persistido en `user/menu.cfg`.
5. **Resultado**: stats `i<tipo><info>` parseadas como
   `PageGameStats`: `r` ganador, `P` clasificación (color, bajas,
   nombre), `K` erizos caídos, `D` mejor tiro, `k` mejor asesino,
   `c` logro personalizado. Pantalla de resultado con revancha /
   repetición / menú principal.
6. **Repetición y guardado**: grabación como el frontend
   (`tcpBase.cpp` + `hwform.cpp::GetRecord`): configuración enviada +
   comandos sincronizados del motor; terminada (`q`) →
   `user/Demos/LastRound.hwd` con `\x02TL`→`\x02TD`; interrumpida
   (`Q`/`H`) → `user/Saves/LastRound.hws` con `\x02TL`→`\x02TS`.
   Reproducción: se envía el buffer entero antes del pong al `?`
   (flush de `toSendBuf`), sin responder al `C`. Entradas en «Jugar»
   solo si el archivo existe.
7. **Ayuda/Acerca de**: pantallas de texto con scroll (controles v4).
8. **Audio**: `--volume`, `--nomusic`, `--nosound` como el frontend;
   persistidos.

Investigado y **no** viable sin Qt/red/editor (límites honestos):
online con lobby/chat (servidor Haskell + frontend de red), editor de
mapas (dibujado `edraw` necesitaría editor táctil/mando nuevo), editor
completo de equipos (nombres de erizo individuales y teclado en
pantalla), vista previa de mapa en el menú (habría que pre-renderizar
los `preview.png` a RGBA; posible en v6), gráfico de salud de stats
(`iH`, no se dibuja), y nombres de misión de campaña en español (no
existen upstream).

Verificación en VM: lógica `MenuState` (navegación por submenús,
lanzamiento de misión/campaña, equipos, mapa/estilo/avanzadas,
resultado, ayuda), `build_config` (mapa fijo+tema de `map.cfg`,
estilo, flags Rey+orden aleatorio, laberinto con `maze_size`,
fuertes), `build_mission_config` (esetmissteam, 8 eaddmisshh),
`parse_stats`, y motor falso IPC: misión con variables `V?/V!`
persistidas, grabación `.hwd` con cabecera `TD` y reproducción
enviando el buffer antes del pong. Capturas SDL dummy de principal,
configurar, avanzadas y resultado revisadas (pie de lista ajustado a
9 filas visibles para que no se corte). Pendiente de hardware: que
una misión/campaña arranque y se juegue, repetición/guardado reales,
y que los cambios de equipo/mapa/estilo se vean en partida.

## v6: reempaquetado (la v5 no autoinstalaba)

Smok instaló y probó la v3; la v4 no llegó a probarla y la v5 no se
autoinstaló. Comparación de zips: v3 y v4 se crearon con el método
determinista de siempre (python zipfile: todo deflate, timestamps
1980, sin campos extra, extract_version 20, orden fijo con
Hedgewars.sh/README.md/gameinfo.xml/port.json primero). La v5 se creó
con el `zip` del sistema: 1243 entradas almacenadas sin comprimir
(compress_type 0, extract_version 10), campos extra UT/Unix en las
3390 entradas, timestamps reales y orden distinto. Estructura,
port.json (versión 5), gameinfo.xml y contenido eran correctos e
idénticos en estructura a la v3 (mismas 3390 entradas, solo cambiaban
README, driver.py, menu.py, partida.cfg y port.json), así que el
sospechoso es el formato de zip que PortMaster/Knulli no aceptó en
autoinstall.

La v6 es el mismo contenido que la v5 reempaquetado con el método de
la v3 (mismo orden, atributos y formato; verificado), con
`version: 6` en port.json para que PortMaster lo acepte sobre una
posible instalación parcial de la v5. Lección: empaquetar siempre con
el método determinista, nunca con el zip del sistema.

## v3.1 (botón de aceptar en el menú)

Smok se queda con la v3 (partidas rápidas; la campaña etc. de
v5/v6 no le funcionaba bien y la v6 seguía sin autoinstalarse por
causa desconocida; no se persigue ahora). En la v3 el menú confirmaba
con el botón rotulado B: gptokeyb nombra los botones por posición
(a = sur, b = este) y la RG40XX los rotula al estilo Nintendo
(B = sur, A = este), así que `a = enter` caía en el botón rotulado B.
Arreglo solo en `menu.py` KEY_ACTIONS: Backspace (rotulado A) =
confirmar, Return (rotulado B) = volver, y se quita Space como
confirmar. El mapeo en partida no cambia (gptk intacto salvo
comentarios): rotulado B salto largo, A salto alto, Y disparar,
X menú de armas. Paquete `hedgewars-portmaster-v3.1.zip` desde el
contenido v3, método determinista, `version: 7` en port.json para
que PortMaster lo acepte sobre v3 y sobre una posible parcial de v6.
Post de Telegram en `post-telegram.md`.


## v3.2 (autoinstall: port.json version es el esquema, máximo 4)

Causa raíz del FAILURE de autoinstall (v3.1/v5/v6): `version` en
`port.json` es la versión del esquema de PortMaster (máximo 4), no la
del paquete; subirla por paquete hace que PortMaster lo rechace sin
extraer nada. Correlación perfecta: v3 (version 3) instaló; v3.1 (7),
v5 (5), v6 (6) fallaron. Regla: `version: 4` fijo siempre; la versión
del paquete va en el nombre del zip.

`hedgewars-portmaster-v3.2.zip` = contenido exacto de v3.1 con solo
`port.json` version 7→4, empaquetado determinista, 3.390 entradas,
169.497.735 bytes, MD5 `795b53ec4932cab1275b494802afa912`,
SHA-256 `e35818bb9eef425601c7e0097f74585312518ad98b8061dac7143fef592e4597`.
Nombre v3.2 para no confundir con la v3.1 rota. Confirmado en hardware:
la v3.2 autoinstala bien y es la versión que se comparte (release v3.2
con este zip; notas en `RELEASE-v3.2.md`).

Estado que queda: experimental/POC confirmado en RG40XX H/Knulli (menú
propio, IA, hotseat, configuración, revancha, español upstream); sin
online ni lobby/chat (viven en el frontend Qt y su servidor), sin
campaña ni editor en esta versión; la v5 completa quedó aparcada sin
probar entera en hardware. Otros dispositivos y firmwares sin probar.
