# Jessica (Xuwen) Dong   s5803453@bournemouth.ac.uk

## Project Idea: Slime Mold Simulation?
### Inspiration

I am always intersted in artificial life simulations and generative art. I have done before [a simple fish boid simulation in Unity](https://www.bilibili.com/video/BV1fpQcYqEyj/?share_source=copy_web&vd_source=3a85260ceaad8b2df8ec669e0e563823&t=37) after watching with the help of a bunch of tutorials and chat-GPT. But that project still have lots of unfinished problems such as collision detection, or further improvements of large scale simulations with compute shaders.

While thinking about continuing my previous boid flocking project, I saw a very cool effect called the "Mimic Effect", whcih is a multi-tentacle creature motion. There are several tutorial about recreating this procedual animation in Blender or Maya with nodes and it is indeed very cool but I didn't fisnishing watching those because it suddenly reminded me of the [slime mold](https://en.wikipedia.org/wiki/Slime_mold) behavior.

Then I continued researching the slime mold simulation and found [a famous paper on slime mold pattern by Jeff Jones](https://uwe-repository.worktribe.com/output/980579) and some implications based on that paper. I haven't read the full paper yet but I think it is possible for me to implement itin my project.


### Reference example - unity project:
https://github.com/SebLague/Slime-Simulation?tab=readme-ov-file
![Simulation Screenshot](https://raw.githubusercontent.com/SebLague/Images/master/Slime%202.PNG)


## My Goals

- Understand GPU computing
- Visualize the simulation
- Simple GUI and useful parameters
    - some new rules to explore interesting patterns

extra: in 3d space?

## What I am going to use
try to start use the Image class we create to do basic simulation
<!--TBH, I don't really know so I asked AI and it gives followings:
| Goal                          | Recommended Stack                  |
| ----------------------------- | ---------------------------------- |
| Algorithm research            | **Numba + Matplotlib**             |
| Real-time art / visual effect | **Taichi (GPU backend + GUI)**     |
| Game-like visuals             | **moderngl + GLSL Compute Shader** |
| Quick prototyping             | **CuPy + Matplotlib**              |-->



## Initial problem statement

How to simulate slime mold behavior and create interesting patterns?
- what define each agent behaviors?
- what extra forces can make the pattern more interesting?
- how to wrap those behaviors into class and functions?
- Optimization of the simulation?
- how to visualize?

## Initial Design
![flow chart](./Images/Flowchart.jpg)

classes. algorithms, 3rd party libraries stc.
## Simple Slime Mold Simulation
[SimpleSlimeProject](./SimpleSlimeProject/README.md)

## References
https://cargocollective.com/sagejenson/physarum

https://ch3.gr/info/

https://youtu.be/X-iSQQgOd1A?si=ioyC6xSqsWngFrYc

https://youtu.be/1JSX4VcgrIM?si=5kDr8dg9kKIdhPKI

https://youtu.be/VyXxSNcgDtg?si=ttcLKV842eV3JeU8

https://youtu.be/qryINYcgO1s?si=5Q9zmunL9AosS6GS

<!--## Some Github Markdown things

Lists

1. item
2. item
    1. sub item
    2. sub item

A table is done in ascii

| thing | Value 1 | value 2 |
|--|--|--|
|a|b|c|

code uses ``` to escape code blocks

```python
def function() :
return "function"
```

images use ![](path to image)
urls use [link text](https://google.com)

```mermaid
class Hello{
+ bool true
}
```-->
