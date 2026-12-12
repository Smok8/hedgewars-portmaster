#!/usr/bin/env python3
# Hedgewars PortMaster - minimal IPC driver (by Smok)
#
# The upstream Qt frontend is bypassed: this driver plays its role for one
# preset local match (player vs AI). Protocol, from upstream source
# (QTfrontend/game.cpp, QTfrontend/net/tcpBase.cpp, hedgewars/uIO.pas):
#
#   * The frontend listens on 127.0.0.1:<ephemeral port> and launches
#     hwengine --internal --port N ... ; the engine connects back.
#   * Messages are length-prefixed: 1 byte length + payload (max 250).
#   * The engine sends "C" (ask for game config) followed by "?"
#     (SendIPCAndWaitReply in hwengine.pas). The frontend answers "C" with
#     the full config and "?" with "!" (pong). The config must be complete
#     before the pong, because the engine blocks waiting for it and then
#     checks that every init parameter was set.
#   * Config payloads: "TL" (local game), then "e<command>" messages
#     (theme, seed, $gmflags, $turntime, ammloadt, addteam, addhh, ...),
#     exactly as HWGame::commonConfig() + GameCFGWidget::getFullConfig()
#     + HWTeam::teamGameConfig() build them.
#   * During the match the engine sends stats ("i..."), chat ("s..."),
#     state changes ("q" finished, "Q" interrupted, "H" halted) and fatal
#     errors ("E..."). We just log them; local play needs no replies.
#
# v3: a gamepad menu (menu.py, official-style simplified) is shown before
# each match and again when it ends; exit only from the menu. Settings
# persist in user/menu.cfg; partida.cfg holds initial defaults and team
# names. If the menu cannot start (SDL failure), one preset match is
# played as in v2 so the port never bricks.
# Python 3 standard library only.

import hashlib
import os
import random
import signal
import socket
import subprocess
import sys
import uuid

# Official weapon schemes from QTfrontend/hwconsts.cpp.in + weapons.h
# (cDefaultAmmos): (quantity, probability, delay, crate) lines, 59 weapons.
WEAPON_SCHEMES = {
    'Default': ("93919294221991210322351110012000000002111001010111110001000", "04050405416006555465544647765766666661555101011154111111107", "00000000000002055000000400070040000000002200000006000200000", "13111103121111111231141111111111111112111111111111111111111"),
    'Crazy': ("99999999999999999929999999999999992999999999999999929991909", "11111101111111111111111111111111111111111111111111111111101", "00000000000000000000000000000000000000000000000000000000000", "13111103121111111231141111111111111112111111111111111111111"),
    'Pro Mode': ("90900090000000000000090000000000000000000000000000000000000", "00000000000000000000000000000000000000000000000000000000000", "00000000000002055000000400070040000000002000000000000200000", "11111101111111111111111111111111111111111111111111111111111"),
    'Shoppa': ("00000099000000000000000000000000000000000000000000000000000", "44444100442444022101121212224220000000020004000100110010101", "00000000000000000000000000000000000000000000000000000000000", "11111101111111111111111111111111111111111111111111111111111"),
    'Clean Slate': ("10100090000100000110000000000000000000000000000010000000000", "04050405416006555465544647765766666661555101011154111211104", "00000000000000000000000000000000000000000000000000000200000", "13111103121111111231141111111111111112111111111111111111111"),
    'Minefield': ("00000099000900000003000000000000000000000000000000000000000", "00000000000000000000000000000000000000000000000000000000000", "00000000000002055000000400070040000000002000000006000200000", "11111101111111111111111111111111111111111111111111111111111"),
    'Thinking with Portals': ("90000090020000000021000000000000001100000900000000000000000", "04050405416006555465544647765766666661555101011154111211102", "00000000000002055000000400070040000000002000000006000200000", "13111103121111111231141111111111111112111111111111111111111"),
    'One of Everything': ("11111191111111111111111111111111111111111111111111111111101", "11111101111111111111111111111111111111111111111111111111101", "00000000000000000000000000000000000000000000000000000000000", "11111101111111111111111111111111111111111111111111111111111"),
    'Highlander': ("11111191111111111111019111111111100101111101111001001011101", "00000000000000000000000000000000000000000000000000000000000", "00000000000000000000000000000000000000000000000000000000000", "00000000000000000000000000000000000000000000000000000000000"),
    'Balanced Random Weapon': ("33323392332332322323233131122113000003232203022022200020301", "00000000000000000000000000000000111110000000000000000000000", "00000000000000000000000000000000000000000000000000000000000", "11111101111111111111111111111111111111111111111111111111111"),
    'Construction Mode': ("11000190000000100100900000000000000000000000000000000000000", "11111101111111100100011111101111111111111101111100101110101", "00000000000000000000000000000000000000000000000000000000000", "11111101111111111111111111111111111111111111111111111111111"),
    'Shoppa Pro': ("00000099000000000000000000000000000000000000000000000000000", "44444000440444000000000000004000000000000000000000000000000", "00000000000000000000000000000000000000000000000000000000000", "11111101111111111111111111111111111111111111111111111211111"),
    'HedgeEditor': ("00000090000000000000000000000000000000000000000000000000000", "00000000000000000000000000000000000000000000000000000000000", "00000000000000000000000000000000000000000000000000000000000", "11111101111111111111111111111111111111111111111111111111111"),
}

