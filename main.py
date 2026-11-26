import os
import sys
import random
import pygame

clock = pygame.time.Clock()

pygame.init()

# --- Определяем, где мы: на телефоне или на компьютере ---
def is_android():
    return ('ANDROID_ROOT' in os.environ
            or 'ANDROID_DATA' in os.environ
            or 'PYANDROID' in os.environ)

ANDROID = is_android()

# --- Универсальные пути к ресурсам: работают и в exe, и из папки ---
def res_path(name):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, 'images', name)

# --- Фулскрин с сохранением пропорций ---
screen = pygame.display.set_mode((1662, 980), pygame.FULLSCREEN | pygame.SCALED)
pygame.display.set_caption("Woodland Skeleton")

# --- Джойстик ---
pygame.joystick.init()
joysticks = []
for i in range(pygame.joystick.get_count()):
    joy = pygame.joystick.Joystick(i)
    joy.init()
    joysticks.append(joy)

# --- Картинки ---
icon = pygame.image.load(res_path('sword_7603188.png')).convert_alpha()
pygame.display.set_icon(icon)

menu_1 = pygame.image.load(res_path('b28fc85f752a6ca1f21a015166571dd8.jpg')).convert()
menu = pygame.image.load(res_path('background0.png')).convert_alpha()
menu_2 = pygame.image.load(res_path('GPDce.jpg')).convert()
bg = pygame.image.load(res_path('1.jpg')).convert()

walk_left = [
    pygame.image.load(res_path('Без имени.png')).convert_alpha(),
    pygame.image.load(res_path('Без имени2.png')).convert_alpha(),
    pygame.image.load(res_path('Без имени3.png')).convert_alpha(),
]
walk_right = [
    pygame.image.load(res_path('Без имени4.png')).convert_alpha(),
    pygame.image.load(res_path('Без имени5.png')).convert_alpha(),
    pygame.image.load(res_path('Без имени6.png')).convert_alpha(),
]
player_hp_paint = [
    pygame.image.load(res_path('hearts (1).png')).convert_alpha(),
    pygame.image.load(res_path('hearts (3).png')).convert_alpha(),
    pygame.image.load(res_path('hearts (2).png')).convert_alpha(),
    pygame.image.load(res_path('hearts.png')).convert_alpha(),
]
ghost = pygame.image.load(res_path('ghost (1).png')).convert_alpha()
ghost_fly = pygame.image.load(res_path('halloween.png')).convert_alpha()
bullet = pygame.image.load(res_path('bullet.png')).convert_alpha()
settings_bg = pygame.image.load(res_path('i.jpg')).convert()
safe_flower = pygame.image.load(res_path('flower.png')).convert_alpha()
dangerous_flower = pygame.image.load(res_path('flower (1).png')).convert_alpha()

# --- Платформы ---
platform = pygame.image.load(res_path('terrain_7.png')).convert()
platform = pygame.transform.scale(platform, (200, 40))
gray_platform = platform.copy()
gray_platform.fill((120, 120, 120), special_flags=pygame.BLEND_MULT)

shop = pygame.image.load(res_path('store.png')).convert()

ghost_list_in_game = []
flower_list_in_game = []
ghost_fly_list_in_game = []
platforms_in_game = []

# --- Игрок и прыжок ---
player_speed = 5
player_x = 400
player_y = 800
bg_x = 0
is_jump = False
jump_count = 9
player_height = walk_left[0].get_height()
player_width = walk_left[0].get_width()

# ============================================================
#  СЕНСОРНЫЕ КНОПКИ
# ============================================================
screen_w, screen_h = screen.get_size()

btn_size = 120
btn_gap = 25
HIT_PAD = 30   # зона нажатия шире кнопки на 30 пикселей в каждую сторону

btn_left_rect = pygame.Rect(btn_gap, screen_h - btn_size - btn_gap, btn_size, btn_size)
btn_right_rect = pygame.Rect(btn_gap + btn_size + btn_gap, screen_h - btn_size - btn_gap, btn_size, btn_size)
btn_jump_rect = pygame.Rect(screen_w - btn_size * 2 - btn_gap * 2, screen_h - btn_size - btn_gap, btn_size, btn_size)
btn_shoot_rect = pygame.Rect(screen_w - btn_size - btn_gap, screen_h - btn_size - btn_gap, btn_size, btn_size)

