import threading
import time

import glfw
from OpenGL.GL import glClear, GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT
from PIL import Image, ImageDraw

from .games import CATALOG
from .glrender import GLRenderer, font

DIFFS = [("easy", "簡單"), ("normal", "普通"), ("hard", "困難"), ("expert", "專家")]
PANEL = 320


class App:
    def __init__(self):
        if not glfw.init():
            raise RuntimeError("無法初始化 GLFW")
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_COMPAT_PROFILE)
        glfw.window_hint(glfw.SAMPLES, 4)
        self.window = glfw.create_window(1280, 800, "棋盤遊戲大全 · Python 桌面版", None, None)
        if not self.window:
            glfw.terminate()
            raise RuntimeError("無法建立 OpenGL 視窗")
        glfw.make_context_current(self.window)
        glfw.swap_interval(1)
        self.renderer = GLRenderer()
        self.mode = "lobby"
        self.game = None
        self.game_cls = None
        self.play_mode = "pvp"
        self.side = None
        self.difficulty = "expert"
        self.size = None
        self.thinking = False
        self.think_thread = None
        self.buttons = []
        self.drag = None
        self.hover = None
        self.message = ""
        glfw.set_mouse_button_callback(self.window, self.on_mouse)
        glfw.set_cursor_pos_callback(self.window, self.on_cursor)
        glfw.set_scroll_callback(self.window, self.on_scroll)
        glfw.set_key_callback(self.window, self.on_key)

    def framebuffer(self):
        return glfw.get_framebuffer_size(self.window)

    def window_size(self):
        return glfw.get_window_size(self.window)

    def mouse_to_fb(self, x, y):
        ww, wh = self.window_size()
        fw, fh = self.framebuffer()
        return x * fw / max(ww, 1), y * fh / max(wh, 1)

    def stage_viewport(self):
        fw, fh = self.framebuffer()
        if self.mode == "lobby":
            return 0, 0, fw, fh
        scale = fw / max(self.window_size()[0], 1)
        left = int(PANEL * scale)
        return left, 0, max(1, fw - left), fh

    def start_game(self, cls, keep_size=False):
        self.game_cls = cls
        size = self.size if keep_size else None
        self.game = cls(size)
        self.size = getattr(self.game, "size", None)
        self.side = self.game.sides[0][0]
        self.mode = "table"
        self.thinking = False
        self.message = ""
        self.renderer.load(self.game.view())
        self.maybe_ai()

    def human_turn(self):
        if not self.game or self.game.view()["over"]:
            return False
        if self.play_mode != "ai":
            return True
        return self.game.view()["turn"] == self.side

    def maybe_ai(self):
        if not self.game or self.thinking or self.play_mode != "ai" or self.game.view()["over"]:
            return
        if self.game.view()["turn"] == self.side:
            return
        self.thinking = True
        difficulty = self.difficulty
        game = self.game

        def worker():
            try:
                if hasattr(game, "ai_move"):
                    # Connect6 and similar may need two stones; keep going while still AI turn.
                    guard = 0
                    while guard < 4 and not game.view()["over"] and game.view()["turn"] != self.side:
                        game.ai_move(difficulty)
                        guard += 1
            finally:
                self.thinking = False

        self.think_thread = threading.Thread(target=worker, daemon=True)
        self.think_thread.start()

    def click_board(self, cell):
        if not self.game or self.thinking or not self.human_turn():
            return
        result = self.game.click(*cell)
        if result.get("ok"):
            self.maybe_ai()

    def on_mouse(self, window, button, action, mods):
        x, y = glfw.get_cursor_pos(window)
        if button == glfw.MOUSE_BUTTON_LEFT and action == glfw.PRESS:
            hit = self.hit_button(x, y)
            if hit:
                self.activate(hit)
                return
            if self.mode == "table":
                self.drag = {"x": x, "y": y, "moved": False, "yaw": self.renderer.yaw, "pitch": self.renderer.pitch}
        elif button == glfw.MOUSE_BUTTON_LEFT and action == glfw.RELEASE and self.drag:
            if not self.drag["moved"] and self.mode == "table" and self.game:
                fx, fy = self.mouse_to_fb(x, y)
                viewport = self.stage_viewport()
                self.renderer.begin_3d(*viewport)
                cell = self.renderer.pick(fx, fy, viewport)
                if cell:
                    self.click_board(cell)
            self.drag = None
        elif button == glfw.MOUSE_BUTTON_RIGHT and action == glfw.PRESS and self.mode == "table":
            self.drag = {"x": x, "y": y, "moved": True, "yaw": self.renderer.yaw, "pitch": self.renderer.pitch, "right": True}

    def on_cursor(self, window, x, y):
        self.hover = self.hit_button(x, y)
        if self.drag and self.mode == "table":
            dx = x - self.drag["x"]
            dy = y - self.drag["y"]
            if abs(dx) + abs(dy) > 4:
                self.drag["moved"] = True
            if self.drag["moved"]:
                self.renderer.yaw = self.drag["yaw"] - dx * 0.01
                self.renderer.pitch = self.drag["pitch"] + dy * 0.01

    def on_scroll(self, window, xoff, yoff):
        if self.mode == "table":
            self.renderer.dist = max(6.0, min(28.0, self.renderer.dist - yoff * 0.8))

    def on_key(self, window, key, scancode, action, mods):
        if action != glfw.PRESS:
            return
        if key == glfw.KEY_ESCAPE:
            if self.mode == "table":
                self.mode = "lobby"
                self.game = None
            else:
                glfw.set_window_should_close(window, True)
        elif key == glfw.KEY_U and self.game and not self.thinking:
            self.undo()
        elif key == glfw.KEY_R and self.game_cls:
            self.start_game(self.game_cls, True)

    def undo(self):
        if not self.game or self.thinking:
            return
        self.game.undo()
        if self.play_mode == "ai":
            self.game.undo()

    def hit_button(self, x, y):
        for button in self.buttons:
            x0, y0, x1, y1 = button["rect"]
            if x0 <= x <= x1 and y0 <= y <= y1:
                return button
        return None

    def activate(self, button):
        action = button["action"]
        if action == "start":
            self.start_game(button["cls"])
        elif action == "lobby":
            self.mode = "lobby"
            self.game = None
            self.thinking = False
        elif action == "restart" and self.game_cls:
            self.start_game(self.game_cls, True)
        elif action == "undo":
            self.undo()
        elif action == "mode":
            self.play_mode = "ai" if self.play_mode == "pvp" else "pvp"
            self.maybe_ai()
        elif action == "side" and self.game:
            ids = [item[0] for item in self.game.sides]
            self.side = ids[(ids.index(self.side) + 1) % len(ids)]
            self.maybe_ai()
        elif action == "diff":
            ids = [item[0] for item in DIFFS]
            self.difficulty = ids[(ids.index(self.difficulty) + 1) % len(ids)]
        elif action == "size" and self.game and self.game.sizes:
            ids = [item[0] for item in self.game.sizes]
            current = self.game.size
            self.size = ids[(ids.index(current) + 1) % len(ids)]
            self.start_game(self.game_cls, True)
        elif action == "extra" and self.game and not self.thinking and self.human_turn():
            self.game.extra(button["id"])
            self.maybe_ai()
        elif action == "promo" and self.game:
            self.game.promote(button["id"])
            self.maybe_ai()

    def draw_ui(self):
        ww, wh = self.window_size()
        img = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        self.buttons = []
        title = font(28, True)
        body = font(16)
        small = font(14)
        if self.mode == "lobby":
            draw.rectangle((0, 0, ww, wh), fill=(18, 14, 11, 235))
            draw.text((48, 36), "棋盤遊戲大全", font=title, fill=(232, 208, 150, 255))
            draw.text((48, 78), "Python 桌面版 · PyOpenGL 3D · 含專家級電腦", font=body, fill=(196, 176, 140, 255))
            cols = 4
            gap = 18
            card_w = (ww - 96 - gap * (cols - 1)) // cols
            card_h = 150
            for index, cls in enumerate(CATALOG):
                col, row = index % cols, index // cols
                x = 48 + col * (card_w + gap)
                y = 130 + row * (card_h + gap)
                hover = self.hover and self.hover.get("cls") is cls
                draw.rounded_rectangle((x, y, x + card_w, y + card_h), 16, fill=(42, 30, 22, 255) if hover else (32, 23, 17, 255), outline=(168, 132, 72, 255))
                draw.text((x + 18, y + 16), cls.tag, font=small, fill=(196, 160, 90, 255))
                draw.text((x + 18, y + 42), cls.name, font=font(24, True), fill=(244, 232, 206, 255))
                draw.text((x + 18, y + 84), cls.blurb[:22] + "…", font=small, fill=(186, 168, 140, 255))
                draw.text((x + 18, y + 114), "入座對弈 →", font=small, fill=(232, 208, 150, 255))
                self.buttons.append({"rect": (x, y, x + card_w, y + card_h), "action": "start", "cls": cls})
        else:
            draw.rectangle((0, 0, PANEL, wh), fill=(22, 16, 12, 240))
            view = self.game.view()
            draw.text((20, 18), self.game.name, font=title, fill=(232, 208, 150, 255))
            draw.text((20, 58), self.game.blurb, font=small, fill=(186, 168, 140, 255))
            y = 118
            y = self.chip(draw, 20, y, f"模式：{'人機對弈' if self.play_mode == 'ai' else '本機雙人'}", "mode")
            if self.play_mode == "ai":
                side_label = next(label for sid, label in self.game.sides if sid == self.side)
                y = self.chip(draw, 20, y, f"你執：{side_label}", "side")
                diff_label = next(label for did, label in DIFFS if did == self.difficulty)
                y = self.chip(draw, 20, y, f"難度：{diff_label}", "diff")
            if self.game.sizes:
                size_label = next(label for sid, label in self.game.sizes if sid == self.game.size)
                y = self.chip(draw, 20, y, f"棋盤：{size_label}", "size")
            status = "電腦思考中…" if self.thinking else view["status"]
            draw.rounded_rectangle((20, y, PANEL - 20, y + 78), 12, fill=(36, 26, 19, 255))
            draw.text((32, y + 12), "對局結束" if view["over"] else f"輪到{view['turnLabel']}", font=body, fill=(232, 208, 150, 255))
            draw.text((32, y + 42), status, font=small, fill=(220, 206, 180, 255))
            y += 94
            for extra in view.get("extra") or []:
                y = self.chip(draw, 20, y, extra["label"], "extra", extra["id"])
            y = self.chip(draw, 20, y, "悔棋", "undo")
            y = self.chip(draw, 20, y, "重來", "restart")
            y = self.chip(draw, 20, y, "返回大廳", "lobby")
            draw.text((20, y + 8), "棋譜", font=body, fill=(232, 208, 150, 255))
            hy = y + 36
            for item in view["history"][-12:]:
                draw.text((24, hy), item, font=small, fill=(196, 180, 150, 255))
                hy += 20
            if view.get("pendingPromo"):
                labels = [("q", "皇后"), ("r", "城堡"), ("b", "主教"), ("n", "騎士")]
                px = PANEL + 40
                for pid, label in labels:
                    self.buttons.append({"rect": (px, wh - 80, px + 88, wh - 36), "action": "promo", "id": pid})
                    draw.rounded_rectangle((px, wh - 80, px + 88, wh - 36), 10, fill=(48, 34, 24, 240), outline=(196, 160, 90, 255))
                    draw.text((px + 18, wh - 70), label, font=body, fill=(244, 232, 206, 255))
                    px += 100
            if view["over"]:
                box = (PANEL + 80, wh // 2 - 70, ww - 80, wh // 2 + 70)
                draw.rounded_rectangle(box, 16, fill=(20, 14, 10, 230), outline=(196, 160, 90, 255))
                draw.text((box[0] + 24, box[1] + 24), "對局結束", font=title, fill=(232, 208, 150, 255))
                draw.text((box[0] + 24, box[1] + 70), view["result"] or view["status"], font=body, fill=(230, 216, 190, 255))
        self.renderer.draw_overlay(img)

    def chip(self, draw, x, y, text, action, extra_id=None):
        w = PANEL - 40
        rect = (x, y, x + w, y + 34)
        hover = self.hover and self.hover.get("action") == action and self.hover.get("id") == extra_id
        draw.rounded_rectangle(rect, 10, fill=(58, 42, 28, 255) if hover else (40, 29, 21, 255), outline=(140, 110, 64, 255))
        draw.text((x + 12, y + 7), text, font=font(15), fill=(236, 220, 186, 255))
        button = {"rect": rect, "action": action}
        if extra_id:
            button["id"] = extra_id
        self.buttons.append(button)
        return y + 42

    def frame(self):
        fw, fh = self.framebuffer()
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        if self.mode == "table" and self.game:
            viewport = self.stage_viewport()
            self.renderer.begin_3d(*viewport)
            self.renderer.draw_scene(self.game.view())
        self.draw_ui()
        glfw.swap_buffers(self.window)

    def run(self):
        while not glfw.window_should_close(self.window):
            glfw.poll_events()
            self.frame()
            time.sleep(0.001)
        glfw.terminate()


def run():
    App().run()
