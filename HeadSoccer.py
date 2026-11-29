import sys
import pygame
import Player
import Ball
import Brain
import neat
import os
import pickle
import math
import  Multiplayer


WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 577
cooldown1 = 0
loops = 0
cooldown2 = 0
pygame.init()
goal_font = pygame.font.SysFont("impact", 96)
size = (WINDOW_WIDTH, WINDOW_HEIGHT)
screen = pygame.display.set_mode(size)
pygame.display.set_caption("Head Soccer")

stadiums = []
stadiums.append(pygame.image.load("stadium1.png").convert())
stadiums.append(pygame.image.load("stadium2.png").convert())
stadiums.append(pygame.image.load("stadium3.png").convert())
stadiums.append(pygame.image.load("stadium4.png").convert())
stadiums.append(pygame.image.load("stadium5.png").convert())

player1 = Player.Player(200, WINDOW_HEIGHT - 250, "playerR.png")
player2 = Player.Player(WINDOW_WIDTH - 330, WINDOW_HEIGHT - 250, "playerL.png")

ground_y = player1.GetY()

Ball = Ball.Ball(450, "ball.png", WINDOW_HEIGHT - 133, WINDOW_WIDTH)

WHITE = (255, 255, 255)
default_boot_l = pygame.image.load("bootL.png").convert_alpha()
default_boot_r = pygame.image.load("bootR.png").convert_alpha()

scores = [pygame.image.load("0.png").convert_alpha(),
          pygame.image.load("1.png").convert_alpha(),
          pygame.image.load("2.png").convert_alpha(),
          pygame.image.load("3.png").convert_alpha(),
          pygame.image.load("4.png").convert_alpha(),
          pygame.image.load("5.png").convert_alpha(),
          pygame.image.load("6.png").convert_alpha(),
          pygame.image.load("7.png").convert_alpha(),
          pygame.image.load("8.png").convert_alpha(),
          pygame.image.load("9.png").convert_alpha()]

kick_r_frames = [
    pygame.image.load("kickL1.png").convert_alpha(),
    pygame.image.load("kickL2.png").convert_alpha()
]

kick_l_frames = [
    pygame.image.load("kickR1.png").convert_alpha(),
    pygame.image.load("kickR2.png").convert_alpha()
]

menu_img = pygame.image.load("menu.jpg").convert()
menu_img = pygame.transform.scale(menu_img, (WINDOW_WIDTH, WINDOW_HEIGHT))

multiplayer_img = pygame.image.load("multiplayer.jpg").convert()
multiplayer_img = pygame.transform.scale(multiplayer_img, (WINDOW_WIDTH, WINDOW_HEIGHT))

menu_font = pygame.font.SysFont("arial", 32, bold=True)
multiplayer_font = pygame.font.SysFont("arial", 32, bold=True)

clock = pygame.time.Clock()
REFRESH_RATE = 80

p1_last_a_click = 0
p1_last_d_click = 0
p1_double = False
p1_dash_timer = 0
p1_kicking = False
p1_kick_timer = 0

p2_last_left_click = 0
p2_last_right_click = 0
p2_double = False
p2_dash_timer = 0
p2_kicking = False
p2_kick_timer = 0

score1 = 0
score2 = 0
stadiums_count = 0
lock_timer = 0
lock = False
finish = False

def confetti():
    w, h = screen.get_width(), screen.get_height()
    colors = [(255, 50, 80), (255, 215, 0), (50, 220, 255), (80, 255, 120), (255, 120, 255)]
    background = screen.copy()

    for t in range(1, 180):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

        screen.blit(background, (0, 0))

        for i in range(60):
            from_left = i % 2 == 0
            start_x = 0 if from_left else w
            angle = math.radians(30 + (i * 17) % 50)
            speed = 11 + (i * 7) % 10

            vx = math.cos(angle) * speed * (1 if from_left else -1)
            vy = -math.sin(angle) * speed

            x = int(start_x + vx * t)
            y = int(h - 40 + vy * t + 0.14 * (t ** 2))

            if 0 <= x <= w and 0 <= y <= h:
                size = 6 + (i % 5)
                spin = int(size * abs(math.cos(t * 0.2 + i))) + 2
                pygame.draw.rect(screen, colors[i % len(colors)], (x, y, size, spin))
        if mode == 2:
            Multiplayer.update_frame(screen)

        pygame.display.flip()
        clock.tick(REFRESH_RATE)

    return True

