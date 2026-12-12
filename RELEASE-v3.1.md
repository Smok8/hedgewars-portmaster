# Hedgewars para PortMaster v3.1 (experimental) 🦔

Hedgewars es un juego libre de artillería por turnos estilo Worms, pero con
erizos armados hasta los dientes: bazucas, granadas, dinamita y venganza
por turnos. Web oficial: https://hedgewars.org

Port experimental para PortMaster, probado en RG40XX H con Knulli: menú
propio para mando sin pasar por el frontend Qt, partida rápida contra la
IA, dos jugadores en la misma consola (hotseat), configuración de partida
(33 temas, erizos, salud, dificultad, 13 esquemas de armas oficiales,
tiempo por turno), revancha sin salir al sistema e interfaz y voces en
español.

La v3.1 corrige el botón de aceptar del menú: ahora **A** confirma y **B**
vuelve, como debe ser.

## Instalación

Copia `hedgewars-portmaster-v3.1.zip` sin descomprimir a
`/userdata/roms/ports/autoinstall/`, abre PortMaster y lanza Hedgewars
desde Ports. Unos 180 MB libres, dos sticks analógicos y python3 en el
firmware.

## Controles

Menú A confirmar / B volver · B salto largo · A salto alto ·
Y (mantener) disparar · X menú de armas · stick derecho cursor/cámara ·
RT clic · LT apuntado preciso · R1 cambiar de erizo · Start menú de salida.

## Limitaciones

Experimental/POC: sin online ni lobby/chat, sin campaña ni misiones en
esta versión, sin editor de equipos, mapas generados por tema y letra
pequeña a 640×480 (la mínima oficial es 1024×768). Probado solo en
RG40XX H con Knulli; otros dispositivos y firmwares sin probar.

Huellas del paquete:

- MD5: `d4de3719010a505811925e72315d0952`
- SHA-256: `dc07ceeb5cd3ed1ff37e68f00c2a5f5da0fab8ea12eb4247b6d6b72e03c58b7f`

Si lo pruebas, cuenta consola y firmware, y si falla manda el `log.txt`
del port. ¡A explotar erizos! 💥

— Smok

*Hedgewars es software libre: código GPL-2.0, imágenes y sonidos GFDL.
Port de aprendizaje, sin afiliación con el proyecto oficial.*