# Team colours: first two entries of HW_TEAMCOLOR_ARRAY (QTfrontend/hwconsts.h),
# sent as decimal RGB like HWTeam::teamGameConfig() does.
COLOR_PLAYER = 0xFF0204  # red
COLOR_AI = 0x4980C1      # blue

DEFAULTS = {
    "mode": "ia",             # ia = player vs AI, hotseat = two players
    "theme": "Nature",        # Data/Themes/<theme> or Aleatorio
    "weapons": "Default",     # official weapon scheme name
    "team1_name": "Smok",
    "team2_name": "IA",       # vs AI; hotseat uses team2_hotseat_name
    "team2_hotseat_name": "Jugador 2",
    "seed": "",               # empty = random map every launch
    "template_filter": "2",   # 0 all, 1 small, 2 medium, 3 large, 4 cavern, 5 wacky
    "feature_size": "12",     # map feature size (frontend default)
    "turntime": "45",         # seconds per turn
    "health": "100",          # initial health per hedgehog
    "hogs": "4",              # hedgehogs per team (1-8)
    "ai_difficulty": "3",     # 1 hardest ... 5 easiest (0 would be human)
    "width": "640",
    "height": "480",
}


def log(msg):
    print("[driver] " + msg, flush=True)


def load_config(path, cfg=None):
    cfg = dict(DEFAULTS) if cfg is None else cfg
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                if key in cfg:
                    cfg[key] = value.strip()
    except OSError as exc:
        log("no se pudo leer %s (%s); sigo con los valores actuales"
            % (path, exc))
    return cfg


PERSIST_KEYS = ["mode", "theme", "template_filter", "feature_size",
                "turntime", "health", "hogs", "ai_difficulty", "weapons"]


def save_settings(path, cfg):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("# Ajustes del menu de Hedgewars (se guardan solos)\n")
            for key in PERSIST_KEYS:
                fh.write("%s = %s\n" % (key, cfg[key]))
    except OSError as exc:
        log("no se pudieron guardar los ajustes: %s" % exc)


def team_messages(name, color, difficulty, health, hog_names, hat, grave, fort):
    # Same sequence as HWTeam::teamGameConfig() in QTfrontend/team.cpp.
    owner_hash = hashlib.md5(name.encode("utf-8")).hexdigest()
    msgs = [
        "eaddteam %s %d %s" % (owner_hash, color, name),
        "egrave " + grave,
        "efort " + fort,
        "evoicepack Default_es",
        "eflag hedgewars",
    ]
    for hog in hog_names:
        msgs.append("eaddhh %d %d %s" % (difficulty, health, hog))
        msgs.append("ehat " + hat)
    return msgs