def goal():
    if lock:
        w, h = screen.get_width(), screen.get_height()
        cy = h // 2

        if lock_timer < 20:
            t = lock_timer / 20
            x_offset = int(-w * (1 - t) ** 3)
        elif lock_timer > 155:
            t = (lock_timer - 155) / 25
            x_offset = int(w * (t ** 3))
        else:
            x_offset = 0

        band = pygame.Surface((w, 120), pygame.SRCALPHA)
        band.fill((0, 0, 0, 190))
        screen.blit(band, (x_offset, cy - 60))
        pygame.draw.line(screen, (255, 60, 60), (x_offset, cy - 60), (x_offset + w, cy - 60), 6)
        pygame.draw.line(screen, (255, 60, 60), (x_offset, cy + 60), (x_offset + w, cy + 60), 6)

        text = goal_font.render("GOAL!", True, (255, 255, 255))
        shadow = goal_font.render("GOAL!", True, (255, 60, 60))
        tx = w // 2 - text.get_width() // 2 + x_offset
        ty = cy - text.get_height() // 2
        screen.blit(shadow, (tx + 5, ty + 5))
        screen.blit(text, (tx, ty))

def reset_game():
    global score1, score2, lock, lock_timer
    global p1_kicking, p1_kick_timer, p1_double, p1_dash_timer
    global p2_kicking, p2_kick_timer, p2_double, p2_dash_timer

    score1 = 0
    score2 = 0
    lock = False
    lock_timer = 0

    p1_kicking = False
    p1_kick_timer = 0
    p1_double = False
    p1_dash_timer = 0

    p2_kicking = False
    p2_kick_timer = 0
    p2_double = False
    p2_dash_timer = 0

    player1.SetPosition(200, WINDOW_HEIGHT - 250)
    player2.SetPosition(WINDOW_WIDTH - 330, WINDOW_HEIGHT - 250)
    Ball.SetPosition(450, 0, 0)
    Ball.x_vel = 0
    Ball.y_vel = 0

