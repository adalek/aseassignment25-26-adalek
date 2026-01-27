# A Simple Slime Mold Sim
![slime trails](./slime_trails.png)


# Demo Video
[Demo Video](https://youtu.be/avj0BHz2Csc)

# Final Update
The final result of this project has two working files, because I didn't manage to transfer the FBO shader pass effect from mainwindow to mainwidget, probably has something to do with texture size and window size:

The parameters are the same in the two files, the widget.py just turns them into GUIs. 
- SlimeFinal.py
- widget.py (decay diffusion not working)


## Keyboard Controls (SlimeFinal.py)

This project supports real-time interaction via keyboard input.  
All parameters can be adjusted during runtime to explore different slime mold behaviors.

---

### 🧭 Simulation Modes

Switch between different particle initialization modes.  
Changing mode will reset all particles.

| Key | Mode |
|----|----|
| **A** | Circle mode |
| **S** | Center mode |
| **D** | Random mode |

---

### 🐜 Particle Parameters

Adjust particle-related properties.  
All changes will reset the simulation.

| Key | Action |
|----|----|
| **Z** | Decrease particle count |
| **X** | Increase particle count |

| Key | Parameter |
|----|----|
| **T / G** | Decrease / Increase probe length |
| **Y / H** | Decrease / Increase noise strength |
| **U / J** | Decrease / Increase smoothing |

---

### 🏃 Movement & Trail Parameters

Control particle motion and trail accumulation behavior.

| Key | Parameter |
|----|----|
| **Q / E** | Decrease / Increase particle speed |
| **I / K** | Increase / Decrease trail decay |
| **O / L** | Increase / Decrease trail diffuse |

---

### 🔄 System Controls

General simulation controls.

| Key | Action |
|----|----|
| **R** | Reset particles and clear trail |
| **Space** | Clear trail buffer |
| **Esc** | Exit application |

---

### ℹ️ Notes

- *Reset* means all particles are re-initialized.

- Parameters are internally clamped to avoid unstable behavior.

# Project Technical Overview

This project implements a real-time slime mold / agent-based simulation using Python, OpenGL, and Qt.

Each particle (agent) has a position and a direction. At every frame, particles sense the environment by sampling a trail texture in three directions (forward, left, and right). Based on the strongest sampled value, the particle slightly adjusts its heading and moves forward. This creates collective, emergent patterns similar to slime mold behavior.

The trail is stored in a ping-pong Framebuffer Object (FBO) on the GPU. One texture is used to read the previous frame, while the other is written to in the current frame. A decay shader gradually fades the trail over time, simulating diffusion and evaporation.

Particles are updated on the CPU, while rendering and trail accumulation are handled on the GPU using OpenGL shaders. A Qt-based UI allows real-time control of parameters such as decay, speed, sensing distance, and spawn mode.

# Use of AI Statement

ChatGPT was used as a support tool to help with understanding technical concepts, debugging code, and improving clarity in explanations. All implementation decisions and final code were written and tested by the author.

# Documentation
## First Step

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