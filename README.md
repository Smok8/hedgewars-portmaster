# Hedgewars para PortMaster (experimental) 🦔

Port de [Hedgewars](https://hedgewars.org) a PortMaster para consolas Linux
portátiles (H700 y similares). Hedgewars es un juego libre de artillería por
turnos estilo Worms, pero con erizos armados hasta los dientes: bazucas,
granadas, dinamita y venganza por turnos.

![Hedgewars en juego](https://www.fosslinux.com/wp-content/uploads/2020/08/9.-HedgeWars.png)

*Captura de Hedgewars en partida (vía [FOSS Linux](https://www.fosslinux.com/42699/best-linux-games-2020-edition.htm)).*

> ⚠️ **Estado: experimental / POC.** Funciona y se juega, pero no es el
> Hedgewars completo de escritorio. Se comparte para probarlo entre todos,
> no como versión final.

## 🛠️ Cómo está hecho

El Hedgewars de escritorio usa un frontend Qt pensado para ratón y
1024×768, que no encaja en una portátil con mando a 640×480. Este port lo
salta por completo:

- **Motor** `hwengine` 1.0.3 (FreePascal + SDL2) compilado en cruzado para
  aarch64, sin frontend Qt ni servidor, con gl4es para el OpenGL de
  escritorio sobre la Mali.
- **Menú propio en Python** (SDL2 vía ctypes, sin pygame), estilo oficial
  simplificado, pensado para mando y 640×480, con fondo y logo oficiales.
- **Driver IPC**: el menú recoge tus elecciones y un driver mínimo le
  inyecta la partida al motor por su protocolo interno TCP en localhost,
  igual que haría el frontend oficial.

El detalle completo de compilación está en [BUILD.md](BUILD.md) y el parche
del motor en [patches/](patches/).

## ✨ Qué trae la v3.2

- Menú propio pensado para mando, estilo oficial simplificado
- Partida rápida contra la IA
- Dos jugadores en la misma consola (hotseat)
- Configurar partida: tema del mapa (33 temas), tamaño, erizos por equipo
  (1–8), salud, dificultad de la IA, esquema de armas (los 13 oficiales)
  y tiempo por turno
- Revancha al terminar, sin salir al sistema
- Interfaz y voces en español
- Ajustes guardados automáticamente; nombres de equipo editables en
  `partida.cfg`

## 🎮 Controles

- Menú: cruceta elegir, **A** confirmar, **B** volver, Start/Select salir
- Cruceta / stick izquierdo: andar y ángulo de tiro
- **B**: salto largo · **A**: salto alto (dos veces: hacia atrás)
- **Y** (mantener): disparar / cargar potencia
- **X**: menú de armas (stick derecho mueve el cursor, RT elige)
- Stick derecho: cursor / cámara · RT: clic / marcar objetivo
- LT: apuntado preciso · L1: temporizador del arma
- R1: cambiar de erizo · L3: pausa · R3: buscar erizo
- Select: información del equipo · Start: menú de salida

## 📦 Instalación

1. Descarga `hedgewars-portmaster-v3.2.zip` de la release.
2. Cópialo sin descomprimir a `/userdata/roms/ports/autoinstall/`
3. Abre PortMaster para que lo instale.
4. Lanza Hedgewars desde la sección Ports.

Necesita unos 180 MB libres, dos sticks analógicos y python3 en el firmware
(Knulli lo trae).

Huellas del paquete v3.2:

- MD5: `795b53ec4932cab1275b494802afa912`
- SHA-256: `e35818bb9eef425601c7e0097f74585312518ad98b8061dac7143fef592e4597`

## ⚠️ Limitaciones

- Sin frontend Qt de escritorio: el menú es propio y simplificado
- Sin online ni lobby/chat, sin campaña ni misiones en esta versión
- Sin editor de equipos; los mapas se generan por tema, sin selector visual
- Probado en RG40XX H con Knulli a 640×480: se juega, pero la letra es
  pequeña (la mínima oficial es 1024×768). Otros dispositivos y firmwares
  sin probar

Si lo pruebas, cuenta en qué consola y firmware, y si algo falla manda el
`log.txt` de la carpeta del port.

## 📁 Contenido de este repo

- `menu.py` / `driver.py` — menú y driver IPC propios
- `Hedgewars.sh` / `hedgewars.gptk` — lanzador y mapeo de mando
- `partida.cfg` — valores iniciales y nombres de equipo
- `port.json` / `gameinfo.xml` — metadatos PortMaster
- `patches/` — parche del motor (opción NOFRONTEND)
- `BUILD.md` — cómo se compila todo, reproducible
- `post-telegram*.md` — textos de presentación

Los datos del juego y los binarios no van en el repo; van en el zip de la
release.

## 📜 Licencia y créditos

Hedgewars es software libre: código GPL-2.0, imágenes y sonidos GFDL.
Port de aprendizaje de **Smok**, sin afiliación con el proyecto oficial.
¡A explotar erizos! 💥