def build_config(cfg):
    """Full match config, mirroring commonConfig()+getFullConfig()."""
    seed = cfg["seed"] or "{%s}" % uuid.uuid4()
    health = int(cfg["health"])
    hogs = max(1, min(8, int(cfg["hogs"])))
    theme = cfg["theme"]
    if theme == "Aleatorio":
        import menu as menu_mod
        theme = random.choice(menu_mod.list_themes(
            os.path.dirname(os.path.abspath(__file__)))[1:])
        log("tema aleatorio elegido: " + theme)
    msgs = ["TL"]
    msgs.append("etheme " + theme)
    msgs.append("eseed " + seed)
    # Default scheme (gameSchemeModel.cpp defaultScheme): only the
    # "random order" flag (0x2000) is set in $gmflags.
    msgs.append("e$gmflags 8192")
    msgs.append("e$damagepct 100")
    msgs.append("e$turntime %d" % (int(cfg["turntime"]) * 1000))
    msgs.append("e$inithealth %d" % health)
    msgs.append("e$sd_turns 15")
    msgs.append("e$casefreq 5")
    msgs.append("e$minestime 3000")
    msgs.append("e$minesnum 4")
    msgs.append("e$minedudpct 0")
    msgs.append("e$explosives 2")
    msgs.append("e$airmines 0")
    msgs.append("e$healthprob 35")
    msgs.append("e$hcaseamount 25")
    msgs.append("e$waterrise 47")
    msgs.append("e$healthdec 5")
    msgs.append("e$ropepct 100")
    msgs.append("e$getawaytime 100")
    msgs.append("e$worldedge 0")
    msgs.append("e$template_filter " + cfg["template_filter"])
    msgs.append("e$feature_size " + cfg["feature_size"])
    msgs.append("e$mapgen 0")  # 0 = randomly generated island
    msgs.append("e$scriptparam ")

    player_hogs = ["Puas", "Bola", "Pincho", "Erizo", "Tuerca", "Nube",
                   "Roca", "Vela"][:hogs]
    if cfg["mode"] == "hotseat":
        rival_hogs = ["Punta", "Luna", "Brisa", "Coral", "Duna", "Faro",
                      "Gota", "Humo"][:hogs]
        rival = team_messages(cfg["team2_hotseat_name"], COLOR_AI, 0,
                              health, rival_hogs, "Bandit", "Simple",
                              "Island")
    else:
        rival_hogs = ["CPU-1", "CPU-2", "CPU-3", "CPU-4", "CPU-5",
                      "CPU-6", "CPU-7", "CPU-8"][:hogs]
        rival = team_messages(cfg["team2_name"], COLOR_AI,
                              int(cfg["ai_difficulty"]), health, rival_hogs,
                              "Bandit", "Simple", "Island")
    teams = [
        team_messages(cfg["team1_name"], COLOR_PLAYER, 0, health,
                      player_hogs, "NoHat", "Statue", "Plane"),
        rival,
    ]
    ammo = WEAPON_SCHEMES.get(cfg["weapons"], WEAPON_SCHEMES["Default"])
    for team in teams:
        # Weapon scheme per team, then the team itself (commonConfig order).
        msgs.append("eammloadt " + ammo[0])
        msgs.append("eammprob " + ammo[1])
        msgs.append("eammdelay " + ammo[2])
        msgs.append("eammreinf " + ammo[3])
        msgs.append("eammstore")
        msgs.extend(team)
    return msgs


def frame(payload):
    data = payload.encode("utf-8")[:250]
    return bytes([len(data)]) + data


