import random 
import math
from image import Image, rgba
# from .Population import Population


class SIM:
    def __init__(self, width : int = 512, height : int = 512)-> None:
        self.width = width
        self.height = height
        self.sim_trails = Image(self.width, self.height, (0,0,0,255))
        self.output_image = Image(self.width,self.height,(0,0,0,255))
    
    def save_image(self, fname: str) -> None:
        self.output_image.save(fname)
    
    
    def draw_trails(self,population: "Population"):
        for x in range(self.width):
            for y in range(self.height):
                trail_color = int(population._trails[y,x])
                if trail_color < 200:
                    self.sim_trails.set_pixel(x, y, rgba(trail_color,trail_color,trail_color,255))
    
    def draw_agents(self,agents):
        for agent in agents._agents:
            self.output_image.set_pixel(agent.pos.x, agent.pos.y, rgba(255,255,255,255))
    
    def update(self, agents): # agents is list of Agent
        for agent in agents._agents:
            # read trail color and add agent's deposition to it
            pixel_color = self.sim_trails.get_pixel(agent.pos[0], agent.pos[1])
            trail_color = 0
            if pixel_color[0] < 200:
                trail_color = int(pixel_color[0] + agent.deposition) 
            self.sim_trails.set_pixel(agent.pos[0], agent.pos[1], rgba(trail_color,trail_color,trail_color,255))
            
            self.output_image.set_pixel(agent.pos[0], agent.pos[1], rgba(255,255,255,255))