def make_button_surface(color):
    surf = pygame.Surface((btn_size, btn_size), pygame.SRCALPHA)
    pygame.draw.rect(surf, color, surf.get_rect(), border_radius=20)
    return surf

# обычный вид и вид «под пальцем» — подсвеченный
btn_imgs = {
    'left':   (make_button_surface((60, 60, 60, 150)),  make_button_surface((140, 140, 140, 200))),
    'right':  (make_button_surface((60, 60, 60, 150)),  make_button_surface((140, 140, 140, 200))),
    'jump':   (make_button_surface((30, 90, 180, 150)), make_button_surface((80, 160, 255, 200))),
    'shoot':  (make_button_surface((180, 50, 50, 150)), make_button_surface((255, 110, 110, 200))),
}

try:
    btn_font = pygame.font.Font(res_path('OpenSans_Condensed-Bold.ttf'), 60)
except Exception:
    btn_font = pygame.font.SysFont('Arial', 60, bold=True)

def draw_buttons(surface):
    pressed = {
        'left': touch_left,
        'right': touch_right,
    }
    for name, rect, text in (
        ('left', btn_left_rect, '<'),
        ('right', btn_right_rect, '>'),
        ('jump', btn_jump_rect, 'ПР'),
        ('shoot', btn_shoot_rect, 'ВЫ'),
    ):
        normal, active = btn_imgs[name]
        img = active if pressed.get(name) else normal
        surface.blit(img, rect)
        txt = btn_font.render(text, True, (255, 255, 255))
        txt_rect = txt.get_rect(center=rect.center)
        surface.blit(txt, txt_rect)

def zone_at(pos):
    # какая кнопка движения под точкой касания; если палец попал
    # в зону сразу двух кнопок — выбираем ближайшую по центру
    best = None
    best_d = None
    for name, rect in (('left', btn_left_rect), ('right', btn_right_rect)):
        big = rect.inflate(HIT_PAD * 2, HIT_PAD * 2)
        if big.collidepoint(pos):
            d = abs(pos[0] - rect.centerx)
            if best is None or d < best_d:
                best, best_d = name, d
    return best

def action_at(pos):
    # тап по прыжку или выстрелу (зона тоже с запасом)
    if btn_jump_rect.inflate(HIT_PAD * 2, HIT_PAD * 2).collidepoint(pos):
        return 'jump'
    if btn_shoot_rect.inflate(HIT_PAD * 2, HIT_PAD * 2).collidepoint(pos):
        return 'shoot'
    return None

# активные касания: ключ — палец (или 'mouse'), значение — зона 'left'/'right'
active_touches = {}
touch_left = False
touch_right = False

def update_touch_flags():
    global touch_left, touch_right
    touch_left = any(z == 'left' for z in active_touches.values())
    touch_right = any(z == 'right' for z in active_touches.values())

# --- Музыка ---
pygame.mixer.music.load(res_path('bensound-nothingon.mp3'))
pygame.mixer.music.play(-1)

# --- Таймеры появления ---
ghost_timer = pygame.USEREVENT + 1
pygame.time.set_timer(ghost_timer, 3000)
flower_timer = pygame.USEREVENT + 2
pygame.time.set_timer(flower_timer, 15000)
fly_timer = pygame.USEREVENT + 3
pygame.time.set_timer(fly_timer, 8000)

# --- Текст ---
label = pygame.font.Font(res_path('OpenSans_Condensed-Bold.ttf'), 70)
small_label = pygame.font.Font(res_path('OpenSans_Condensed-Bold.ttf'), 28)
lose_label = label.render('Вы проиграли!', True, (193, 196, 199))
win_label = label.render('Победа!', True, (52, 168, 83))
restart_label = label.render('Играть заново', True, (115, 132, 148))
restart_label_rect = restart_label.get_rect(topleft=(560, 300))
level_select_label = label.render('Выбрать уровень', True, (0, 170, 255))
level_select_rect = level_select_label.get_rect(topleft=(540, 400))
settings_label = label.render('  Настройки', True, (66, 133, 244))
settings_rect = settings_label.get_rect(topleft=(560, 500))
back_label = label.render('      Назад', True, (193, 196, 199))
back_rect = back_label.get_rect(topleft=(560, 650))
settings_text = label.render('A - ВЛЕВО  D - ВПРАВО  W - СТРЕЛЯТЬ  SPACE - ПРЫЖОК', True, (52, 168, 83))
menu_start = label.render('              Играть ', True, (52, 168, 83))
menu_start_rect = menu_start.get_rect(topleft=(450, 400))

