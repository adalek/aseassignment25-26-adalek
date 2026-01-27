# A Simple Slime Mold Sim
![slime trails](./slime_trails.png)

## What I have done

I create a simple slime mold simulation according to DLA example in class by copying the Image class from the Lab project.

Each Agent can sense, move, and wrap when hitting the boundary. \
SIM will create and save Image, and it can also loop all the agents to update the images.

Currently, Agent have random starting position and direction. When they sense the trail, they will snap the velocity to that direction. Although I wrote acceleration but I haven't implemented it yet.

## 11/15 update
There are Three Classes: 
- Agent
- Population
- SIM
### done:
- imported Vec2 class to replace tuple
- use Numpy array to store trails

### thoughts:
The numpy array of trails is , but the deposition value can not increate infinitely, will it start to fade after a while? Then I may store it as 
((width, height,2),[deposition,time])

Now Population store the trail array and SIM is only for render the image, maybe it should be called Canvas or Render instead of SIM. The Size of the Render image does not have to be the same as the population size. May be the population takes a large space but we can choose to render a part of it.

Trails will decay and defuse over time so they should have a independent class?

## 12/16 update
population positions array -> VBO -> VAO ->Vertex Shader Orthographic Projection -> Viewport transform glWindow

The next step is to draw the trials, the trails also has decay and more behavior over time which should be done in framebuffer.

multiple draw passes

# Final Update
The final result of this project is two files (Because I didn't manage to transfer the FBO shader pass effect from mainwindow to mainwidget, probaly has something to do with texture size and window size):

The parameters are the same in the two files, the widget.py just turns them into GUIs
- SlimeFinal.py
- widget.py
