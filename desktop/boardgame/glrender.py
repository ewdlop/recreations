import math

import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import gluLookAt, gluNewQuadric, gluPerspective, gluSphere, gluUnProject
from PIL import Image, ImageDraw, ImageFont

THEMES = {
    "chess": {"light": (0.91, 0.83, 0.64), "dark": (0.55, 0.35, 0.17), "frame": (0.29, 0.18, 0.11)},
    "checkers": {"light": (0.91, 0.78, 0.60), "dark": (0.42, 0.18, 0.18), "frame": (0.24, 0.14, 0.09)},
    "reversi": {"light": (0.18, 0.56, 0.33), "dark": (0.12, 0.43, 0.25), "frame": (0.24, 0.16, 0.09)},
    "wood": {"light": (0.84, 0.69, 0.42), "dark": (0.84, 0.69, 0.42), "frame": (0.42, 0.27, 0.14)},
    "kaya": {"light": (0.88, 0.69, 0.35), "dark": (0.88, 0.69, 0.35), "frame": (0.48, 0.31, 0.13)},
    "xiangqi": {"light": (0.85, 0.70, 0.47), "dark": (0.85, 0.70, 0.47), "frame": (0.42, 0.25, 0.11)},
    "star": {"light": (0.82, 0.68, 0.45), "dark": (0.82, 0.68, 0.45), "frame": (0.36, 0.23, 0.11)},
}

def font(size, bold=False):
    path = r"C:\Windows\Fonts\msjhbd.ttc" if bold else r"C:\Windows\Fonts\msjh.ttc"
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


