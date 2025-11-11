# A Simple Slime Mold Sim
![slime trails](./slime_trails.png)

## What I have done

I create a simple slime mold simulation according to DLA example in class by copying the Image class from the Lab project.

There are two Classes: 
- Agent
- SIM

Each Agent can sense, move, and wrap when hitting the boundary. \
SIM will create and save Image, and it can also loop all the agents to update the images.

Currently, Agent have random starting position and direction. When they sense the trail, they will snap the velocity to that direction. Although I wrote acceleration but I haven't implemented it yet.
## What troubles me most
### Value types and range
Position needs to be integer, while the calculation of velocity and direction done with float. I have to manually try different values to make the output image looks fine.
### Tuple or Vec2?
I simple use tuple for these Vec2 values, but then I find it not convienent to do math with them, and very hard to debug.
```
 self.pos = x,y
 self.vel = random.uniform(-1,1), random.uniform(-1,1)
```
### Maximum & Boundary
what happens when the slime hits the boundary\
what happens when the sensor hits the boundary\
what happens when the trail deposition reach maximum 255

## Some questions
- When do I need to create a new class to do things? \
Like particles system, it is obvious that a emitter will help a lot with the initialization. I tried not to ask AI for help this time so I hesitated for a while when I write those function passing values between SIM and Agent.

<br>
- Image sequence visualization tools on Windows？


