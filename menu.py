#!/usr/bin/env python3
# Hedgewars PortMaster - menu principal (by Smok)
#
# Menu estilo oficial simplificado, pensado para mando y 640x480:
# partida rapida contra IA, dos jugadores (hotseat), configurar partida
# y revancha. Se muestra antes de cada partida y al terminar se vuelve
# aqui; solo se sale al sistema desde el menu.
#
# Render: SDL2 pelado via ctypes (libSDL2 del firmware). Sin pygame y sin
# depender de SDL2_image/SDL2_ttf: fondo, logo y atlas de fuente van como
# RGBA crudo en menu/ (arte oficial del frontend, GFDL; fuente
# DejaVuSans-Bold). Resolucion logica 640x480 escalada por SDL, asi que
# en pantallas 16:9 se ve mas grande con bandas laterales.
#
# Entrada: teclado via gptokeyb (cruceta = flechas, Start = Esc,
# Select = O) y clic de raton opcional. Ojo con los rotulos: gptokeyb
# nombra los botones por posicion (a = sur, b = este) y la RG40XX los
# rotula al estilo Nintendo (B = sur, A = este), asi que el boton
# rotulado A envia Backspace y el rotulado B envia Enter. KEY_ACTIONS
# mapea Backspace = confirmar / Enter = volver para que en el menu
# confirme el boton rotulado A y vuelva el rotulado B (v3.1).
# Clic opcional con stick derecho + RT. La logica (MenuState) es pura
# y testeable sin SDL.
#
# Python 3 standard library only.

import ctypes
import json
import os

# --- Opciones configurables -------------------------------------------------

TEMPLATE_LABELS = ["Todos", "Isla pequeña", "Isla mediana", "Isla grande",
                   "Caverna", "Loco"]
DIFFICULTY_LABELS = {1: "Muy difícil", 2: "Difícil", 3: "Normal",
                     4: "Fácil", 5: "Muy fácil"}
WEAPON_LABELS = [
    ("Default", "Clásico"),
    ("Crazy", "Locura"),
    ("Pro Mode", "Pro Mode"),
    ("Shoppa", "Shoppa"),
    ("Clean Slate", "Pizarra limpia"),
    ("Minefield", "Campo de minas"),
    ("Thinking with Portals", "Portales"),
    ("One of Everything", "De todo un poco"),
    ("Highlander", "Highlander"),
    ("Balanced Random Weapon", "Arma aleatoria"),
    ("Construction Mode", "Construcción"),
    ("Shoppa Pro", "Shoppa Pro"),
    ("HedgeEditor", "HedgeEditor"),
]
TURNTIMES = [15, 30, 45, 60, 90, 120]
HEALTHS = [50, 75, 100, 125, 150, 200]
RANDOM_THEME = "Aleatorio"


def list_themes(gamedir):
    """Temas reales de Data/Themes (carpetas), con Aleatorio delante."""
    themes_dir = os.path.join(gamedir, "Data", "Themes")
    try:
        names = sorted(d for d in os.listdir(themes_dir)
                       if os.path.isdir(os.path.join(themes_dir, d))
                       and d != "CrazyMission")
    except OSError:
        names = ["Nature"]
    return [RANDOM_THEME] + names