class GLRenderer:
    def __init__(self):
        self.quad = gluNewQuadric()
        self.yaw = 0.55
        self.pitch = 0.92
        self.dist = 14.0
        self.meta = None
        self.view = None
        self.textures = {}
        self.overlay_tex = None
        self.overlay_size = (0, 0)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glEnable(GL_NORMALIZE)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glLightfv(GL_LIGHT0, GL_POSITION, (6, 12, 8, 0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (1.0, 0.95, 0.86, 1))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.28, 0.24, 0.2, 1))
        glClearColor(0.07, 0.055, 0.043, 1)

    def load(self, view):
        self.meta = view["board"]
        self.view = view
        span = 8.4 if self.meta["type"] == "star" else max(self.meta["rows"], self.meta["cols"]) * self.cell_size()
        self.dist = max(10.0, span * 1.55)
        self.yaw = 0.35
        self.pitch = 0.95

    def cell_size(self):
        kind = self.meta["type"]
        if kind == "star":
            return 0.5
        if kind == "xiangqi":
            return 0.72
        rows = self.meta["rows"]
        if rows >= 19:
            return 0.42
        if rows >= 15:
            return 0.5
        if rows >= 13:
            return 0.56
        return 0.78

    def origin(self):
        size = self.cell_size()
        cols, rows = self.meta["cols"], self.meta["rows"]
        return size, -((cols - 1) * size) / 2, -((rows - 1) * size) / 2

    def world_of(self, r, c):
        if self.meta["type"] == "star":
            hole = next(item for item in self.meta["holes"] if item["r"] == r and item["c"] == c)
            return hole["x"] * 0.5, hole["z"] * 0.5
        size, x0, z0 = self.origin()
        if self.meta["type"] == "squares":
            return x0 + c * size, z0 + r * size
        return x0 + c * size, z0 + r * size

    def camera(self):
        pitch = max(0.35, min(1.35, self.pitch))
        eye = (
            math.sin(self.yaw) * math.cos(pitch) * self.dist,
            math.sin(pitch) * self.dist,
            math.cos(self.yaw) * math.cos(pitch) * self.dist,
        )
        return eye

    def begin_3d(self, x, y, w, h):
        glViewport(x, y, w, h)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(42, w / max(h, 1), 0.1, 80)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        eye = self.camera()
        gluLookAt(eye[0], eye[1], eye[2], 0, 0, 0, 0, 1, 0)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)

    def draw_scene(self, view):
        self.view = view
        self.meta = view["board"]
        self.draw_table()
        self.draw_board()
        self.draw_pieces(view)
        self.draw_marks(view)

    def draw_table(self):
        glDisable(GL_LIGHTING)
        glColor3f(0.16, 0.10, 0.07)
        self.disk(0, -0.55, 0, 11.2, 48)
        glColor3f(0.05, 0.035, 0.03)
        self.disk(0, -0.76, 0, 20, 48)
        glEnable(GL_LIGHTING)

    def disk(self, x, y, z, radius, slices):
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, 1, 0)
        glVertex3f(x, y, z)
        for i in range(slices + 1):
            ang = i / slices * math.tau
            glVertex3f(x + math.cos(ang) * radius, y, z + math.sin(ang) * radius)
        glEnd()

    def box(self, x, y, z, sx, sy, sz, color):
        glColor3f(*color)
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        faces = [
            ((0, 1, 0), [(-hx, hy, -hz), (hx, hy, -hz), (hx, hy, hz), (-hx, hy, hz)]),
            ((0, -1, 0), [(-hx, -hy, hz), (hx, -hy, hz), (hx, -hy, -hz), (-hx, -hy, -hz)]),
            ((0, 0, 1), [(-hx, -hy, hz), (-hx, hy, hz), (hx, hy, hz), (hx, -hy, hz)]),
            ((0, 0, -1), [(hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, -hz)]),
            ((1, 0, 0), [(hx, -hy, hz), (hx, hy, hz), (hx, hy, -hz), (hx, -hy, -hz)]),
            ((-1, 0, 0), [(-hx, -hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (-hx, -hy, hz)]),
        ]
        glBegin(GL_QUADS)
        for normal, verts in faces:
            glNormal3f(*normal)
            for vx, vy, vz in verts:
                glVertex3f(x + vx, y + vy, z + vz)
        glEnd()

    def draw_board(self):
        theme = THEMES[self.meta["theme"]]
        if self.meta["type"] == "star":
            self.draw_star(theme)
            return
        size, x0, z0 = self.origin()
        rows, cols = self.meta["rows"], self.meta["cols"]
        squares = self.meta["type"] == "squares"
        width = cols * size + size * 0.7 if squares else (cols - 1) * size + size * 1.3
        depth = rows * size + size * 0.7 if squares else (rows - 1) * size + size * 1.3
        self.box(0, -0.16, 0, width + 0.5, 0.28, depth + 0.5, theme["frame"])
        if squares:
            for r in range(rows):
                for c in range(cols):
                    x, z = self.world_of(r, c)
                    color = theme["dark"] if (r + c) % 2 else theme["light"]
                    self.box(x, 0.01, z, size * 0.98, 0.04, size * 0.98, color)
        else:
            self.box(0, 0.01, 0, width, 0.05, depth, theme["light"])
            glDisable(GL_LIGHTING)
            glColor3f(0.22, 0.14, 0.08)
            glLineWidth(1.6)
            glBegin(GL_LINES)
            for r in range(rows):
                z = z0 + r * size
                glVertex3f(x0, 0.05, z)
                glVertex3f(x0 + (cols - 1) * size, 0.05, z)
            for c in range(cols):
                x = x0 + c * size
                glVertex3f(x, 0.05, z0)
                glVertex3f(x, 0.05, z0 + (rows - 1) * size)
            glEnd()
            if self.meta["type"] == "xiangqi":
                glBegin(GL_LINES)
                glVertex3f(x0 + 3 * size, 0.05, z0)
                glVertex3f(x0 + 5 * size, 0.05, z0 + 2 * size)
                glVertex3f(x0 + 5 * size, 0.05, z0)
                glVertex3f(x0 + 3 * size, 0.05, z0 + 2 * size)
                glVertex3f(x0 + 3 * size, 0.05, z0 + 7 * size)
                glVertex3f(x0 + 5 * size, 0.05, z0 + 9 * size)
                glVertex3f(x0 + 5 * size, 0.05, z0 + 7 * size)
                glVertex3f(x0 + 3 * size, 0.05, z0 + 9 * size)
                glEnd()
            glEnable(GL_LIGHTING)

    def draw_star(self, theme):
        glColor3f(*theme["frame"])
        self.hex_prism(0, -0.16, 0, 5.8, 0.28)
        glColor3f(*theme["light"])
        self.hex_prism(0, 0.02, 0, 5.25, 0.08)
        glColor3f(0.35, 0.23, 0.11)
        for hole in self.meta["holes"]:
            x, z = hole["x"] * 0.5, hole["z"] * 0.5
            self.cylinder(x, 0.07, z, 0.11, 0.04)

    def hex_prism(self, x, y, z, radius, height):
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, 1, 0)
        glVertex3f(x, y + height / 2, z)
        for i in range(7):
            ang = i / 6 * math.tau + math.pi / 6
            glVertex3f(x + math.cos(ang) * radius, y + height / 2, z + math.sin(ang) * radius)
        glEnd()
        glBegin(GL_QUAD_STRIP)
        for i in range(7):
            ang = i / 6 * math.tau + math.pi / 6
            nx, nz = math.cos(ang), math.sin(ang)
            glNormal3f(nx, 0, nz)
            glVertex3f(x + nx * radius, y + height / 2, z + nz * radius)
            glVertex3f(x + nx * radius, y - height / 2, z + nz * radius)
        glEnd()

    def cylinder(self, x, y, z, radius, height):
        self.frustum(x, y, z, radius, radius, height)

    def frustum(self, x, y, z, r_bottom, r_top, height, slices=16):
        y0 = y - height / 2
        y1 = y + height / 2
        slope = (r_bottom - r_top) / max(height, 1e-6)
        glBegin(GL_QUAD_STRIP)
        for i in range(slices + 1):
            ang = i / slices * math.tau
            c, s = math.cos(ang), math.sin(ang)
            nx, ny, nz = c, slope, s
            nlen = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            glNormal3f(nx / nlen, ny / nlen, nz / nlen)
            glVertex3f(x + c * r_top, y1, z + s * r_top)
            glVertex3f(x + c * r_bottom, y0, z + s * r_bottom)
        glEnd()
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, 1, 0)
        glVertex3f(x, y1, z)
        for i in range(slices + 1):
            ang = i / slices * math.tau
            glVertex3f(x + math.cos(ang) * r_top, y1, z + math.sin(ang) * r_top)
        glEnd()
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, -1, 0)
        glVertex3f(x, y0, z)
        for i in range(slices + 1):
            ang = -i / slices * math.tau
            glVertex3f(x + math.cos(ang) * r_bottom, y0, z + math.sin(ang) * r_bottom)
        glEnd()

    def box_rot(self, x, y, z, sx, sy, sz, color, rot_x=0.0, rot_y=0.0):
        glPushMatrix()
        glTranslatef(x, y, z)
        if rot_y:
            glRotatef(rot_y, 0, 1, 0)
        if rot_x:
            glRotatef(math.degrees(rot_x), 1, 0, 0)
        self.box(0, 0, 0, sx, sy, sz, color)
        glPopMatrix()

    def sphere(self, x, y, z, radius, color):
        glColor3f(*color)
        glPushMatrix()
        glTranslatef(x, y, z)
        gluSphere(self.quad, radius, 18, 14)
        glPopMatrix()

    def piece_texture(self, text, fg, bg):
        fg = tuple(int(v) for v in fg)
        bg = tuple(int(v) for v in bg)
        key = (text, fg, bg)
        if key in self.textures:
            return self.textures[key]
        img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse((4, 4, 124, 124), fill=bg, outline=fg, width=6)
        face = font(54, True)
        bbox = draw.textbbox((0, 0), text, font=face)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(((128 - tw) / 2, (128 - th) / 2 - 6), text, font=face, fill=fg)
        tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex)
        data = np.array(img)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 128, 128, 0, GL_RGBA, GL_UNSIGNED_BYTE, data)
        self.textures[key] = tex
        return tex

    def billboard(self, x, y, z, tex, scale=0.42):
        glDisable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBindTexture(GL_TEXTURE_2D, tex)
        glColor3f(1, 1, 1)
        model = glGetFloatv(GL_MODELVIEW_MATRIX)
        right = (model[0][0], model[1][0], model[2][0])
        up = (model[0][1], model[1][1], model[2][1])
        glBegin(GL_QUADS)
        for sx, sy, u, v in ((-1, -1, 0, 1), (1, -1, 1, 1), (1, 1, 1, 0), (-1, 1, 0, 0)):
            glTexCoord2f(u, v)
            glVertex3f(
                x + (right[0] * sx + up[0] * sy) * scale,
                y + (right[1] * sx + up[1] * sy) * scale,
                z + (right[2] * sx + up[2] * sy) * scale,
            )
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

    def draw_pieces(self, view):
        size = self.cell_size()
        for piece in view["pieces"]:
            x, z = self.world_of(piece["r"], piece["c"])
            kind = piece["kind"]
            if kind == "stone":
                color = (0.08, 0.07, 0.06) if piece["color"] == "b" else (0.95, 0.93, 0.88)
                self.sphere(x, size * 0.22, z, size * 0.36, color)
            elif kind == "disc":
                color = (0.1, 0.09, 0.08) if piece["color"] == "b" else (0.94, 0.90, 0.82)
                glColor3f(*color)
                self.cylinder(x, 0.12, z, size * 0.36, 0.12)
            elif kind == "checker":
                color = (0.93, 0.9, 0.82) if piece["color"] == "w" else (0.18, 0.12, 0.1)
                glColor3f(*color)
                self.cylinder(x, 0.12, z, size * 0.34, 0.14)
                if piece.get("king"):
                    self.sphere(x, 0.28, z, size * 0.12, (0.83, 0.69, 0.22))
            elif kind == "marble":
                color = (0.77, 0.27, 0.21) if piece["color"] == "red" else (0.18, 0.38, 0.69)
                self.sphere(x, 0.2, z, size * 0.34, color)
            elif kind == "xiangqi":
                bg = (237, 219, 178, 255)
                fg = (178, 30, 26, 255) if piece["color"] == "red" else (30, 26, 26, 255)
                tex = self.piece_texture(piece["label"], fg, bg)
                glColor3f(0.9, 0.82, 0.64)
                self.cylinder(x, 0.1, z, size * 0.32, 0.12)
                self.billboard(x, 0.42, z, tex, size * 0.34)
            else:
                self.draw_chess_piece(x, z, piece, size)

    def draw_chess_piece(self, x, z, piece, size):
        white = piece["color"] == "w"
        color = (0.95, 0.90, 0.81) if white else (0.165, 0.129, 0.110)
        y0 = 0.06
        glColor3f(*color)
        self.frustum(x, y0 + size * 0.08, z, size * 0.32, size * 0.28, size * 0.12, 20)
        kind = piece["kind"]
        if kind == "p":
            self.frustum(x, y0 + size * 0.28, z, size * 0.18, size * 0.12, size * 0.28)
            self.sphere(x, y0 + size * 0.48, z, size * 0.14, color)
        elif kind == "r":
            self.frustum(x, y0 + size * 0.32, z, size * 0.20, size * 0.18, size * 0.38)
            self.frustum(x, y0 + size * 0.56, z, size * 0.20, size * 0.22, size * 0.12, 8)
        elif kind == "n":
            glPushMatrix()
            glTranslatef(x, y0, z)
            if white:
                glRotatef(180, 0, 1, 0)
            self.box_rot(0, size * 0.36, size * 0.02, size * 0.16, size * 0.38, size * 0.22, color, rot_x=-0.3)
            self.box_rot(0, size * 0.52, size * 0.12, size * 0.16, size * 0.16, size * 0.30, color)
            glPopMatrix()
        elif kind == "b":
            self.frustum(x, y0 + size * 0.34, z, size * 0.18, size * 0.08, size * 0.42)
            self.sphere(x, y0 + size * 0.60, z, size * 0.13, color)
            self.sphere(x, y0 + size * 0.74, z, size * 0.05, color)
        elif kind == "q":
            self.frustum(x, y0 + size * 0.38, z, size * 0.20, size * 0.10, size * 0.50)
            self.frustum(x, y0 + size * 0.68, z, size * 0.12, size * 0.20, size * 0.12, 8)
            self.sphere(x, y0 + size * 0.80, z, size * 0.07, color)
        else:
            self.frustum(x, y0 + size * 0.40, z, size * 0.20, size * 0.10, size * 0.52)
            self.box(x, y0 + size * 0.80, z, size * 0.07, size * 0.28, size * 0.07, color)
            self.box(x, y0 + size * 0.84, z, size * 0.20, size * 0.07, size * 0.07, color)

    def draw_marks(self, view):
        size = self.cell_size()
        glDisable(GL_LIGHTING)
        for mark in view["highlights"]:
            x, z = self.world_of(mark["r"], mark["c"])
            kind = mark["kind"]
            if kind == "select":
                color = (0.49, 0.78, 1.0)
            elif kind == "capture":
                color = (0.77, 0.36, 0.29)
            elif kind == "last":
                color = (0.94, 0.84, 0.55)
            elif kind == "hint":
                color = (0.37, 0.88, 1.0)
            else:
                color = (0.60, 0.82, 0.54)
            glColor3f(*color)
            radius = size * (0.18 if kind in ("move", "last", "hint") else 0.38)
            self.cylinder(x, 0.08, z, radius, 0.03)
        glEnable(GL_LIGHTING)

    def pick(self, mx, my, viewport):
        x, y, w, h = viewport
        if not (x <= mx <= x + w and y <= my <= y + h):
            return None
        model = glGetDoublev(GL_MODELVIEW_MATRIX)
        proj = glGetDoublev(GL_PROJECTION_MATRIX)
        view = glGetIntegerv(GL_VIEWPORT)
        win_y = view[3] - my
        near = gluUnProject(mx, win_y, 0.0, model, proj, view)
        far = gluUnProject(mx, win_y, 1.0, model, proj, view)
        dx, dy, dz = far[0] - near[0], far[1] - near[1], far[2] - near[2]
        if abs(dy) < 1e-6:
            return None
        t = (0.08 - near[1]) / dy
        px = near[0] + dx * t
        pz = near[2] + dz * t
        if self.meta["type"] == "star":
            best = None
            best_dist = 0.24
            for hole in self.meta["holes"]:
                dist = math.hypot(px - hole["x"] * 0.5, pz - hole["z"] * 0.5)
                if dist < best_dist:
                    best_dist = dist
                    best = hole
            return (best["r"], best["c"]) if best else None
        size, x0, z0 = self.origin()
        c = round((px - x0) / size)
        r = round((pz - z0) / size)
        if r < 0 or c < 0 or r >= self.meta["rows"] or c >= self.meta["cols"]:
            return None
        return r, c

    def draw_overlay(self, image):
        w, h = image.size
        if self.overlay_tex is None:
            self.overlay_tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.overlay_tex)
        data = np.array(image)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, data)
        glViewport(0, 0, w, h)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0, w, h, 0, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        glColor3f(1, 1, 1)
        glBegin(GL_QUADS)
        glTexCoord2f(0, 0)
        glVertex2f(0, 0)
        glTexCoord2f(1, 0)
        glVertex2f(w, 0)
        glTexCoord2f(1, 1)
        glVertex2f(w, h)
        glTexCoord2f(0, 1)
        glVertex2f(0, h)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
