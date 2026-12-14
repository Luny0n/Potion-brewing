import pygame

"""Зелья: меню, правила и сама игра. Клиент просит зелье нужного цвета, смешай его в котле."""
import math
import os
import random



# ---------- настройки ----------
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
SIZE = 610                  # размер игрового поля, под него нарисованы все картинки
ZOOM = 1.5                  # увеличение окна: 614 * 1.5 = 921 px
WINDOW = int(SIZE * ZOOM)   # окно квадратное, меню и правила рисуются в нём же
HOVER = 1.15                # во сколько раз бутылёк растёт при наведении
BTN_HOVER = 1.06            # во сколько раз кнопка меню растёт при наведении (совсем чуть-чуть)
SLIDE = 0.6                 # секунд на приход и уход клиента
MAX_COLORS = 3              # больше трёх разных цветов в котёл не добавить
TITLE = "Potion-brewing"

GREEN = (45, 110, 65)       # цвет кнопок
GREEN_HOVER = (60, 135, 80)
WHITE = (255, 255, 255)

RULES = [
    "К тебе по очереди приходят клиенты. На табличке над котлом показан цвет зелья, "
    "которое нужно этому клиенту.",
    "Нажимай на бутыльки на стенах: красный, синий, жёлтый и белый. "
    "Их цвета смешиваются в котле. Порядок не важен.",
    "В котёл можно добавить не больше трёх разных цветов.",
    "Когда цвет в котле совпал с табличкой, нажми на котёл: клиент получит зелье и уйдёт, "
    "а на его место придёт следующий.",
    "Ошибся? Котёл задрожит. Нажми R, чтобы вылить зелье и начать смешивать заново.",
    "Esc: вернуться в меню.",
]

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
# ---------- звуки ----------
class Silent:
    """Заглушка: если звук не загрузился, игра всё равно работает, просто без него."""
    def play(self):
        pass


def load_sounds():
    sounds = {}
    for name in ("click", "potion", "client"):
        try:
            sounds[name] = pygame.mixer.Sound(os.path.join(DIR, "sounds", name + ".wav"))
        except (pygame.error, FileNotFoundError):
            sounds[name] = Silent()
    sounds["reset"] = sounds["click"]     # отдельного звука сброса нет, берём щелчок
    return sounds