class MenuState:
    """Logica del menu sin SDL: handle(accion) -> None | ('play',) | ('exit',)

    Acciones: up, down, left, right, confirm, back, exit.
    settings es el dict de partida (se muta al configurar).
    """

    FIELDS = ["mode", "theme", "template_filter", "hogs", "health",
              "ai_difficulty", "weapons", "turntime"]

    def __init__(self, settings, themes, has_rematch=False, last_result=""):
        self.s = settings
        self.themes = themes
        self.has_rematch = has_rematch
        self.last_result = last_result
        self.screen = "main"
        self.index = 0

    # -- items ---------------------------------------------------------------
    def main_items(self):
        items = [("quick", "Partida rápida contra la IA"),
                 ("hotseat", "Dos jugadores"),
                 ("config", "Configurar partida")]
        if self.has_rematch:
            items.append(("rematch", "Revancha"))
        items.append(("exit", "Salir"))
        return items

    def config_rows(self):
        s = self.s
        return [
            ("mode", "Modo", "Contra la IA" if s["mode"] == "ia"
             else "Dos jugadores"),
            ("theme", "Tema del mapa", s["theme"]),
            ("template_filter", "Tamaño del mapa",
             TEMPLATE_LABELS[int(s["template_filter"])]),
            ("hogs", "Erizos por equipo", str(s["hogs"])),
            ("health", "Salud inicial", str(s["health"])),
            ("ai_difficulty", "Dificultad de la IA",
             DIFFICULTY_LABELS[int(s["ai_difficulty"])]),
            ("weapons", "Esquema de armas",
             dict(WEAPON_LABELS).get(s["weapons"], s["weapons"])),
            ("turntime", "Tiempo por turno", "%s s" % s["turntime"]),
            ("play", "¡A jugar!", ""),
            ("back", "Volver", ""),
        ]

    def summary(self):
        s = self.s
        mode = "contra la IA" if s["mode"] == "ia" else "dos jugadores"
        return "%s · %s · %s erizos · %s" % (
            mode, s["theme"], s["hogs"],
            dict(WEAPON_LABELS).get(s["weapons"], s["weapons"]))

    # -- entrada ---------------------------------------------------------------
    def handle(self, action):
        if self.screen == "main":
            return self._handle_main(action)
        return self._handle_config(action)

    def _handle_main(self, action):
        items = self.main_items()
        if action == "up":
            self.index = (self.index - 1) % len(items)
        elif action == "down":
            self.index = (self.index + 1) % len(items)
        elif action in ("back", "exit"):
            return ("exit",)
        elif action == "confirm":
            key = items[self.index][0]
            if key == "quick":
                self.s["mode"] = "ia"
                return ("play",)
            if key == "hotseat":
                self.s["mode"] = "hotseat"
                return ("play",)
            if key == "config":
                self.screen = "config"
                self.index = 0
            elif key == "rematch":
                return ("play",)
            elif key == "exit":
                return ("exit",)
        return None

    def _handle_config(self, action):
        rows = self.config_rows()
        if action == "up":
            self.index = (self.index - 1) % len(rows)
        elif action == "down":
            self.index = (self.index + 1) % len(rows)
        elif action in ("back", "exit"):
            self.screen = "main"
            self.index = 2  # Configurar partida
        elif action in ("left", "right", "confirm"):
            key = rows[self.index][0]
            delta = -1 if action == "left" else 1
            if key == "play":
                if action == "confirm":
                    return ("play",)
            elif key == "back":
                if action == "confirm":
                    self.screen = "main"
                    self.index = 2
            else:
                self._cycle(key, delta)
        return None

    def _cycle(self, key, delta):
        s = self.s
        if key == "mode":
            s["mode"] = "hotseat" if s["mode"] == "ia" else "ia"
        elif key == "theme":
            i = self.themes.index(s["theme"]) if s["theme"] in self.themes else 0
            s["theme"] = self.themes[(i + delta) % len(self.themes)]
        elif key == "template_filter":
            s["template_filter"] = str(
                (int(s["template_filter"]) + delta) % len(TEMPLATE_LABELS))
        elif key == "hogs":
            s["hogs"] = str(max(1, min(8, int(s["hogs"]) + delta)))
        elif key == "health":
            i = HEALTHS.index(int(s["health"])) if int(s["health"]) in HEALTHS else 2
            s["health"] = str(HEALTHS[(i + delta) % len(HEALTHS)])
        elif key == "ai_difficulty":
            s["ai_difficulty"] = str(
                max(1, min(5, int(s["ai_difficulty"]) + delta)))
        elif key == "weapons":
            names = [n for n, _ in WEAPON_LABELS]
            i = names.index(s["weapons"]) if s["weapons"] in names else 0
            s["weapons"] = names[(i + delta) % len(names)]
        elif key == "turntime":
            i = TURNTIMES.index(int(s["turntime"])) \
                if int(s["turntime"]) in TURNTIMES else 2
            s["turntime"] = str(TURNTIMES[(i + delta) % len(TURNTIMES)])


# --- Render SDL2 via ctypes ---------------------------------------------------

SDL_INIT_VIDEO = 0x20
SDL_WINDOW_FULLSCREEN = 0x1
SDL_WINDOW_SHOWN = 0x4
SDL_RENDERER_SOFTWARE = 0x1
SDL_RENDERER_ACCELERATED = 0x2
SDL_TEXTUREACCESS_STATIC = 0
SDL_PIXELFORMAT_ABGR8888 = 376840196  # memoria R,G,B,A en little-endian
SDL_BLENDMODE_BLEND = 1
SDL_QUIT = 0x100
SDL_KEYDOWN = 0x300
SDL_MOUSEBUTTONDOWN = 0x401

