import pygame
import math


class Ball:
    def __init__(self, x, file, ground_y, WINDOWS_WIDTH):
        self.x = x
        self.y = 0
        self.ground_y = ground_y
        self.x_vel = 0
        self.y_vel = 0
        self.gravity = 0.2
        self.ballR = 25
        self.headR = 50
        self.original_image = pygame.image.load(file).convert_alpha()
        self.angle = 0
        self.WINDOW_WIDTH = WINDOWS_WIDTH
        self.kick_cooldown = 0

    def draw(self, screen):

        self.angle -= self.x_vel
        rotated_image = pygame.transform.rotate(self.original_image, self.angle)
        rect = rotated_image.get_rect(center=(self.x + 25, self.y + 25))
        screen.blit(rotated_image, rect.topleft)

    def update(self):
        if self.kick_cooldown > 0:
            self.kick_cooldown -= 1

        self.y_vel += self.gravity
        self.y += self.y_vel
        self.x += self.x_vel

        if self.y_vel > 0 and self.y + 50 >= 280 and self.y + 50 <= 300:
            if self.x <= 65 or self.x >= self.WINDOW_WIDTH - 65 - 50:
                self.y = 280 - 50
                x_vel = self.x_vel + 10
                self.y_vel *= -0.8
                self.x_vel *= 0.9

        if self.y >= self.ground_y - 50:
            self.y = self.ground_y - 50
            self.y_vel *= -0.8
            self.x_vel *= 0.9

        if self.x >= self.WINDOW_WIDTH - 50:
            self.x = self.WINDOW_WIDTH - 50
            self.x_vel *= -0.8
        elif self.x <= 0:
            self.x = 0
            self.x_vel *= -0.8

    def check_collision(self, player, is_facing_right, player_image_width, is_kicking, num,double):
        if is_facing_right:
            head_center_x = player.GetX() + 50
        else:
            head_center_x = player.GetX() + (player_image_width - 50)

        head_center_y = player.GetY() + 50

        ball_center_x = self.x + 25
        ball_center_y = self.y + 25

        dx = ball_center_x - head_center_x
        dy = ball_center_y - head_center_y

        distance = math.sqrt(math.pow(dx, 2) + math.pow(dy, 2))

        if distance < (self.ballR + self.headR):
            if distance > 0:
                nx = dx / distance
                ny = dy / distance

                power = 9
                self.x_vel = nx * power
                self.y_vel = ny * power

                overlap = (self.ballR + self.headR) - distance
                self.x += nx * overlap
                self.y += ny * overlap

                self.y_vel *= 0.8
                if double:
                    self.x_vel *= 2
                if not player.is_moving:
                    self.x_vel *= 0.5

                if is_kicking and self.kick_cooldown == 0:
                    disX = ball_center_x - head_center_x
                    disY = head_center_y - ball_center_y

                    if num > 0:
                        if disX > 0 and disY > -75:
                            self.x_vel *= 1.5
                            self.y_vel = -abs(self.y_vel) - 10
                            self.kick_cooldown = 15
                    elif num < 0:
                        if disX < 0 and disY > -75:
                            self.x_vel *= 1.5
                            self.y_vel = -abs(self.y_vel) - 10
                            self.kick_cooldown = 15

                    if self.x_vel > 25:
                        self.x_vel = 25
                    elif self.x_vel < -25:
                        self.x_vel = -25

                    if self.y_vel < -10:
                        self.y_vel = -10

    def check_goal(self):
        if self.x <= 65 and self.y + 25 > 280:

            if self.y >= self.ground_y - 50 or self.x <= 0:
                return 2

        if self.x >= self.WINDOW_WIDTH - 65 - 50 and self.y + 25 > 280:
            if self.y >= self.ground_y - 50 or self.x >= self.WINDOW_WIDTH - 50:
                return 1

        return 0

    def SetPosition(self, x, y, x_vel):
        self.x = x
        self.y = y
        self.x_vel = x_vel