def run_match(gamedir, engine, cfg):
    width = os.environ.get("HW_WIDTH", cfg["width"])
    height = os.environ.get("HW_HEIGHT", cfg["height"])

    os.makedirs(os.path.join(gamedir, "user", "Data"), exist_ok=True)
    os.makedirs(os.path.join(gamedir, "user", "Logs"), exist_ok=True)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]

    args = [
        engine, "--internal",  # must be the first argument
        "--port", str(port),
        "--prefix", os.path.join(gamedir, "Data"),
        "--user-prefix", os.path.join(gamedir, "user"),
        "--locale", "es.txt",
        "--width", width,
        "--height", height,
        "--fullscreen",
        "--fullscreen-width", width,
        "--fullscreen-height", height,
        "--frame-interval", "10",
        "--volume", "80",
        # Quality level 2 of the frontend (translateQuality): blurry land,
        # no flakes, plain splash, 2D water, simple explosions, fast menu.
        "--raw-quality", "498",
        "--nick", "U21vaw==",  # base64 "Smok", like the frontend sends
    ]
    log("lanzando: " + " ".join(args))
    proc = subprocess.Popen(args)

    stop = {"requested": False}

    def on_signal(signum, _frame):
        stop["requested"] = True
        log("senal %d recibida; pido salida limpia al motor" % signum)

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)

    server.settimeout(1.0)
    conn = None
    for _ in range(30):
        if proc.poll() is not None:
            log("ERROR: el motor salio con codigo %d antes de conectar "
                "por IPC" % proc.returncode)
            server.close()
            return proc.returncode or 1
        try:
            conn, _addr = server.accept()
            break
        except socket.timeout:
            continue
    server.close()
    if conn is None:
        log("ERROR: el motor no conecto por IPC en 30 s")
        proc.kill()
        return 1
    log("motor conectado por IPC (puerto %d)" % port)
    conn.settimeout(1.0)

    config_sent = False
    buf = b""
    while True:
        if stop["requested"]:
            try:
                conn.sendall(frame("eforcequit"))
            except OSError:
                pass
            stop["requested"] = False
        if proc.poll() is not None:
            break
        try:
            chunk = conn.recv(4096)
        except socket.timeout:
            continue
        except OSError as exc:
            log("error de socket IPC: %s" % exc)
            break
        if not chunk:
            log("el motor cerro la conexion IPC")
            break
        buf += chunk
        while buf and len(buf) > buf[0]:
            length = buf[0]
            payload = buf[1:1 + length]
            buf = buf[1 + length:]
            if not payload:
                continue
            kind = chr(payload[0])
            if kind == "C":
                msgs = build_config(cfg)
                log("enviando configuracion de partida (%d mensajes)" % len(msgs))
                for msg in msgs:
                    log("  -> " + msg)
                    conn.sendall(frame(msg))
                config_sent = True
            elif kind == "?":
                conn.sendall(frame("!"))
                log("pong enviado (configuracion %s)"
                    % ("enviada" if config_sent else "SIN ENVIAR"))
            elif kind == "E":
                log("ERROR FATAL del motor: "
                    + payload[1:].decode("utf-8", "replace"))
            elif kind == "i":
                log("stats: " + payload[1:].decode("utf-8", "replace"))
            elif kind in "QqH":
                log("estado del motor: " + kind)
            elif kind == "s":
                log("chat: " + payload[1:].decode("utf-8", "replace"))
            elif payload.startswith(b"eproto"):
                log("protocolo del motor: "
                    + payload.decode("utf-8", "replace"))
            # Anything else is a synced in-game command; not logged.

    try:
        conn.close()
    except OSError:
        pass
    try:
        code = proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        log("el motor no salio; lo mato")
        proc.kill()
        code = proc.wait()
    log("motor terminado con codigo %d" % code)
    return code


def main():
    gamedir = os.path.dirname(os.path.abspath(__file__))
    if gamedir not in sys.path:
        sys.path.insert(0, gamedir)
    engine = os.environ.get("HWENGINE", os.path.join(gamedir, "hwengine.aarch64"))
    cfg = load_config(os.path.join(gamedir, "partida.cfg"))
    settings_path = os.path.join(gamedir, "user", "menu.cfg")
    if os.path.exists(settings_path):
        cfg = load_config(settings_path, cfg)
    width = os.environ.get("HW_WIDTH", cfg["width"])
    height = os.environ.get("HW_HEIGHT", cfg["height"])

    if os.environ.get("HW_NO_MENU"):
        return run_match(gamedir, engine, cfg)

    import menu as menu_mod
    has_rematch = False
    last_result = ""
    while True:
        # En el menu, SIGTERM/SIGINT deben matar el proceso (el handler de
        # run_match solo vale durante la partida).
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        try:
            choice = menu_mod.run_menu(gamedir, cfg, width, height,
                                       has_rematch, last_result, log)
        except Exception as exc:  # SDL/menu failure: v2 behaviour once
            log("ERROR en el menu (%s); juego partida predefinida" % exc)
            if has_rematch:
                return 1
            return run_match(gamedir, engine, cfg)
        if choice == "exit":
            save_settings(settings_path, cfg)
            log("salida desde el menu")
            return 0
        save_settings(settings_path, cfg)
        code = run_match(gamedir, engine, cfg)
        has_rematch = True
        last_result = "Partida terminada · revancha o cambia de modo"
        log("vuelta al menu (motor codigo %d)" % code)


if __name__ == "__main__":
    sys.exit(main())