# --- Меню выбора уровня ---
DARK_BLUE = (0, 90, 160)
LIGHT_BLUE = (60, 200, 255)
GRAY = (100, 100, 100)
WHITE = (255, 255, 255)

menu_2_title = label.render('Выбор уровня', True, WHITE)
menu_2_title_rect = menu_2_title.get_rect(topleft=(650, 100))

menu_2_back = label.render('Назад', True, (193, 196, 199))
menu_2_back_rect = menu_2_back.get_rect(topleft=(700, 800))

# --- Поле ввода секретного кода ---
code_box = pygame.Rect(632, 700, 400, 50)
level_code = ''
code_hint_label = None
code_hint_rect = None

# --- Состояние игры ---
bullets_left = 5
bullets = []
player_hp = 3
score = 0
player_anim_count = 0
mode = 'normal'

unlocked = {
    'normal': True,
    'first': True,
    'second': False,
    'third': False,
    'fourth': False,
    'fifth': False,
}
next_level = {
    'normal': 'first',
    'first': 'second',
    'second': 'third',
    'third': 'fourth',
    'fourth': 'fifth',
}

scene = 'menu'
running = True

def create_platforms():
    platforms_in_game.clear()
    y = 750
    p1 = platform.get_rect(topleft=(300, y))
    p2 = platform.get_rect(topleft=(1000, y))
    platforms_in_game.append([p1, 3, 0.0, 0.0])
    platforms_in_game.append([p2, -3, 0.0, 0.0])

def reset_game():
    global player_x, player_y, bullets_left, player_hp, score
    global is_jump, jump_count, bg_x, player_anim_count
    player_x = 400
    player_y = 800
    ghost_list_in_game.clear()
    flower_list_in_game.clear()
    ghost_fly_list_in_game.clear()
    bullets.clear()
    active_touches.clear()
    if mode in ('normal', 'fifth'):
        create_platforms()
    else:
        platforms_in_game.clear()
    if mode == 'first':
        bullets_left = 0
    else:
        bullets_left = 5
    player_hp = 3
    score = 0
    is_jump = False
    jump_count = 9
    bg_x = 0
    player_anim_count = 0

def win_check():
    if mode == 'first' and score >= 5:
        return True
    if mode == 'second' and score >= 10:
        return True
    if mode == 'third' and score >= 15:
        return True
    if mode == 'fourth' and score >= 15:
        return True
    if mode == 'fifth' and score >= 20:
        return True
    return False

