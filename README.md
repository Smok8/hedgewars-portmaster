# 🦔 Hedgewars para PortMaster (experimental)

📸 **Capturas del port (640×480):**

![Portada](screenshots/cover.png)
![En juego](screenshots/screenshot.png)

Port de [Hedgewars](https://hedgewars.org) a PortMaster para consolas
Linux portátiles (H700 y similares), probado en una **Anbernic
RG40XX H** (Mali-G31, 1 GB RAM, 640×480, Knulli). Hedgewars es un
juego libre de artillería por turnos estilo Worms, pero con erizos
armados hasta los dientes: bazucas, granadas, dinamita y venganza por
turnos. 🌐 Web oficial: https://hedgewars.org ·
📸 [Capturas oficiales](https://www.hedgewars.org/media.html)

![Hedgewars en juego](https://www.fosslinux.com/wp-content/uploads/2020/08/9.-HedgeWars.png)

*Captura de Hedgewars en partida (vía
[FOSS Linux](https://www.fosslinux.com/42699/best-linux-games-2020-edition.htm)).
Debajo, capturas oficiales de la versión 1.0.0 (Wuzzy, vía hedgewars.org):*

| ![Bazuca](https://www.hedgewars.org/images/screenshots/1_0_0-bazooka_m.png) | ![Fuertes](https://www.hedgewars.org/images/screenshots/1_0_0-forts_s.png) |
|---|---|
| Bazuca en acción | Modo fuertes |

*Capturas oficiales de escritorio, no de la consola: en la RG40XX H se
juega a 640×480 con menú propio para mando y la interfaz en español.*

> ⚠️ **Estado: experimental / POC.** Funciona y se juega (confirmado
> en hardware), pero no es el Hedgewars completo de escritorio. Se
> comparte para probarlo entre todos, no como versión final.

## ✨ Qué trae la v3.2

- 🎮 Menú propio pensado para mando, estilo oficial simplificado
  (**A** confirma, **B** vuelve).
- 🤖 Partida rápida contra la IA.
- 👥 Dos jugadores en la misma consola (hotseat).
- ⚙️ Configurar partida: tema del mapa (33 temas), tamaño, erizos
  por equipo (1–8), salud, dificultad de la IA, esquema de armas
  (los 13 oficiales) y tiempo por turno.
- 🔁 Revancha al terminar, sin salir al sistema.
- 🇪🇸 Interfaz y voces en español (el español completo que ya trae
  Hedgewars upstream, no una traducción nuestra).
- 💾 Ajustes guardados automáticamente; nombres de equipo editables
  en `partida.cfg`.

La v3.2 es el mismo contenido jugable que la v3.1, con el paquete
corregido para que el autoinstall de PortMaster lo instale bien (la
v3.1 daba FAILURE al instalar). Si ya tenías la v3.1 instalada a
mano, no cambia nada del juego. Las notas están en
[`RELEASE-v3.2.md`](RELEASE-v3.2.md).

## 🛠️ Cómo está hecho

El Hedgewars de escritorio usa un frontend Qt pensado para ratón y
1024×768, que no encaja en una portátil con mando a 640×480. Este
port lo salta por completo:

- **Motor** `hwengine` 1.0.3 (FreePascal + SDL2) compilado en cruzado
  para aarch64, sin frontend Qt ni servidor, con gl4es para el OpenGL
  de escritorio sobre la Mali.
- **Menú propio en Python** (SDL2 vía ctypes, sin pygame), estilo
  oficial simplificado, pensado para mando y 640×480, con fondo y
  logo oficiales.
- **Driver IPC**: el menú recoge tus elecciones y un driver mínimo le
  inyecta la partida al motor por su protocolo interno TCP en
  localhost, igual que haría el frontend oficial.

La historia completa (compilación, protocolo IPC, bugs y pruebas)
está en [`COMO-SE-HIZO.md`](COMO-SE-HIZO.md), el diario técnico
reproducible en [`BUILD.md`](BUILD.md) y el parche del motor en
[`patches/`](patches/).

## 🎮 Controles

| Mando | Acción |
|---|---|
| Menú: cruceta + A/B | Elegir, confirmar / volver (Start/Select: salir) |
| Cruceta / stick izquierdo | Andar y ángulo de tiro |
| B | Salto largo |
| A | Salto alto (dos veces: hacia atrás) |
| Y (mantener) | Disparar / cargar potencia |
| X | Menú de armas (stick derecho mueve el cursor, RT elige) |
| Stick derecho | Cursor / cámara |
| RT | Clic / marcar objetivo |
| LT | Apuntado preciso |
| L1 | Temporizador del arma |
| R1 | Cambiar de erizo |
| L3 / R3 | Pausa / buscar erizo |
| Select / Start | Información del equipo / menú de salida |

Ojo con los rótulos: en la RG40XX los botones van al estilo Nintendo
(B abajo, A a la derecha) y el mapeo ya lo tiene en cuenta; el
detalle está comentado en `hedgewars.gptk`.

## 📦 Instalación

1. Descarga `hedgewars-portmaster-v3.2.zip` de la release.
2. Cópialo sin descomprimir a `/userdata/roms/ports/autoinstall/`
3. Abre PortMaster para que lo instale.
4. Lanza Hedgewars desde la sección Ports.

Necesita unos 180 MB libres, dos sticks analógicos y python3 en el
firmware (Knulli lo trae).

Huellas del paquete v3.2:

- MD5: `795b53ec4932cab1275b494802afa912`
- SHA-256: `e35818bb9eef425601c7e0097f74585312518ad98b8061dac7143fef592e4597`

## 🌐 Online: no hay (y por qué)

Sin online ni lobby/chat: el juego en red de Hedgewars vive en el
frontend Qt y en su servidor, y este port compila solo el motor. Lo
que hay es partida local contra la IA y hotseat en la misma consola.
En `BUILD.md` queda documentado qué se investigó para una versión
más completa (campaña, misiones, mapas fijos…) y por qué la versión
que se comparte es esta v3 sencilla de partidas rápidas.

## ⚠️ Limitaciones

- Sin frontend Qt de escritorio: el menú es propio y simplificado.
- Sin online, sin campaña ni misiones en esta versión.
- Sin editor de equipos; los mapas se generan por tema, sin selector
  visual; nombres de equipo editando `partida.cfg` (sin teclado en
  pantalla).
- Probado en RG40XX H con Knulli a 640×480: se juega, pero la letra
  es pequeña (la mínima oficial es 1024×768). Otros dispositivos y
  firmwares sin probar.

Si lo pruebas, cuenta en qué consola y firmware, y si algo falla
manda el `log.txt` de la carpeta del port.

## 📁 Contenido de este repo

- `menu.py` / `driver.py` — menú y driver IPC propios
- `Hedgewars.sh` / `hedgewars.gptk` — lanzador y mapeo de mando
- `partida.cfg` — valores iniciales y nombres de equipo
- `port.json` / `gameinfo.xml` — metadatos PortMaster
- `patches/` — parche del motor (opción NOFRONTEND)
- `COMO-SE-HIZO.md` — cómo se hizo, de principio a fin
- `BUILD.md` — diario técnico reproducible de compilación y versiones
- `RELEASE-v3.2.md` / `RELEASE-v3.1.md` — notas de versión
- `post-telegram*.md` — textos de presentación

Los datos del juego y los binarios no van en el repo; van en el zip
de la release.

## 📜 Licencia y créditos

Hedgewars es software libre: código GPL-2.0, imágenes y sonidos GFDL.
Port de aprendizaje de **Smok**, sin afiliación con el proyecto
oficial. ¡A explotar erizos! 💥
