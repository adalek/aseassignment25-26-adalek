import random
import numpy as np
from .Agent import Agent


class Population:
    def __init__(self, width: int = 512, height: int = 512, amount: int = 10):
        self._width = width
        self._height = height
        self._num = amount
        self._agents = []
        self._trails = np.full((width, height), 0)
        self.positions = np.zeros((amount, 2), dtype=np.float32)
        self._init_agents()

    def _init_agents(self):
        for _ in range(self._num):
            self._agents.append(Agent(random.randint(0, self._width), random.randint(0, self._height)))

    def update(self, steps):
        for _ in range(steps):
            trail_next = self._trails.copy()
            # use enumerate to get index and agent in python
            # update trials after all agents have moved
            for i, agent in enumerate(self._agents):
                agent.sense(self._trails)
                agent.move()
                agent.wrap(self._width, self._height)
    
                x, y = agent.pos.x, agent.pos.y
                trail_next[x, y] += agent.deposition
    
                self.positions[i] = (x - self._width/2, y - self._height/2)
    
            self._trails = trail_next


   
