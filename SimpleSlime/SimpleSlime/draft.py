import random 
import math

from image import Image, rgba

class SIM:
    def __init__(self, width : int = 512, height : int = 512)-> None:
        self.width = width
        self.height = height
        self.sim_trails = Image(self.width, self.height, (0,0,0,255))
        self.output_image = Image(self.width,self.height,(0,0,0,255))
    
    def save_image(self, fname: str) -> None:
        self.output_image.save(fname)
        
    def update(self, agents): # agents is list of Agent
        for agent in agents:
            # read trail color and add agent's deposition to it
            pixel_color = self.sim_trails.get_pixel(agent.pos[0], agent.pos[1])
            trail_color = 0
            if pixel_color[0] < 200:
                trail_color = int(pixel_color[0] + agent.deposition) 
            self.sim_trails.set_pixel(agent.pos[0], agent.pos[1], rgba(trail_color,trail_color,trail_color,255))
            
            self.output_image.set_pixel(agent.pos[0], agent.pos[1], rgba(255,255,255,255))
    
class Agent:
    def __init__(self, x : int, y : int)-> None:
        self.pos = x,y
        self.vel = random.uniform(-1,1), random.uniform(-1,1) # i don't know if needed use Vec2 class or just use tuple
        self.acc = 0,0
        
        self.deposition = 50 # amount of color to deposit
        self.senseLength = 20
        self.senseAngle = math.pi/8
        
    def move(self):
        #self.vel += self.acc
        self.vel = (self.vel[0] + self.acc[0], self.vel[1] + self.acc[1])
        self.pos = self.pos[0] + self.vel[0]*2, self.pos[1] + self.vel[1]*2
        self.pos = int(self.pos[0]), int(self.pos[1])
        
    def sense(self, sim_trails: Image): # This part is written by ChatGPT
        # Helper: sample intensity from sim_trails at a wrapped coordinate
        def sample_at(x, y):
            x = int(x) % sim_trails.width
            y = int(y) % sim_trails.height
            color = sim_trails.get_pixel(x, y)
         
            return int(color[0])  # assuming grayscale trail
        #print(self.vel)
        x, y = self.pos
        vx, vy = self.vel
    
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
            #print("turn left")
            vx, vy = math.cos(angleL), math.sin(angleL)
        elif Rstim > Lstim and Rstim > Fstim:
            # turn right
            #print("turn right")
            vx, vy = math.cos(angleR), math.sin(angleR)
        # else: keep same direction
    
        # Slight random jitter to avoid stagnation
        vx += random.uniform(-0.05, 0.05)
        vy += random.uniform(-0.05, 0.05)
    
        # Update velocity and normalize again
        mag = math.hypot(vx, vy)
        vx /= mag
        vy /= mag
        

    
        self.vel = vx, vy
        

    
    def wrap(self,width : int, height: int):
        if self.pos[0] < 0:
            self.pos = width, self.pos[1]
        elif self.pos[0] >= width:
            self.pos = 0, self.pos[1]
        if self.pos[1] < 0:
            self.pos = self.pos[0], height
        elif self.pos[1] >= height:
            self.pos = self.pos[0], 0
    
def main():
    agents = []
    sim = SIM(513,513)
    for _ in range(10):
        agents.append(Agent(random.randint(0,512),random.randint(0,512)))
    for _ in range(10000):   
        for i in range(len(agents)):
            agents[i].sense(sim.sim_trails)
            agents[i].move()
            agents[i].wrap(512,512)
        sim.update(agents)
     
    sim.save_image("slime.png")
    sim.sim_trails.save("slime_trails.png")
    




if __name__ == "__main__":
    main()
