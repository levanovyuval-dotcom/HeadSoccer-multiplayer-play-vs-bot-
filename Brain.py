class Brain:
    def __init__(self, net):
        self.net = net

    def think(self, dx_ball, dy_ball, ball_x, ball_y, ball_x_vel, ball_y_vel, p2_x, dx_p1):
        inputs = (
            dx_ball,
            dy_ball,
            ball_x,
            ball_y,
            ball_x_vel,
            ball_y_vel,
            p2_x,
            dx_p1
        )

        output = self.net.activate(inputs)

        actions = {
            'left': output[0] < -0.2,
            'right': output[0] > 0.2,
            'jump': output[1] > 0.3,
            'kick': output[2] > 0.3,
            'dash': output[3] > 0.5
        }

        return actions