while running:
    # ---------- СОБЫТИЯ ----------
    mouse_clicked = False
    joystick_clicked = False

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # на телефоне мышиные события от касаний не нужны — SDL
        # рисует «виртуальную мышь», из-за неё и было двоение ввода
        elif ANDROID and event.type in (pygame.MOUSEBUTTONDOWN,
                                        pygame.MOUSEBUTTONUP,
                                        pygame.MOUSEMOTION):
            continue

        elif event.type == ghost_timer:
            ghost_list_in_game.append(ghost.get_rect(topleft=(1670, 800)))

        elif event.type == flower_timer:
            kind = random.choice(['safe', 'dangerous'])
            img = safe_flower if kind == 'safe' else dangerous_flower
            y = random.randint(635, 760)
            flower_list_in_game.append((kind, img.get_rect(topleft=(1670, y))))

        elif event.type == fly_timer:
            ghost_fly_list_in_game.append(ghost_fly.get_rect(topleft=(1670, 640)))

        # --- КАСАНИЯ ПАЛЬЦАМИ ---
        elif event.type == pygame.FINGERDOWN:
            if scene == 'game':
                pos = (int(event.x * screen_w), int(event.y * screen_h))
                zone = zone_at(pos)
                if zone is not None:
                    active_touches[event.finger_id] = zone
                act = action_at(pos)
                if act == 'jump' and not is_jump:
                    is_jump = True
                elif act == 'shoot' and bullets_left > 0 and mode != 'first':
                    bullets.append(bullet.get_rect(topleft=(player_x + 30, player_y + 10)))
                    bullets_left -= 1
            else:
                # тап по меню = клик; позицию возьмём из pygame.mouse,
                # её SDL честно масштабирует под экран
                mouse_clicked = True

        elif event.type == pygame.FINGERMOTION:
            # палец ведут по экрану — пересчитываем его зону,
            # так работает переход с «‹» на «›» без отпускания
            if scene == 'game':
                pos = (int(event.x * screen_w), int(event.y * screen_h))
                zone = zone_at(pos)
                if zone is not None:
                    active_touches[event.finger_id] = zone
                else:
                    active_touches.pop(event.finger_id, None)

        elif event.type == pygame.FINGERUP:
            active_touches.pop(event.finger_id, None)

        # --- КЛИКИ МЫШЬЮ (компьютер) ---
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if scene == 'game':
                active_touches['mouse'] = zone_at(event.pos)
                act = action_at(event.pos)
                if act == 'jump' and not is_jump:
                    is_jump = True
                elif act == 'shoot' and bullets_left > 0 and mode != 'first':
                    bullets.append(bullet.get_rect(topleft=(player_x + 30, player_y + 10)))
                    bullets_left -= 1
            else:
                mouse_clicked = True

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            active_touches.pop('mouse', None)

        # --- геймпад ---
        elif event.type == pygame.JOYDEVICEADDED:
            joy = pygame.joystick.Joystick(event.device_index)
            joy.init()
            joysticks.append(joy)
        elif event.type == pygame.JOYDEVICEREMOVED:
            for j in joysticks[:]:
                if j.get_instance_id() == event.instance_id:
                    joysticks.remove(j)
        elif event.type == pygame.JOYBUTTONDOWN:
            if event.button == 0:
                joystick_clicked = True
            elif scene == 'game':
                if event.button == 0 and not is_jump:
                    is_jump = True
                if event.button == 2 and bullets_left > 0 and mode != 'first':
                    bullets.append(bullet.get_rect(topleft=(player_x + 30, player_y + 10)))
                    bullets_left -= 1

        # --- клавиатура ---
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_1:
            pygame.display.toggle_fullscreen()
        elif scene == 'menu_2' and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                level_code = level_code[:-1]
            elif event.unicode and event.unicode.isprintable() and len(level_code) < 20:
                level_code += event.unicode
            if level_code.strip().lower() == 'альпи':
                unlocked['normal'] = True
                unlocked['first'] = True
                unlocked['second'] = True
                unlocked['third'] = True
                unlocked['fourth'] = True
                unlocked['fifth'] = True
                level_code = ''
                code_hint_label = label.render('Все уровни открыты!', True, (171, 39, 79))
                code_hint_rect = code_hint_label.get_rect(center=(831, 780))
        elif scene == 'game':
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE and not is_jump:
                is_jump = True
            if event.type == pygame.KEYUP and event.key == pygame.K_w and bullets_left > 0 and mode != 'first':
                bullets.append(bullet.get_rect(topleft=(player_x + 30, player_y + 10)))
                bullets_left -= 1

    # страховка для мыши: пока кнопка зажата — зона пересчитывается
    # по текущему положению курсора; отпустили — зона исчезает
    if 'mouse' in active_touches:
        if not pygame.mouse.get_pressed()[0]:
            active_touches.pop('mouse', None)
        else:
            z = zone_at(pygame.mouse.get_pos())
            if z is not None:
                active_touches['mouse'] = z
            else:
                active_touches.pop('mouse', None)

    # вне игры удержания не нужны — чистим
    if scene != 'game' and active_touches:
        active_touches.clear()

    update_touch_flags()

    mouse = pygame.mouse.get_pos()
    clicked = mouse_clicked or joystick_clicked

    # ================= ГЛАВНОЕ МЕНЮ =================
    if scene == 'menu':
        screen.blit(menu_1, (0, 0))
        screen.blit(menu_start, menu_start_rect)
        if clicked and menu_start_rect.collidepoint(mouse):
            scene = 'menu_2'

    # ================= МЕНЮ ВЫБОРА УРОВНЯ =================
    elif scene == 'menu_2':
        screen.blit(menu_2, (0, -50))
        screen.blit(menu_2_title, menu_2_title_rect)

        square_size = 140
        gap = 50
        total_width = square_size * 6 + gap * 5
        start_x = (1662 - total_width) // 2
        square_y = 450

        square_normal = pygame.Rect(start_x, square_y, square_size, square_size)
        square1 = pygame.Rect(start_x + (square_size + gap), square_y, square_size, square_size)
        square2 = pygame.Rect(start_x + (square_size + gap) * 2, square_y, square_size, square_size)
        square3 = pygame.Rect(start_x + (square_size + gap) * 3, square_y, square_size, square_size)
        square4 = pygame.Rect(start_x + (square_size + gap) * 4, square_y, square_size, square_size)
        square5 = pygame.Rect(start_x + (square_size + gap) * 5, square_y, square_size, square_size)

        for sq, text, font, level_key in (
            (square_normal, 'Обычный', small_label, 'normal'),
            (square1, '1', label, 'first'),
            (square2, '2', label, 'second'),
            (square3, '3', label, 'third'),
            (square4, '4', label, 'fourth'),
            (square5, '5', label, 'fifth'),
        ):
            if not unlocked[level_key]:
                pygame.draw.rect(screen, GRAY, sq, border_radius=20)
                text_label = font.render(text, True, (180, 180, 180))
                text_rect = text_label.get_rect(center=sq.center)
                screen.blit(text_label, text_rect)
            else:
                hovered = sq.collidepoint(mouse)
                color = LIGHT_BLUE if hovered else DARK_BLUE
                pygame.draw.rect(screen, color, sq, border_radius=20)
                text_label = font.render(text, True, WHITE)
                text_rect = text_label.get_rect(center=sq.center)
                screen.blit(text_label, text_rect)

        screen.blit(menu_2_back, menu_2_back_rect)
        screen.blit(shop, (50, 500))

        code_hint_1 = small_label.render('Введите код (если есть):', True, (255, 255, 255))
        screen.blit(code_hint_1, (632, 670))
        pygame.draw.rect(screen, DARK_BLUE, code_box, border_radius=10)
        pygame.draw.rect(screen, WHITE, code_box, 2, border_radius=10)
        code_text = small_label.render(level_code + '|', True, WHITE)
        screen.blit(code_text, (code_box.x + 10, code_box.y + 10))

        if code_hint_label is not None:
            screen.blit(code_hint_label, code_hint_rect)

        if clicked and square_normal.collidepoint(mouse) and unlocked['normal']:
            mode = 'normal'
            reset_game()
            scene = 'game'
        elif clicked and square1.collidepoint(mouse) and unlocked['first']:
            mode = 'first'
            reset_game()
            scene = 'game'
        elif clicked and square2.collidepoint(mouse) and unlocked['second']:
            mode = 'second'
            reset_game()
            scene = 'game'
        elif clicked and square3.collidepoint(mouse) and unlocked['third']:
            mode = 'third'
            reset_game()
            scene = 'game'
        elif clicked and square4.collidepoint(mouse) and unlocked['fourth']:
            mode = 'fourth'
            reset_game()
            scene = 'game'
        elif clicked and square5.collidepoint(mouse) and unlocked['fifth']:
            mode = 'fifth'
            reset_game()
            scene = 'game'
        elif clicked and menu_2_back_rect.collidepoint(mouse):
            scene = 'menu'
            level_code = ''
            code_hint_label = None

    # ================= ИГРА =================
    elif scene == 'game':
        dt = clock.get_time() / 1000

        # фон
        screen.blit(bg, (bg_x, 0))
        screen.blit(bg, (bg_x + 1662, 0))
        bg_x -= 2
        if bg_x == -1662:
            bg_x = 0

        # счёт и жизни
        score_text = label.render(f"Счёт: {score}", True, (255, 255, 255))
        screen.blit(score_text, (10, 5))
        screen.blit(player_hp_paint[player_hp], (1550, 5))

        # платформы
        if mode in ('normal', 'fifth'):
            bottom_now = player_y + player_height
            for item in platforms_in_game:
                plat, plat_speed, stand_time, gray_time = item
                if gray_time > 0:
                    screen.blit(gray_platform, plat)
                else:
                    screen.blit(platform, plat)
                plat.x += plat_speed
                if plat.x <= 0:
                    plat.x = 0
                    item[1] = abs(plat_speed)
                elif plat.x + plat.width >= 1662:
                    plat.x = 1662 - plat.width
                    item[1] = -abs(plat_speed)
                if gray_time > 0:
                    item[3] = max(gray_time - dt, 0)
                    item[2] = 0.0
                elif (not is_jump
                        and abs(bottom_now - plat.y) <= 4
                        and player_x + player_width > plat.x
                        and player_x < plat.x + plat.width):
                    player_x += item[1]
                    if player_x < 50:
                        player_x = 50
                    elif player_x > 800:
                        player_x = 800
                    item[2] = stand_time + dt
                    if item[2] >= 3:
                        item[2] = 0.0
                        item[3] = 5.0
                else:
                    item[2] = 0.0

        # прямоугольник игрока и позиция ног до физики прыжка
        player_rect = walk_left[0].get_rect(topleft=(player_x, player_y))
        prev_bottom = player_y + player_height

        # призраки
        for ghost_rect in ghost_list_in_game[:]:
            screen.blit(ghost, ghost_rect)
            ghost_rect.x -= 10
            if player_rect.colliderect(ghost_rect):
                player_hp = max(player_hp - 1, 0)
                ghost_list_in_game.remove(ghost_rect)
                if player_hp == 0:
                    scene = 'lose'
                    active_touches.clear()
            elif ghost_rect.x < -10:
                ghost_list_in_game.remove(ghost_rect)
                score += 1
                if win_check():
                    if mode in next_level:
                        unlocked[next_level[mode]] = True
                    scene = 'win'

        # летающий призрак
        if scene == 'game' and mode in ('normal', 'fourth', 'fifth'):
            for fly_rect in ghost_fly_list_in_game[:]:
                screen.blit(ghost_fly, fly_rect)
                fly_rect.x -= 13
                if player_rect.colliderect(fly_rect):
                    player_hp = max(player_hp - 2, 0)
                    ghost_fly_list_in_game.remove(fly_rect)
                    if player_hp == 0:
                        scene = 'lose'
                        active_touches.clear()
                elif fly_rect.x < -10:
                    ghost_fly_list_in_game.remove(fly_rect)

        # цветы
        if scene == 'game' and mode in ('normal', 'third', 'fourth', 'fifth'):
            for item in flower_list_in_game[:]:
                kind, flower_rect = item
                img = safe_flower if kind == 'safe' else dangerous_flower
                screen.blit(img, flower_rect)
                flower_rect.x -= 7
                if player_rect.colliderect(flower_rect):
                    if kind == 'safe':
                        player_hp = min(player_hp + 1, 3)
                    else:
                        player_hp = max(player_hp - 1, 0)
                    flower_list_in_game.remove(item)
                    if player_hp == 0:
                        scene = 'lose'
                        active_touches.clear()
                elif flower_rect.x < -10:
                    flower_list_in_game.remove(item)

        # --- движение: клавиатура ИЛИ сенсор ИЛИ стик ---
        keys = pygame.key.get_pressed()
        axis_x = 0
        if joysticks:
            axis_x = joysticks[0].get_axis(0)
            if abs(axis_x) < 0.3:
                axis_x = 0

        going_left = keys[pygame.K_a] or touch_left or axis_x < 0
        going_right = keys[pygame.K_d] or touch_right or axis_x > 0

        if going_left and not going_right and player_x > 50:
            player_x -= player_speed
            screen.blit(walk_left[player_anim_count], (player_x, player_y))
        elif going_right and not going_left and player_x < 800:
            player_x += player_speed
            screen.blit(walk_right[player_anim_count], (player_x, player_y))
        else:
            screen.blit(walk_right[player_anim_count], (player_x, player_y))

        # прыжок
        if is_jump:
            if jump_count >= -9:
                if jump_count > 0:
                    player_y -= (jump_count ** 2) / 2
                else:
                    player_y += (jump_count ** 2) / 2
                jump_count -= 1
            else:
                is_jump = False
                jump_count = 9

        # посадка на платформу
        if is_jump and jump_count <= 0 and mode in ('normal', 'fifth'):
            new_bottom = player_y + player_height
            for item in platforms_in_game:
                if item[3] > 0:
                    continue
                plat = item[0]
                if (prev_bottom <= plat.y + 4
                        and new_bottom >= plat.y
                        and player_x + player_width > plat.x
                        and player_x < plat.x + plat.width):
                    player_y = plat.y - player_height
                    is_jump = False
                    jump_count = 9
                    break

        # поддержка на платформе
        if not is_jump and mode in ('normal', 'fifth'):
            bottom = player_y + player_height
            on_ground = bottom >= 800
            if not on_ground:
                on_platform = False
                for item in platforms_in_game:
                    if item[3] > 0:
                        continue
                    plat = item[0]
                    if (abs(bottom - plat.y) <= 4
                            and player_x + player_width > plat.x
                            and player_x < plat.x + plat.width):
                        on_platform = True
                        break
                if not on_platform:
                    is_jump = True
                    jump_count = 0

        # анимация ходьбы
        if player_anim_count == 2:
            player_anim_count = 0
        else:
            player_anim_count += 1

        # пули
        if mode != 'first':
            for b in bullets[:]:
                screen.blit(bullet, (b.x, b.y))
                b.x += 4
                hit = False
                for g in ghost_list_in_game:
                    if b.colliderect(g):
                        ghost_list_in_game.remove(g)
                        score += 1
                        hit = True
                        break
                if not hit and mode in ('normal', 'fourth', 'fifth'):
                    for g in ghost_fly_list_in_game:
                        if b.colliderect(g):
                            ghost_fly_list_in_game.remove(g)
                            score += 1
                            hit = True
                            break
                if hit or b.x > 1662:
                    bullets.remove(b)

        # кнопки поверх всего
        draw_buttons(screen)

    # ================= ЭКРАН ПРОИГРЫША =================
    elif scene == 'lose':
        screen.blit(menu, (0, 0))
        screen.blit(lose_label, (560, 200))
        screen.blit(restart_label, restart_label_rect)
        screen.blit(level_select_label, level_select_rect)
        screen.blit(settings_label, settings_rect)
        score_text = label.render(f"Счёт: {score}", True, (255, 255, 255))
        screen.blit(score_text, (650, 600))

        if clicked and restart_label_rect.collidepoint(mouse):
            reset_game()
            scene = 'game'
        elif clicked and level_select_rect.collidepoint(mouse):
            scene = 'menu_2'
        elif clicked and settings_rect.collidepoint(mouse):
            scene = 'settings'

    # ================= ЭКРАН ПОБЕДЫ =================
    elif scene == 'win':
        screen.blit(menu, (0, 0))
        screen.blit(win_label, (620, 200))
        screen.blit(restart_label, restart_label_rect)
        screen.blit(level_select_label, level_select_rect)
        screen.blit(settings_label, settings_rect)
        score_text = label.render(f"Счёт: {score}", True, (255, 255, 255))
        screen.blit(score_text, (650, 600))

        if clicked and restart_label_rect.collidepoint(mouse):
            reset_game()
            scene = 'game'
        elif clicked and level_select_rect.collidepoint(mouse):
            scene = 'menu_2'
        elif clicked and settings_rect.collidepoint(mouse):
            scene = 'settings'

    # ================= НАСТРОЙКИ =================
    elif scene == 'settings':
        screen.blit(settings_bg, (0, 0))
        screen.blit(settings_text, (50, 200))
        screen.blit(back_label, back_rect)
        if clicked and back_rect.collidepoint(mouse):
            if win_check():
                scene = 'win'
            else:
                scene = 'lose'

    pygame.display.update()
    clock.tick(15)

pygame.quit()
