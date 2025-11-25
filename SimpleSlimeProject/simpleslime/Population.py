import math
import random
import numpy as np
from .Agent import Agent
from .SIM import SIM


class Population:
    def __init__(self, width: int = 512, height: int = 512, amount: int = 10):
        self._width = width
        self._height = height
        self._num = amount
        self._agents = []
        self._trails = np.full((width, height), 0)
        self._init_agents()

    def _init_agents(self):
        for _ in range(self._num):
            self._agents.append(Agent(random.randint(0, 512), random.randint(0, 512)))

    def update(self, steps: int, sim: "SIM"):
        for _ in range(steps):
            for i in range(len(self._agents)):
                self._agents[i].sense(self._trails)
                self._agents[i].move()
                self._agents[i].wrap(self._width, self._height)
                self._trails[self._agents[i].pos.x, self._agents[i].pos.y] += self._agents[i].deposition
            #sim.update(self)

   
