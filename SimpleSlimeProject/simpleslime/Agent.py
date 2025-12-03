import math
import random
import numpy as np

from image import Image

from ncca.ngl import Vec2


class Agent:
    def __init__(self, x: int, y: int) -> None:
        self.pos = Vec2(x, y)
        self.vel = Vec2(random.uniform(-1, 1), random.uniform(-1, 1)) 
        self.acc = Vec2(0, 0)

        self.deposition = 50  # amount of color to deposit
        self.senseLength = 20
        self.senseAngle = math.pi / 8

    def move(self):
        # self.vel += self.acc
        self.vel = self.vel + self.acc
        self.pos = self.pos + self.vel * 2
        self.pos = Vec2(int(self.pos.x), int(self.pos.y))

    def sense(self, trails: "np.ndarray"):  # This part is written by ChatGPT
        # Helper: sample intensity from sim_trails at a wrapped coordinate
        def sample_at(x, y):
            x = int(x) % trails.shape[1]
            y = int(y) % trails.shape[0]
            color = trails[y, x]

            return int(color)  # assuming grayscale trail

        # print(self.vel)
        x, y = self.pos.x, self.pos.y
        vx, vy = self.vel.x, self.vel.y

        # Normalize velocity (avoid zero division)
        mag = math.hypot(vx, vy)
        if mag == 0:
            vx, vy = 1, 0
            mag = 1
        vx /= mag
        vy /= mag

        # Forward / left / right sensing directions
        fx = x + vx * self.senseLength
        fy = y + vy * self.senseLength

        angleL = math.atan2(vy, vx) - self.senseAngle
        angleR = math.atan2(vy, vx) + self.senseAngle
        lx = x + math.cos(angleL) * self.senseLength
        ly = y + math.sin(angleL) * self.senseLength
        rx = x + math.cos(angleR) * self.senseLength
        ry = y + math.sin(angleR) * self.senseLength

        # Sample trail intensities
        Fstim = sample_at(fx, fy)
        Lstim = sample_at(lx, ly)
        Rstim = sample_at(rx, ry)

        # Simple steering logic
        if Lstim > Rstim and Lstim > Fstim:
            # turn left
            # print("turn left")
            vx, vy = math.cos(angleL), math.sin(angleL)
        elif Rstim > Lstim and Rstim > Fstim:
            # turn right
            # print("turn right")
            vx, vy = math.cos(angleR), math.sin(angleR)
        # else: keep same direction

        # Slight random jitter to avoid stagnation
        vx += random.uniform(-0.05, 0.05)
        vy += random.uniform(-0.05, 0.05)

        # Update velocity and normalize again
        mag = math.hypot(vx, vy)
        vx /= mag
        vy /= mag

        self.vel = Vec2(vx, vy)

    def wrap(self, width: int, height: int):
        if self.pos.x < 0:
            self.pos.x = width-1
        elif self.pos.x >= width:
            self.pos.x = 0
        if self.pos.y < 0:
            self.pos.y = height - 1
        elif self.pos.y >= height:
            self.pos.y = 0