KEY_ACTIONS = {
    1073741906: "up",      # SDLK_UP
    1073741905: "down",    # SDLK_DOWN
    1073741904: "left",    # SDLK_LEFT
    1073741903: "right",   # SDLK_RIGHT
    8: "confirm",          # Backspace (boton rotulado A)
    1073741912: "confirm",  # KP Enter
    13: "back",            # Return (boton rotulado B)
    27: "back",            # Escape (Start); en principal = salir
    111: "exit",           # o (Select)
    113: "exit",           # q
}


class _Rect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int), ("y", ctypes.c_int),
                ("w", ctypes.c_int), ("h", ctypes.c_int)]


class _Event(ctypes.Structure):
    _fields_ = [("type", ctypes.c_uint32), ("timestamp", ctypes.c_uint32),
                ("windowID", ctypes.c_uint32), ("state", ctypes.c_uint8),
                ("repeat", ctypes.c_uint8), ("padding2", ctypes.c_uint8),
                ("padding3", ctypes.c_uint8),
                ("scancode", ctypes.c_int32), ("sym", ctypes.c_int32),
                ("mod", ctypes.c_uint16), ("unused", ctypes.c_uint32),
                ("rest", ctypes.c_byte * 32)]


class MenuError(Exception):
    pass


class MenuRenderer:
    def __init__(self, gamedir, width, height):
        self.gamedir = gamedir
        self.assets_dir = os.path.join(gamedir, "menu")
        with open(os.path.join(self.assets_dir, "assets.json"),
                  encoding="utf-8") as fh:
            self.meta = json.load(fh)
        self.sdl = self._load_sdl()
        sdl = self.sdl
        if sdl.SDL_Init(SDL_INIT_VIDEO) != 0:
            raise MenuError("SDL_Init: " + self._err())
        self.window = sdl.SDL_CreateWindow(
            b"Hedgewars", 0, 0, width, height,
            SDL_WINDOW_FULLSCREEN | SDL_WINDOW_SHOWN)
        if not self.window:
            raise MenuError("SDL_CreateWindow: " + self._err())
        self.renderer = sdl.SDL_CreateRenderer(
            self.window, -1, SDL_RENDERER_SOFTWARE)
        if not self.renderer:
            self.renderer = sdl.SDL_CreateRenderer(self.window, -1, 0)
        if not self.renderer:
            raise MenuError("SDL_CreateRenderer: " + self._err())
        sdl.SDL_RenderSetLogicalSize(self.renderer, 640, 480)
        sdl.SDL_SetRenderDrawBlendMode(self.renderer, SDL_BLENDMODE_BLEND)
        sdl.SDL_ShowCursor(0)
        self.tex_bg = self._texture("background.rgba", *self.meta["background"])
        self.tex_title = self._texture("title.rgba", *self.meta["title"])
        self.tex_font = self._texture("font.rgba", *self.meta["font_atlas"])
        self.glyphs = self.meta["glyphs"]
        self._text_cache = {}

    def _load_sdl(self):
        for name in ("libSDL2-2.0.so.0", "libSDL2.so"):
            try:
                sdl = ctypes.CDLL(name)
                break
            except OSError:
                continue
        else:
            raise MenuError("libSDL2 no encontrada")
        vp = ctypes.c_void_p
        sdl.SDL_Init.argtypes = [ctypes.c_uint32]
        sdl.SDL_CreateWindow.restype = vp
        sdl.SDL_CreateWindow.argtypes = [ctypes.c_char_p] + [ctypes.c_int] * 4 \
            + [ctypes.c_uint32]
        sdl.SDL_CreateRenderer.restype = vp
        sdl.SDL_CreateRenderer.argtypes = [vp, ctypes.c_int, ctypes.c_uint32]
        sdl.SDL_CreateTexture.restype = vp
        sdl.SDL_CreateTexture.argtypes = [vp, ctypes.c_uint32, ctypes.c_int,
                                          ctypes.c_int, ctypes.c_int]
        sdl.SDL_UpdateTexture.argtypes = [vp, vp, ctypes.c_char_p, ctypes.c_int]
        sdl.SDL_RenderCopy.argtypes = [vp, vp, vp, vp]
        sdl.SDL_RenderFillRect.argtypes = [vp, vp]
        sdl.SDL_SetRenderDrawColor.argtypes = [vp] + [ctypes.c_uint8] * 4
        sdl.SDL_SetTextureColorMod.argtypes = [vp] + [ctypes.c_uint8] * 3
        sdl.SDL_SetTextureAlphaMod.argtypes = [vp, ctypes.c_uint8]
        sdl.SDL_SetTextureBlendMode.argtypes = [vp, ctypes.c_int]
        sdl.SDL_RenderSetLogicalSize.argtypes = [vp, ctypes.c_int, ctypes.c_int]
        sdl.SDL_PollEvent.argtypes = [vp]
        sdl.SDL_GetError.restype = ctypes.c_char_p
        sdl.SDL_DestroyTexture.argtypes = [vp]
        sdl.SDL_DestroyRenderer.argtypes = [vp]
        sdl.SDL_DestroyWindow.argtypes = [vp]
        sdl.SDL_RenderPresent.argtypes = [vp]
        sdl.SDL_RenderClear.argtypes = [vp]
        sdl.SDL_SetRenderDrawBlendMode.argtypes = [vp, ctypes.c_int]
        sdl.SDL_ShowCursor.argtypes = [ctypes.c_int]
        sdl.SDL_Delay.argtypes = [ctypes.c_uint32]
        sdl.SDL_RenderReadPixels.argtypes = [vp, vp, ctypes.c_uint32, vp,
                                             ctypes.c_int]
        sdl.SDL_CreateRGBSurfaceFrom.restype = vp
        sdl.SDL_CreateRGBSurfaceFrom.argtypes = [vp, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, ctypes.c_int] + [ctypes.c_uint32] * 4
        sdl.SDL_RWFromFile.restype = vp
        sdl.SDL_RWFromFile.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        sdl.SDL_SaveBMP_RW.argtypes = [vp, vp, ctypes.c_int]
        sdl.SDL_FreeSurface.argtypes = [vp]
        sdl.SDL_GetRendererOutputSize.argtypes = [vp, vp, vp]
        return sdl

    def _err(self):
        return (self.sdl.SDL_GetError() or b"?").decode("utf-8", "replace")

    def _texture(self, filename, w, h):
        with open(os.path.join(self.assets_dir, filename), "rb") as fh:
            data = fh.read()
        tex = self.sdl.SDL_CreateTexture(
            self.renderer, SDL_PIXELFORMAT_ABGR8888,
            SDL_TEXTUREACCESS_STATIC, w, h)
        if not tex:
            raise MenuError("SDL_CreateTexture %s: %s" % (filename, self._err()))
        self.sdl.SDL_UpdateTexture(tex, None, data, w * 4)
        self.sdl.SDL_SetTextureBlendMode(tex, SDL_BLENDMODE_BLEND)
        return tex

    def close(self):
        sdl = self.sdl
        for tex in (self.tex_bg, self.tex_title, self.tex_font):
            if tex:
                sdl.SDL_DestroyTexture(tex)
        if self.renderer:
            sdl.SDL_DestroyRenderer(self.renderer)
        if self.window:
            sdl.SDL_DestroyWindow(self.window)
        sdl.SDL_Quit()

    # -- dibujo ---------------------------------------------------------------
    def _rect(self, x, y, w, h, rgba):
        sdl = self.sdl
        sdl.SDL_SetRenderDrawColor(self.renderer, *rgba)
        r = _Rect(x, y, w, h)
        sdl.SDL_RenderFillRect(self.renderer, ctypes.byref(r))

    def text_width(self, text, size):
        glyphs = self.glyphs[str(size)]
        space = glyphs[" "]["adv"] if " " in glyphs else size * 0.35
        return sum(glyphs[ch]["adv"] if ch in glyphs else space
                   for ch in text)

    def draw_text(self, text, x, y, size, rgb, align="left"):
        sdl = self.sdl
        glyphs = self.glyphs[str(size)]
        if align == "center":
            x -= self.text_width(text, size) / 2
        elif align == "right":
            x -= self.text_width(text, size)
        sdl.SDL_SetTextureColorMod(self.tex_font, *rgb)
        sdl.SDL_SetTextureAlphaMod(self.tex_font, 255)
        cx = x
        for ch in text:
            g = glyphs.get(ch)
            if g is None:
                cx += size * 0.35
                continue
            src = _Rect(g["x"], g["y"], g["w"], g["h"])
            dst = _Rect(int(cx), int(y + g["top"]), g["w"], g["h"])
            sdl.SDL_RenderCopy(self.renderer, self.tex_font,
                               ctypes.byref(src), ctypes.byref(dst))
            cx += g["adv"]

    def draw(self, state):
        sdl = self.sdl
        sdl.SDL_RenderCopy(self.renderer, self.tex_bg, None, None)
        if state.screen == "main":
            self._draw_main(state)
        else:
            self._draw_config(state)
        sdl.SDL_RenderPresent(self.renderer)

    def _draw_main(self, state):
        tw, th = self.meta["title"]
        dst = _Rect((640 - tw) // 2, 6, tw, th)
        self.sdl.SDL_RenderCopy(self.renderer, self.tex_title, None,
                                ctypes.byref(dst))
        items = state.main_items()
        panel_y = 158
        self._rect(110, panel_y - 10, 420, len(items) * 46 + 20,
                   (8, 16, 34, 185))
        for i, (_key, label) in enumerate(items):
            y = panel_y + i * 46
            if i == state.index:
                self._rect(122, y - 4, 396, 42, (245, 166, 35, 235))
                self.draw_text(label, 320, y + 2, 26, (30, 20, 4), "center")
            else:
                self.draw_text(label, 320, y + 2, 26, (245, 245, 240),
                               "center")
        info = state.last_result or state.summary()
        self.draw_text(info, 320, 424, 19, (255, 226, 160), "center")
        self.draw_text("Cruceta elegir · A confirmar · Start salir",
                       320, 450, 19, (210, 220, 235), "center")

    def _draw_config(self, state):
        self.draw_text("Configurar partida", 320, 14, 26,
                       (255, 226, 160), "center")
        rows = state.config_rows()
        panel_y = 58
        self._rect(60, panel_y - 8, 520, len(rows) * 38 + 16,
                   (8, 16, 34, 185))
        for i, (_key, label, value) in enumerate(rows):
            y = panel_y + i * 38
            if i == state.index:
                self._rect(72, y - 3, 496, 34, (245, 166, 35, 235))
                color = (30, 20, 4)
            else:
                color = (245, 245, 240)
            if value:
                self.draw_text(label, 92, y + 2, 19, color)
                self.draw_text("< %s >" % value, 548, y + 2, 19, color,
                               "right")
            else:
                self.draw_text(label, 320, y + 2, 19, color, "center")
        self.draw_text("Izquierda/derecha cambiar · A confirmar · B volver",
                       320, 450, 19, (210, 220, 235), "center")

    def screenshot(self, path):
        """Guarda BMP del frame actual (solo para pruebas en VM)."""
        sdl = self.sdl
        ow, oh = ctypes.c_int(640), ctypes.c_int(480)
        sdl.SDL_GetRendererOutputSize(self.renderer, ctypes.byref(ow),
                                      ctypes.byref(oh))
        w, h = ow.value, oh.value
        pixels = ctypes.create_string_buffer(w * h * 4)
        if sdl.SDL_RenderReadPixels(self.renderer, None,
                                    SDL_PIXELFORMAT_ABGR8888,
                                    pixels, w * 4) != 0:
            return False
        surf = sdl.SDL_CreateRGBSurfaceFrom(
            pixels, w, h, 32, w * 4,
            0x000000FF, 0x0000FF00, 0x00FF0000, 0xFF000000)
        if not surf:
            return False
        rw = sdl.SDL_RWFromFile(path.encode(), b"wb")
        ok = bool(rw) and sdl.SDL_SaveBMP_RW(surf, rw, 1) == 0
        sdl.SDL_FreeSurface(surf)
        return ok


def run_menu(gamedir, settings, width, height, has_rematch=False,
             last_result="", log=lambda msg: None):
    """Muestra el menu; devuelve 'play' o 'exit'. Lanza MenuError si SDL falla."""
    state = MenuState(settings, list_themes(gamedir), has_rematch, last_result)
    renderer = MenuRenderer(gamedir, int(width), int(height))
    # Ganchos de prueba (VM): inyectar acciones y capturar pantalla.
    test_keys = [k for k in os.environ.get("HW_MENU_KEYS", "").split(",") if k]
    shot = os.environ.get("HW_MENU_SHOT", "")
    frame = 0
    try:
        while True:
            renderer.draw(state)
            frame += 1
            if shot and frame == int(os.environ.get("HW_MENU_SHOT_FRAME", "3")):
                renderer.screenshot(shot)
            if test_keys:
                action = test_keys.pop(0)
                result = state.handle(action)
                if result:
                    return result[0]
                continue
            event = _Event()
            while renderer.sdl.SDL_PollEvent(ctypes.byref(event)):
                if event.type == SDL_QUIT:
                    return "exit"
                if event.type == SDL_KEYDOWN:
                    action = KEY_ACTIONS.get(event.sym)
                    if action:
                        result = state.handle(action)
                        if result:
                            log("menu: %s (modo %s)" % (result[0],
                                                        settings["mode"]))
                            return result[0]
                elif event.type == SDL_MOUSEBUTTONDOWN:
                    pass  # el mando es la entrada principal
            renderer.sdl.SDL_Delay(16)
    finally:
        renderer.close()
