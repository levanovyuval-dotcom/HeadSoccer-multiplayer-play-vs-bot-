import pygame
import Player
import Ball
import Brain
import neat
import os
import pickle

WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 577
REFRESH_RATE = 60
WHITE = (255, 255, 255)

pygame.init()
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Head Soccer - Play vs AI")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 64)

local_dir = os.path.dirname(__file__)
config_path = os.path.join(local_dir, "config.txt")
model_path = os.path.join(local_dir, "best_ai_stage3.pkl")

config = neat.config.Config(
    neat.DefaultGenome,
    neat.DefaultReproduction,
    neat.DefaultSpeciesSet,
    neat.DefaultStagnation,
    config_path
)

with open(model_path, "rb") as f:
    winner = pickle.load(f)

net = neat.nn.FeedForwardNetwork.create(winner, config)
ai_brain = Brain.Brain(net)

stadium = pygame.image.load("stadium1.png").convert()
default_boot_l = pygame.image.load("bootL.png").convert_alpha()
default_boot_r = pygame.image.load("bootR.png").convert_alpha()

kick_r_frames = [
    pygame.image.load("kickL1.png").convert_alpha(),
    pygame.image.load("kickL2.png").convert_alpha()
]
kick_l_frames = [
    pygame.image.load("kickR1.png").convert_alpha(),
    pygame.image.load("kickR2.png").convert_alpha()
]

player1 = Player.Player(200, WINDOW_HEIGHT - 250, "playerR.png")
player2 = Player.Player(WINDOW_WIDTH - 330, WINDOW_HEIGHT - 250, "playerL.png")
ground_y = player1.GetY()
ball = Ball.Ball(200, "ball.png", WINDOW_HEIGHT - 133, WINDOW_WIDTH)


def reset_positions():
    player1.SetPosition(200, WINDOW_HEIGHT - 250)
    player2.SetPosition(WINDOW_WIDTH - 330, WINDOW_HEIGHT - 250)
    ball.SetPosition(450, 0, 0)
    ball.x_vel = 0
    ball.y_vel = 0


reset_positions()

score_p1 = 0
score_p2 = 0

p1_kicking = False
p1_double = False
p1_last_a_click = 0
p1_last_d_click = 0
p1_dash_timer = 0
p1_kick_timer = 0

p2_kicking = False
p2_double = False
p2_dash_timer = 0
p2_kick_timer = 0

frames = 0
running = True

while running:
    frames += 1

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            current_time = pygame.time.get_ticks()
            if event.key == pygame.K_w:
                player1.do_jump()
            if event.key == pygame.K_s and not p1_kicking:
                p1_kicking = True
                p1_kick_timer = 0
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

    keys = pygame.key.get_pressed()
    p1_move_left = keys[pygame.K_a]
    p1_move_right = keys[pygame.K_d]

    ai_actions = ai_brain.think(
        (ball.x - player2.GetX()) / WINDOW_WIDTH,
        (ball.y - player2.GetY()) / WINDOW_HEIGHT,
        ball.x / WINDOW_WIDTH,
        ball.y / WINDOW_HEIGHT,
        ball.x_vel / 20.0,
        ball.y_vel / 20.0,
        player2.GetX() / WINDOW_WIDTH,
        (player1.GetX() - player2.GetX()) / WINDOW_WIDTH
    )

    p2_move_left = ai_actions['left']
    p2_move_right = ai_actions['right']

    if ai_actions['jump']:
        player2.do_jump()
    if ai_actions['kick'] and not p2_kicking:
        p2_kicking = True
        p2_kick_timer = 0
    if ai_actions['dash'] and not p2_double:
        p2_double = True
        p2_dash_timer = 0

    player1.handle_movement(p1_move_left, p1_move_right, player2, WINDOW_WIDTH, p1_double)
    player2.handle_movement(p2_move_left, p2_move_right, player1, WINDOW_WIDTH, p2_double)

    player1.update_physics(player2, ground_y)
    player2.update_physics(player1, ground_y)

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

    current_p1_boot_r = default_boot_r
    current_p2_boot_l = default_boot_l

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

    ball.update()
    ball.check_collision(player1, True, 100, p1_kicking, 1, p1_double)
    ball.check_collision(player2, False, 100, p2_kicking, -1, p2_double)

    goal = ball.check_goal()
    if goal == 1:
        score_p1 += 1
        reset_positions()
        pygame.time.delay(800)
    elif goal == 2:
        score_p2 += 1
        reset_positions()
        pygame.time.delay(800)

    screen.blit(stadium, (0, 0))
    player1.draw(screen, frames, default_boot_l, current_p1_boot_r, WHITE)
    player2.draw(screen, frames, current_p2_boot_l, default_boot_r, WHITE)
    ball.draw(screen)

    score_text = font.render(f"{score_p1} - {score_p2}", True, WHITE)
    screen.blit(score_text, (WINDOW_WIDTH // 2 - score_text.get_width() // 2, 20))

    pygame.display.flip()
    clock.tick(REFRESH_RATE)

pygame.quit()