# ---------- меню и правила ----------
def make_buttons():
    """Три кнопки меню по центру окна: ИГРАТЬ, ПРАВИЛА, ВЫХОД."""
    w, h, gap = 300, 68, 32
    top = 330
    labels = ("ИГРАТЬ", "ПРАВИЛА", "ВЫХОД")
    return {name: pygame.Rect((WINDOW - w) // 2, top + i * (h + gap), w, h)
            for i, name in enumerate(labels)}


def draw_button(screen, font, label, rect, hover):
    """Кнопка с текстом. При наведении слегка увеличивается."""
    text = font.render(label, True, WHITE)
    if hover:
        k = BTN_HOVER
        rect = rect.inflate(round(rect.w * (k - 1)), round(rect.h * (k - 1)))
        text = pygame.transform.smoothscale(text, (round(text.get_width() * k), round(text.get_height() * k)))
    pygame.draw.rect(screen, GREEN_HOVER if hover else GREEN, rect, border_radius=10)
    pygame.draw.rect(screen, WHITE, rect, 3, border_radius=10)
    screen.blit(text, text.get_rect(center=rect.center))


def draw_outlined(screen, font, text, center, color=WHITE, outline=(30, 60, 35)):
    """Крупный текст с тёмной обводкой, чтобы читался на траве."""
    cx, cy = center
    for dx in (-3, 0, 3):
        for dy in (-3, 0, 3):
            if dx or dy:
                s = font.render(text, True, outline)
                screen.blit(s, s.get_rect(center=(cx + dx, cy + dy)))
    s = font.render(text, True, color)
    screen.blit(s, s.get_rect(center=center))


def wrap(text, font, width):
    """Разбить текст на строки, чтобы каждая влезала в width пикселей."""
    lines, line = [], ""
    for word in text.split():
        test = (line + " " + word).strip()
        if font.size(test)[0] <= width:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def build_rules(back_rect):
    """Готовая картинка чёрного окна с правилами. Шрифт сам уменьшается, если текст не влезает."""
    panel = pygame.Rect(0, 0, 780, 800)
    panel.center = (WINDOW // 2, WINDOW // 2)
    inner = panel.w - 90                       # ширина текста
    room = back_rect.top - panel.top - 30      # высота под заголовок и текст
    for size in range(32, 15, -1):
        font = pygame.font.Font(None, size)
        title_font = pygame.font.Font(None, size + 22)
        gap = size // 2
        blocks = [wrap(p, font, inner) for p in RULES]
        height = title_font.get_linesize() + gap * 2
        height += sum(len(b) * font.get_linesize() for b in blocks) + gap * (len(blocks) - 1)
        if height <= room - 20:
            break
    surf = pygame.Surface((WINDOW, WINDOW), pygame.SRCALPHA)
    pygame.draw.rect(surf, (0, 0, 0), panel, border_radius=16)
    pygame.draw.rect(surf, (230, 230, 230), panel, 3, border_radius=16)
    title = title_font.render("ПРАВИЛА ИГРЫ", True, WHITE)
    y = panel.top + 25
    surf.blit(title, title.get_rect(midtop=(WINDOW // 2, y)))
    y += title_font.get_linesize() + gap * 2
    for block in blocks:
        for line in block:
            surf.blit(font.render(line, True, WHITE), (panel.left + 45, y))
            y += font.get_linesize()
        y += gap
    return surf


def main():
    pygame.init()
    try:
        pygame.mixer.init()
        sounds = load_sounds()
    except pygame.error:                  # нет звуковой карты
        sounds = {k: Silent() for k in ("click", "potion", "client", "reset")}
    window = pygame.display.set_mode((WINDOW, WINDOW))
    pygame.display.set_caption(TITLE)
    canvas = pygame.Surface((SIZE, SIZE))
    clock = pygame.time.Clock()

    img = {f[:-4]: pygame.image.load(os.path.join(DIR, f)).convert_alpha()
           for f in os.listdir(DIR) if f.endswith(".png")}
    menu_bg = pygame.transform.scale(img["menu_bg"], (WINDOW, WINDOW))
    rects = {k: pygame.Rect(POS[name], img[name].get_size()) for k, name in BOTTLES.items()}
    big = {k: pygame.transform.scale(img[name], (int(rects[k].w * HOVER), int(rects[k].h * HOVER)))
           for k, name in BOTTLES.items()}
    cauldron_rect = pygame.Rect(POS["cauldron"], img["cauldron_empty"].get_size())

    font = pygame.font.Font(None, 44)
    title_font = pygame.font.Font(None, 120)
    buttons = make_buttons()
    back_rect = pygame.Rect(0, 0, 220, 60)
    back_rect.midbottom = (WINDOW // 2, WINDOW // 2 + 400 - 30)
    rules_img = build_rules(back_rect)

    scene = "menu"          # menu, rules или game
    game = None
    shown = -1
    running = True
    while running:
        mouse = pygame.mouse.get_pos()      # координаты окна (для меню)
        field = (mouse[0] / ZOOM, mouse[1] / ZOOM)   # координаты поля (для игры)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE and scene != "menu":
                    scene = "menu"
                    pygame.display.set_caption(TITLE)
                elif e.key == pygame.K_r and scene == "game":
                    game.reset()
                    sounds["reset"].play()
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if scene == "menu":
                    if any(r.collidepoint(e.pos) for r in buttons.values()):
                        sounds["click"].play()
                    if buttons["ИГРАТЬ"].collidepoint(e.pos):
                        game, shown, scene = Game(), -1, "game"
                    elif buttons["ПРАВИЛА"].collidepoint(e.pos):
                        scene = "rules"
                    elif buttons["ВЫХОД"].collidepoint(e.pos):
                        running = False
                elif scene == "rules":
                    if back_rect.collidepoint(e.pos):
                        sounds["click"].play()
                        scene = "menu"
                else:
                    click = (e.pos[0] / ZOOM, e.pos[1] / ZOOM)
                    for k, r in rects.items():
                        if r.collidepoint(click):
                            sounds["click"].play()      # щелчок только если попала по бутыльку
                            game.pick(k)
                    if cauldron_rect.collidepoint(click):
                        if game.phase == "wait":
                            if game.serve():
                                sounds["potion"].play()
                            else:
                                sounds["client"].play()
        dt = min(clock.tick(60) / 1000, 0.1)

        if scene in ("menu", "rules"):
            window.blit(menu_bg, (0, 0))
            if scene == "menu":
                draw_outlined(window, title_font, TITLE, (WINDOW // 2, 190))
                for name, r in buttons.items():
                    draw_button(window, font, name, r, r.collidepoint(mouse))
            else:
                window.blit(rules_img, (0, 0))
                draw_button(window, font, "НАЗАД", back_rect, back_rect.collidepoint(mouse))
            pygame.display.flip()
            continue

        # --- игра ---
        old_client = game.client
        game.update(dt)

        if game.client != old_client:
            sounds["client"].play()
    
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
            if r.collidepoint(field):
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