def menu():
    button = 1
    buttons = [
        (1, "Single Computer", (200, 40, 40), 220),
        (2, "Play Multiplayer", (40, 170, 60), 310),
        (3, "Play Robot", (40, 100, 210), 400),
    ]

    while True:
        screen.blit(menu_img, (0, 0))

        for btn_id, label, color, y in buttons:
            rect = pygame.Rect(WINDOW_WIDTH // 2 - 160, y, 320, 65)
            pygame.draw.rect(screen, color, rect, border_radius=12)

            if button == btn_id:
                pygame.draw.rect(screen, (255, 255, 255), rect, width=5, border_radius=12)
            else:
                pygame.draw.rect(screen, (20, 20, 20), rect, width=2, border_radius=12)

            text = menu_font.render(label, True, (255, 255, 255))
            text_rect = text.get_rect(center=rect.center)
            screen.blit(text, text_rect)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return 0
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    if button > 1:
                        button -= 1
                elif event.key == pygame.K_DOWN:
                    if button < 3:
                        button += 1
                elif event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
                    return button

        pygame.display.flip()
        clock.tick(REFRESH_RATE)

def select_mode():
    while True:
        selected = menu()
        if selected == 2:
            if multiplayer() != 0:
                return selected
        else:
            return selected

def multiplayer():
    button = (1, "Create Party", (200, 40, 40), 250)

    while True:
        screen.blit(multiplayer_img, (0, 0))

        rect = pygame.Rect(WINDOW_WIDTH // 2 - 160, button[3], 320, 65)

        pygame.draw.rect(screen, button[2], rect, border_radius=12)
        pygame.draw.rect(screen, (255, 255, 255), rect, width=5, border_radius=12)

        text = menu_font.render(button[1], True, (255, 255, 255))
        text_rect = text.get_rect(center=rect.center)
        screen.blit(text, text_rect)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return 0


                elif event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
                    Multiplayer.start_server()
                    return 1

        pygame.display.flip()
        clock.tick(REFRESH_RATE)


local_dir = os.path.dirname(__file__)
config_path = os.path.join(local_dir, 'config.txt')
model_path = os.path.join(local_dir, 'best_ai_stage3.pkl')

config = neat.config.Config(neat.DefaultGenome, neat.DefaultReproduction,
                            neat.DefaultSpeciesSet, neat.DefaultStagnation,
                            config_path)

with open(model_path, "rb") as f:
    winner_genome = pickle.load(f)

net = neat.nn.FeedForwardNetwork.create(winner_genome, config)
ai_brain = Brain.Brain(net)

mode = select_mode()
if mode == 0:
    finish = True

while not finish:
    loops += 1
    if loops >=240:
        loops = 0
        cooldown1 = 0
        cooldown2 = 0
    waiting = (mode == 2 and not Multiplayer.connected)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            finish = True

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                mode = select_mode()
                if mode == 0:
                    finish = True
                else:
                    reset_game()
                break

            if not waiting:
                current_time = pygame.time.get_ticks()

                if event.key == pygame.K_w:
                    player1.do_jump()
                if event.key == pygame.K_s and not p1_kicking and cooldown1 < 5:
                    p1_kicking = True
                    p1_kick_timer = 0
                    cooldown1+=1
                if event.key == pygame.K_a:
                    if current_time - p1_last_a_click < 250:
                        p1_double = True
                        p1_dash_timer = 0
                    p1_last_a_click = current_time
                if event.key == pygame.K_d:
                    if current_time - p1_last_d_click < 250:
                        p1_double = True
                        p1_dash_timer = 0
                    p1_last_d_click = current_time

                if mode == 1:
                    if event.key == pygame.K_UP:
                        player2.do_jump()
                    if event.key == pygame.K_DOWN and not p2_kicking and cooldown2 < 5:
                        p2_kicking = True
                        p2_kick_timer = 0
                        cooldown2+=1
                    if event.key == pygame.K_LEFT:
                        if current_time - p2_last_left_click < 250:
                            p2_double = True
                            p2_dash_timer = 0
                        p2_last_left_click = current_time
                    if event.key == pygame.K_RIGHT:
                        if current_time - p2_last_right_click < 250:
                            p2_double = True
                            p2_dash_timer = 0
                        p2_last_right_click = current_time

    stadiums_count += 1
    if stadiums_count == 100:
        stadiums_count = 0
    current_stadium_index = stadiums_count // 20
    screen.blit(stadiums[current_stadium_index], (0, 0))

    keys = pygame.key.get_pressed()
    p1_move_left = keys[pygame.K_a]
    p1_move_right = keys[pygame.K_d]

    p2_move_left = False
    p2_move_right = False

    if mode == 1:
        p2_move_left = keys[pygame.K_LEFT]
        p2_move_right = keys[pygame.K_RIGHT]
    elif mode == 3 and not lock:
        ai_actions = ai_brain.think(
            (Ball.x - player2.GetX()) / WINDOW_WIDTH,
            (Ball.y - player2.GetY()) / WINDOW_HEIGHT,
            Ball.x / WINDOW_WIDTH,
            Ball.y / WINDOW_HEIGHT,
            Ball.x_vel / 20.0,
            Ball.y_vel / 20.0,
            player2.GetX() / WINDOW_WIDTH,
            (player1.GetX() - player2.GetX()) / WINDOW_WIDTH
        )

        p2_move_left = ai_actions['left']
        p2_move_right = ai_actions['right']

        if ai_actions['jump']:
            player2.do_jump()
        if ai_actions['kick'] and not p2_kicking and cooldown2 < 5:
            p2_kicking = True
            p2_kick_timer = 0
            cooldown2+=1
        if ai_actions['dash'] and not p2_double:
            p2_double = True
            p2_dash_timer = 0



    elif mode == 2 and not lock:

        remote = Multiplayer.get_inputs()

        p2_move_left = remote["left"]

        p2_move_right = remote["right"]

        if remote["jump"]:
            player2.do_jump()

        if remote["kick"] and not p2_kicking and cooldown2 < 5:
            p2_kicking = True
            cooldown2 += 1

            p2_kick_timer = 0

        if remote["dash"] and not p2_double:
            p2_double = True

            p2_dash_timer = 0


    if not lock and not waiting:
        player1.handle_movement(p1_move_left, p1_move_right, player2, WINDOW_WIDTH, p1_double)
        player2.handle_movement(p2_move_left, p2_move_right, player1, WINDOW_WIDTH, p2_double)

        player1.update_physics(player2, ground_y)
        player2.update_physics(player1, ground_y)

    current_p1_boot_r = default_boot_r

    if p1_kicking:
        p1_kick_timer += 5
        if p1_kick_timer < 20:
            current_p1_boot_r = kick_r_frames[0]
        elif p1_kick_timer < 40:
            current_p1_boot_r = kick_r_frames[1]
        elif p1_kick_timer < 60:
            current_p1_boot_r = kick_r_frames[0]
        else:
            p1_kicking = False
            p1_kick_timer = 0

    if p1_double:
        p1_dash_timer += 1
        if p1_dash_timer > 15:
            p1_double = False
            p1_dash_timer = 0

    if p2_double:
        p2_dash_timer += 1
        if p2_dash_timer > 15:
            p2_double = False
            p2_dash_timer = 0

    current_p2_boot_l = default_boot_l

    if p2_kicking:
        p2_kick_timer += 5
        if p2_kick_timer < 20:
            current_p2_boot_l = kick_l_frames[0]
        elif p2_kick_timer < 40:
            current_p2_boot_l = kick_l_frames[1]
        elif p2_kick_timer < 60:
            current_p2_boot_l = kick_l_frames[0]
        else:
            p2_kicking = False
            p2_kick_timer = 0

    player1.draw(screen, stadiums_count, default_boot_l, current_p1_boot_r, WHITE)
    player2.draw(screen, stadiums_count, current_p2_boot_l, default_boot_r, WHITE)

    Ball.update()
    Ball.check_collision(player1, True, 100, p1_kicking, 1, p1_double)
    Ball.check_collision(player2, False, 100, p2_kicking, -1, p2_double)
    Ball.draw(screen)

    if lock:
        goal()
        lock_timer += 1
        if lock_timer >= 180:
            lock = False
            lock_timer = 0

    if waiting:
        wait_text = menu_font.render("Waiting for player...", True, (255, 255, 255))
        screen.blit(wait_text, wait_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)))

    if Ball.check_goal() == 1:
        score1 += 1
        Ball.SetPosition(450, 0, 0)
        Ball.x_vel = 0
        Ball.y_vel = 0
        lock_timer = 0
        lock = True
        player1.SetPosition(200, WINDOW_HEIGHT - 250)
        player2.SetPosition(WINDOW_WIDTH - 330, WINDOW_HEIGHT - 250)
    elif Ball.check_goal() == 2:
        score2 += 1
        Ball.SetPosition(450, 0, 0)
        Ball.x_vel = 0
        Ball.y_vel = 0
        lock_timer = 0
        lock = True
        player1.SetPosition(200, WINDOW_HEIGHT - 250)
        player2.SetPosition(WINDOW_WIDTH - 330, WINDOW_HEIGHT - 250)

    if score1 > 4 or score2 > 4:
        confetti()
        mode = select_mode()
        reset_game()

    pygame.draw.rect(screen, (0, 0, 0), (452, 10, 120, 50), border_radius=12)
    pygame.draw.rect(screen, (200, 200, 200), (452, 10, 120, 50), width=3, border_radius=12)
    pygame.draw.rect(screen, (255, 0, 0), (509, 22, 6, 6), border_radius=2)
    pygame.draw.rect(screen, (255, 0, 0), (509, 38, 6, 6), border_radius=2)
    screen.blit(scores[score1], (474, 15))
    screen.blit(scores[score2], (528, 15))

    if mode == 2:
        Multiplayer.update_frame(screen)

    pygame.display.flip()
    clock.tick(REFRESH_RATE)

pygame.quit()