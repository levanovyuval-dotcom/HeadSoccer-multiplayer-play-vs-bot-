import pygame


class Player:
    def __init__(self, x, y, file):
        self.x = x
        self.y = y
        self.jump = False
        self.y_velocity = 0
        self.gravity = 1
        self.p_ontop = False
        self.head_width = 100
        self.head_height = 120
        self.is_moving = False



        self.stadium = pygame.image.load(file).convert_alpha()

    def draw(self, screen,count,boot_l,boot_r,WHITE):

        self.boot_l = boot_l
        self.boot_l.set_colorkey(WHITE)

        self.boot_r = boot_r
        self.boot_r.set_colorkey(WHITE)
        if not self.is_moving:
            screen.blit(self.stadium, (self.x, self.y))
            screen.blit(self.boot_l, (self.x - 5, self.y + 25))
            screen.blit(self.boot_r, (self.x + 15, self.y + 25))
        else:
            count = count // 10
            if count % 2 == 0:
                screen.blit(self.stadium, (self.x, self.y))
                screen.blit(self.boot_l, (self.x - 5, self.y + 25))
                screen.blit(self.boot_r, (self.x + 15, self.y + 25))
            else:
                screen.blit(self.stadium, (self.x, self.y))
                screen.blit(self.boot_l, (self.x - 2, self.y + 25))
                screen.blit(self.boot_r, (self.x + 12, self.y + 25))

    def SetPosition(self, x, y):
        self.x = x
        self.y = y

    def GetX(self):
        return self.x
    def GetY(self):
        return self.y

    def do_jump(self):
        if self.jump == False:
            self.jump = True
            self.y_velocity = -16
            self.p_ontop = False

    def handle_movement(self, move_left, move_right, other_player, window_width, double):
        if double:
            moving = 25
        else:
            moving = 5
        self.is_moving = False

        if move_left and self.GetX() > 20:
            if self.GetY() < other_player.GetY() - 90 or self.GetY() > other_player.GetY() + 90 or self.GetX() < other_player.GetX() or self.GetX() > other_player.GetX() + self.head_width:
                self.SetPosition(self.GetX() - moving, self.GetY())
                self.is_moving = True

        if move_right and self.GetX() < window_width - 110:
            if self.GetY() < other_player.GetY() - 90 or self.GetY() > other_player.GetY() + 90 or self.GetX() > other_player.GetX() or self.GetX() + self.head_width < other_player.GetX():
                self.SetPosition(self.GetX() + moving, self.GetY())
                self.is_moving = True

    def update_physics(self, other_player, ground_y):
        if self.jump:
            self.SetPosition(self.GetX(), self.GetY() + self.y_velocity)
            self.y_velocity += self.gravity

            if self.GetY() >= ground_y:
                self.SetPosition(self.GetX(), ground_y)
                self.jump = False
                self.y_velocity = 0

            overlapping_x = self.GetX() + self.head_width > other_player.GetX() + 20 and self.GetX() < other_player.GetX() + self.head_width - 20

            if overlapping_x and self.y_velocity > 0 and self.GetY() < other_player.GetY() and self.GetY() + 90 >= other_player.GetY():
                self.SetPosition(self.GetX(), other_player.GetY() - 105)
                self.p_ontop = True
                self.jump = False
                self.y_velocity = 0

        if self.p_ontop:
            other_player.y_velocity /= 1.2
            overlapping_x = self.GetX() + self.head_width > other_player.GetX() + 20 and self.GetX() < other_player.GetX() + self.head_width - 20

            if not overlapping_x:
                self.p_ontop = False
                self.jump = True
            else:
                self.SetPosition(self.GetX(), other_player.GetY() - 105)

    def get_head_center(self, is_facing_right, player_image_width):
        head_center_y = self.GetY() - 120

        if is_facing_right:
            head_center_x = self.GetX() + 46
        else:
            head_center_x = self.GetX() + (player_image_width - 46)

        return head_center_x, head_center_y

    def SetPosition(self, x, y):
        self.x = x
        self.y = y