import math
import random

from .Agent import Agent
from .SIM import SIM


class Population:
    def __init__(self, amount: int = 10):
        self._num = amount
        self._agents = []
        self._init_agents()

    def _init_agents(self):
        for _ in range(self._num):
            self._agents.append(Agent(random.randint(0, 512), random.randint(0, 512)))

    def update(self, steps: int, sim: "SIM"):
        for _ in range(steps):
            for i in range(len(self._agents)):
                self._agents[i].sense(sim.sim_trails)
                self._agents[i].move()
                self._agents[i].wrap(512, 512)
            sim.update(self)
