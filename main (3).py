"""Зелья: клиент просит зелье нужного цвета, смешай его в котле из бутыльков."""
import math
import os
import random

import pygame

# ---------- настройки ----------
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
SIZE = 614        # размер игрового поля, под него нарисованы все картинки
ZOOM = 1.5        # увеличение окна: 614 * 1.5 = 921 px
HOVER = 1.15      # во сколько раз бутылёк растёт при наведении
SLIDE = 0.6       # секунд на приход и уход клиента
MAX_COLORS = 3    # больше трёх разных цветов в котёл не добавить

# ---------- рецепты ----------
# R красный, B синий, Y жёлтый, W белый. Порядок бутыльков не важен.
RECIPES = {frozenset(k): v for k, v in {
    "R": "red", "B": "blue", "Y": "yellow", "W": "white",
    "RB": "purple", "RY": "orange", "RW": "pink",
    "BY": "green", "BW": "cyan", "YW": "cream",
    "RBY": "brown", "BYW": "lime", "RYW": "salmon", "RBW": "rose",
}.items()}
BOTTLES = {"R": "bottle_red", "B": "bottle_blue", "Y": "bottle_yellow", "W": "bottle_white"}
CLIENTS = ["gojo", "morty", "miku", "creeper"]

# ---------- где что лежит на поле (x, y) ----------
POS = {
    "sky": (115, 35), "labels": (5, 185), "sign": (195, 0), "cauldron": (165, 425),
    "bottle_red": (15, 85), "bottle_blue": (525, 85),
    "bottle_yellow": (15, 275), "bottle_white": (525, 275),
    "char_gojo": (185, 135), "char_morty": (195, 135),
    "char_miku": (145, 85), "char_creeper": (215, 165),
}
SIGN_INNER = (205, 25, 204, 90)   # белое окошко таблички, сюда рисуется цвет заказа
LIQUID_POINT = (153, 52)          # точка на картинке котла, откуда берём цвет жидкости


class Game:
    """Вся логика игры. С pygame не связана."""

    def __init__(self):
        self.served = 0
        self.picks = set()     # выбранные цвета: "R", "B", "Y", "W"
        self.client = None
        self.shake = 0.0       # секунд дрожания котла после неверного зелья
        self.new_client()

    def new_client(self):
        self.client = random.choice([c for c in CLIENTS if c != self.client])
        self.target = random.choice(list(RECIPES))
        self.phase, self.t = "in", 0.0     # in -> wait -> out

    def pick(self, color):
        if len(self.picks) < MAX_COLORS:
            self.picks.add(color)

    def reset(self):
        self.picks.clear()

    def serve(self):
        """Отдать зелье клиенту. True, если цвет совпал с заказом."""
        if self.phase != "wait":
            return False
        if frozenset(self.picks) == self.target:
            self.picks.clear()
            self.served += 1
            self.phase, self.t = "out", 0.0
            return True
        self.shake = 0.25      # неверное зелье: котёл дрожит, сбрось его кнопкой R
        return False

    def update(self, dt):
        self.t += dt
        self.shake = max(0.0, self.shake - dt)
        if self.phase == "in" and self.t >= SLIDE:
            self.phase, self.t = "wait", 0.0
        elif self.phase == "out" and self.t >= SLIDE:
            self.new_client()

    def client_dx(self, width, x):
        """Смещение клиента по горизонтали: приходит слева, уходит вправо."""
        p = min(self.t / SLIDE, 1.0)
        if self.phase == "in":
            return -(x + width) * (1 - p) ** 2
        if self.phase == "out":
            return (SIZE - x) * p * p
        return 0


def main():
    pygame.init()
    window = pygame.display.set_mode((int(SIZE * ZOOM), int(SIZE * ZOOM)))
    canvas = pygame.Surface((SIZE, SIZE))
    clock = pygame.time.Clock()

    img = {f[:-4]: pygame.image.load(os.path.join(DIR, f)).convert_alpha()
           for f in os.listdir(DIR) if f.endswith(".png")}
    rects = {k: pygame.Rect(POS[name], img[name].get_size()) for k, name in BOTTLES.items()}
    big = {k: pygame.transform.scale(img[name], (int(rects[k].w * HOVER), int(rects[k].h * HOVER)))
           for k, name in BOTTLES.items()}
    cauldron_rect = pygame.Rect(POS["cauldron"], img["cauldron_empty"].get_size())

    game = Game()
    shown = -1
    running = True
    while running:
        mx, my = pygame.mouse.get_pos()
        mouse = (mx / ZOOM, my / ZOOM)      # для наведения; координаты поля, а не окна
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_r:
                game.reset()
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                click = (e.pos[0] / ZOOM, e.pos[1] / ZOOM)
                for k, r in rects.items():
                    if r.collidepoint(click):
                        game.pick(k)
                if cauldron_rect.collidepoint(click):
                    game.serve()
        game.update(min(clock.tick(60) / 1000, 0.1))

        if shown != game.served:
            shown = game.served
            pygame.display.set_caption(f"Зелья | выдано: {shown} | R: сбросить котёл")

        # --- рисуем по слоям ---
        canvas.blit(img["sky"], POS["sky"])
        who = "char_" + game.client
        x, y = POS[who]
        canvas.blit(img[who], (round(x + game.client_dx(img[who].get_width(), x)), y))
        canvas.blit(img["bg"], (0, 0))      # стены поверх клиента: за их границы он не выходит
        canvas.blit(img["sign"], POS["sign"])
        if game.phase != "out":
            color = img["cauldron_" + RECIPES[game.target]].get_at(LIQUID_POINT)[:3]
            pygame.draw.rect(canvas, color, SIGN_INNER)
            pygame.draw.rect(canvas, (60, 45, 45), SIGN_INNER, 3)
        canvas.blit(img["labels"], POS["labels"])
        for k, r in rects.items():
            if r.collidepoint(mouse):
                canvas.blit(big[k], big[k].get_rect(center=r.center))
            else:
                canvas.blit(img[BOTTLES[k]], r)
        liquid = RECIPES[frozenset(game.picks)] if game.picks else "empty"
        shake = round(5 * math.sin(game.shake * 60)) if game.shake else 0
        canvas.blit(img["cauldron_" + liquid], (POS["cauldron"][0] + shake, POS["cauldron"][1]))

        window.blit(pygame.transform.scale(canvas, window.get_size()), (0, 0))
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
