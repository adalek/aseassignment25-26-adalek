#!/usr/bin/env -S uv run --script
"""
test with fbo render some particles

"""

import random
import sys
import traceback
from enum import Enum

import numpy as np
import OpenGL.GL as gl
# from aiohttp.hdrs import TE
from ncca.ngl import (
    Mat4,
    ShaderLib,
    Text,
    VAOFactory,
    VAOType,
    Vec3,
    VertexData,
    logger,
    ortho,
)
from PySide6.QtCore import QEvent, QObject, Qt, QTimerEvent
from PySide6.QtGui import QKeyEvent, QMouseEvent, QSurfaceFormat, QWheelEvent
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtOpenGL import QOpenGLWindow
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import QApplication

TEXTURE_WIDTH = 1024
TEXTURE_HEIGHT = 720

# class DrawMode(Enum):
#     Pixels = 0
#     Lines = 1
    
class SlimeMoldScene(QOpenGLWidget):
    """
    The main window for the OpenGL application.
    """

    def __init__(self, parent: object = None) -> None:
        """
        Initializes the main window and sets up default scene parameters.
        """
        super().__init__()
        self.ratio = self.devicePixelRatio()
        self.window_width: int = 1024  # Window width
        self.window_height: int = 720  # Window height
        
        """slime trial decay shader parameters"""
        self.diffuse = 0.0
        self.decay = 0.1
        
        """particle parameters"""
        self.particle_numbers = 500
        self.mode = "circle"
        self.prob_len = 20
        self.noise_strength = 0.2
        self.smooth = 0.01
        self.speed = 0.3
        
        
        self.width_dist = (0, TEXTURE_WIDTH - 1)
        self.height_dist = (0, TEXTURE_HEIGHT - 1)
        self.colour_dist = (0, 255)
        
    @Slot(int)
    def update_decay(self,value):
        self.decay = value
    def initializeGL(self) -> None:
        """
        Called once when the OpenGL context is first created.
        This is the place to set up global OpenGL state, load shaders, and create geometry.
        """
        self.makeCurrent()
        
        # create screen VAO
        self.screen_vao = gl.glGenVertexArrays(1)
        
        """Particles create and particle vao binding""" 
        # create particles
        self.num_particles = self.particle_numbers
        
        # self.particles = np.random.rand(self.num_particles, 2).astype(np.float32) * 2 - 1
        # self.velocities = (np.random.rand(self.num_particles, 2).astype(np.float32) - 0.5) * 0.1
        
        # particle spawn and spawn mode: random, center,circle
        self.spawn_mode = self.mode
        self.particles = self.init_particles(self.num_particles, self.spawn_mode)
        self.heading   = self.init_heading(self.num_particles, self.spawn_mode)
        
        
        self.particle_vao = gl.glGenVertexArrays(1)
        self.particle_vbo = gl.glGenBuffers(1)
        
        
        gl.glBindVertexArray(self.particle_vao)
        gl.glBindBuffer(gl.GL_ARRAY_BUFFER, self.particle_vbo)
        gl.glBufferData(gl.GL_ARRAY_BUFFER, self.particles.nbytes, self.particles, gl.GL_DYNAMIC_DRAW)
        gl.glEnableVertexAttribArray(0)
        gl.glVertexAttribPointer(0, 2, gl.GL_FLOAT, False, 0, None)
        gl.glBindVertexArray(0)
        
        
        """Load all shaders"""
        self.load_shaders()

    
        """Create trail FBO"""
        self.create_trail_fbo()
        

        gl.glEnable(gl.GL_PROGRAM_POINT_SIZE)
        self.startTimer(16)
    
    def read_trail_to_cpu(self):
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.trail_fbo[self.trail_idx])
        gl.glReadBuffer(gl.GL_COLOR_ATTACHMENT0)
    
        data = gl.glReadPixels(
            0, 0,
            TEXTURE_WIDTH, TEXTURE_HEIGHT,
            gl.GL_RGBA,
            gl.GL_UNSIGNED_BYTE
        )
    
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)
    
        img = np.frombuffer(data, dtype=np.uint8)
        img = img.reshape((TEXTURE_HEIGHT, TEXTURE_WIDTH, 4))
    
        # only use red channel as "slime intensity"
        gray = img[:, :, 0].astype(np.float32) / 255.0
        # print("trail max:", gray.max(), "min:", gray.min(), "mean:", gray.mean())
        return gray
    
    
    
    def sample_trail_safe(self, p):
        # p in [0,1]
        if p[0] < 0 or p[0] > 1 or p[1] < 0 or p[1] > 1:
            return -1.0  # 边界 = 强烈厌恶
    
        x = int(p[0] * (TEXTURE_WIDTH - 1))
        y = int(p[1] * (TEXTURE_HEIGHT - 1))
    
        return self.trail_cpu[y, x, 0]  # 用 R 或 A
    
    def init_particles(self, n, mode="random"):
        if mode == "random":
            # random distribution
            return np.random.rand(n, 2).astype(np.float32) * 2 - 1
        if mode == "center":
            # random distribution around center
            return (np.random.randn(n, 2) * 0.05).astype(np.float32)
    
        if mode == "circle":
            # random distribution around circle
            theta = np.random.rand(n) * 2 * np.pi
            r = 0.9  # radius of circle
            x = np.cos(theta) * r
            y = np.sin(theta) * r
            return np.stack([x, y], axis=1).astype(np.float32)
    
        
    
        # default fallback
        return np.random.rand(n, 2) * 2 - 1

    def init_heading(self, n, mode="random"):
        if mode == "random":
            h = np.random.rand(n, 2).astype(np.float32) * 2 - 1
            norm = np.linalg.norm(h, axis=1, keepdims=True)
            return h / (norm + 1e-6)
    
        if mode == "center":
            # from center to edge
            dir = self.particles.copy()
            norm = np.linalg.norm(dir, axis=1, keepdims=True)
            return dir / (norm + 1e-6)
    
        if mode == "circle":
            # along tangent direction (circle)
            x, y = self.particles[:,0], self.particles[:,1]
            tangent = np.stack([-y, x], axis=1)
            norm = np.linalg.norm(tangent, axis=1, keepdims=True)
            return tangent / (norm + 1e-6)
    
        # fallback
        return self.init_heading(n, "random")
    
    
    def update_particles_slime(self, dt):
        trail = self.read_trail_to_cpu()
    
        # direction vector (unit vector)
        if not hasattr(self, "heading"):
            self.heading = np.random.rand(self.num_particles, 2).astype(np.float32) * 2 - 1
            norm = np.linalg.norm(self.heading, axis=1, keepdims=True)
            self.heading /= (norm + 1e-6)
    
        probe_len = self.prob_len
    
        px = ((self.particles[:, 0] + 1) * 0.5 * (TEXTURE_WIDTH - 1)).astype(np.int32)
        py = ((self.particles[:, 1] + 1) * 0.5 * (TEXTURE_HEIGHT - 1)).astype(np.int32)
    
        forward = self.heading
        left = np.stack([self.heading[:,1], -self.heading[:,0]], axis=1)
        right = np.stack([-self.heading[:,1], self.heading[:,0]], axis=1)
    
        p_f = np.stack([px + (forward[:,0]*probe_len).astype(np.int32),
                        py + (forward[:,1]*probe_len).astype(np.int32)], axis=1)
        p_l = np.stack([px + (left[:,0]*probe_len).astype(np.int32),
                        py + (left[:,1]*probe_len).astype(np.int32)], axis=1)
        p_r = np.stack([px + (right[:,0]*probe_len).astype(np.int32),
                        py + (right[:,1]*probe_len).astype(np.int32)], axis=1)
    
        p_f[:,0] = np.clip(p_f[:,0], 0, TEXTURE_WIDTH-1)
        p_f[:,1] = np.clip(p_f[:,1], 0, TEXTURE_HEIGHT-1)
        p_l[:,0] = np.clip(p_l[:,0], 0, TEXTURE_WIDTH-1)
        p_l[:,1] = np.clip(p_l[:,1], 0, TEXTURE_HEIGHT-1)
        p_r[:,0] = np.clip(p_r[:,0], 0, TEXTURE_WIDTH-1)
        p_r[:,1] = np.clip(p_r[:,1], 0, TEXTURE_HEIGHT-1)
    
        s_f = trail[p_f[:,1], p_f[:,0]]
        s_l = trail[p_l[:,1], p_l[:,0]]
        s_r = trail[p_r[:,1], p_r[:,0]]
    
        # target direction: strongest direction
        target = forward.copy()
        choose_left = (s_l > s_f) & (s_l > s_r)
        choose_right = (s_r > s_f) & (s_r > s_l)
        target[choose_left] = left[choose_left]
        target[choose_right] = right[choose_right]
    
        # add a "random noise" angle (to make it not straight)
        noise_strength = 0.2  # adjustable: larger value makes it more jittery
        angle = (np.random.rand(self.num_particles) - 0.5) * noise_strength
        c = np.cos(angle)
        s = np.sin(angle)
        # rotate heading by small angle
        new_heading = np.stack([self.heading[:,0]*c - self.heading[:,1]*s,
                                self.heading[:,0]*s + self.heading[:,1]*c], axis=1)
    
        # smooth turn
        smooth = self.smooth  # adjustable: larger value makes it more jittery
        self.heading = new_heading * (1.0 - smooth) + target * smooth
    
        # normalize heading
        norm = np.linalg.norm(self.heading, axis=1, keepdims=True)
        self.heading /= (norm + 1e-6)
    
        # update position
        speed = self.speed
        self.particles += self.heading * speed * dt
    
        # # clip position
        # self.particles = np.clip(self.particles, -1.0, 1.0)   
        
        # ---- boundary bounce ----
        out_left = self.particles[:,0] < -1.0
        out_right = self.particles[:,0] > 1.0
        out_down = self.particles[:,1] < -1.0
        out_up = self.particles[:,1] > 1.0
        
        
        self.heading[out_left | out_right, 0] *= -1
        self.heading[out_down | out_up, 1] *= -1
        
        
        self.particles = np.clip(self.particles, -1.0, 1.0)
    
    def load_shaders(self):
        # 3) load shaders
        ShaderLib.load_shader("ScreenTri", "shaders/ScreenTriVertex.glsl", "shaders/ScreenTriFragment.glsl")
        ShaderLib.load_shader("Particle", "shaders/ParticleVertex.glsl", "shaders/ParticleFragment.glsl")
        ShaderLib.load_shader("Decay", "shaders/ScreenTriVertex.glsl","shaders/DecayFragment.glsl")


    def create_trail_fbo(self):
        self.trail_tex = []
        self.trail_fbo = []
    
        for i in range(2):
            # 1️⃣ create texture
            tex = gl.glGenTextures(1)
            gl.glBindTexture(gl.GL_TEXTURE_2D, tex)
            gl.glTexImage2D(
                gl.GL_TEXTURE_2D,
                0,
                gl.GL_RGBA8,
                TEXTURE_WIDTH,
                TEXTURE_HEIGHT,
                0,
                gl.GL_RGBA,
                gl.GL_UNSIGNED_BYTE,
                None,
            )
    
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MIN_FILTER, gl.GL_LINEAR)
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MAG_FILTER, gl.GL_LINEAR)
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_S, gl.GL_CLAMP_TO_EDGE)
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_T, gl.GL_CLAMP_TO_EDGE)
    
            # 2️⃣ create framebuffer
            fbo = gl.glGenFramebuffers(1)
            gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, fbo)
    
            # 3️⃣ attach texture
            gl.glFramebufferTexture2D(
                gl.GL_FRAMEBUFFER,
                gl.GL_COLOR_ATTACHMENT0,
                gl.GL_TEXTURE_2D,
                tex,
                0,
            )
    
            # 4️⃣ check completeness
            status = gl.glCheckFramebufferStatus(gl.GL_FRAMEBUFFER)
            if status != gl.GL_FRAMEBUFFER_COMPLETE:
                raise RuntimeError(f"FBO incomplete: {status}")
    
            # 5️⃣ clear once
            gl.glViewport(0, 0, TEXTURE_WIDTH, TEXTURE_HEIGHT)
            gl.glClearColor(0.0, 0.0, 0.0, 1.0)
            gl.glClear(gl.GL_COLOR_BUFFER_BIT)
    
            # store
            self.trail_tex.append(tex)
            self.trail_fbo.append(fbo)
    
        # current trail index
        self.trail_idx = 0
    
        # unbind
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)
    
    def pass_decay(self, src, dst):
        ShaderLib.use("Decay")
        self.diffuse = max(0.0, self.diffuse - 0.0001)
        
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.trail_fbo[dst])
        gl.glViewport(0, 0, TEXTURE_WIDTH, TEXTURE_HEIGHT)
        
        
        gl.glActiveTexture(gl.GL_TEXTURE0)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.trail_tex[src])
        ShaderLib.set_uniform("u_trail", 0)
        ShaderLib.set_uniform("u_decay", self.decay)
        ShaderLib.set_uniform("u_diffuse", self.diffuse)

        
        
        gl.glBindVertexArray(self.screen_vao)
        gl.glDrawArrays(gl.GL_TRIANGLES, 0, 3)

    def pass_particle(self, src, dst):
        ShaderLib.use("Particle")
        
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.trail_fbo[dst])
        gl.glEnable(gl.GL_BLEND)
        gl.glBlendFunc(gl.GL_ONE, gl.GL_ONE)   # additive
        # gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)
        
        gl.glBindVertexArray(self.particle_vao)
        gl.glDrawArrays(gl.GL_POINTS, 0, self.num_particles)
        
        gl.glDisable(gl.GL_BLEND)
    


    


    def paintGL(self) -> None:
        """
        Called every time the window needs to be redrawn.
        This is the main rendering loop where all drawing commands are issued.
        """
        self.makeCurrent()
        # Set the viewport to cover the entire window
        gl.glViewport(0, 0, self.window_width, self.window_height)
        # gl.glClearColor(0.1, 0.1, 0.1, 1.0)
        # # Clear the color and depth buffers from the previous frame
        # gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)
        
        ShaderLib.use("ScreenTri")
        gl.glBindVertexArray(self.screen_vao)
        gl.glActiveTexture(gl.GL_TEXTURE0)
        # gl.glBindTexture(gl.GL_TEXTURE_2D, self.trail_tex)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.trail_tex[self.trail_idx])
        
        
        gl.glDrawArrays(gl.GL_TRIANGLES, 0, 3)
        gl.glBindVertexArray(0)

    def timerEvent(self, event: QTimerEvent) -> None:
        """
        This event is called at a regular interval (set by startTimer).
        It's used to update the animation of the scene.

        Here, it updates the positions of the points and makes them bounce
        off the edges of the simulation area.

        Args:
            event: The QTimerEvent object, not used in this method but required by the API.


        """
        
        self.makeCurrent()
        
        dt = 1.0 / 60.0 # or use real time
        
        
        
        # update particles
        self.update_particles_slime(dt)
        gl.glBindBuffer(gl.GL_ARRAY_BUFFER, self.particle_vbo)
        gl.glBufferSubData(gl.GL_ARRAY_BUFFER, 0, self.particles.nbytes, self.particles)
        
        src = self.trail_idx
        dst = 1 - self.trail_idx
        
        self.pass_decay(src, dst)
        self.pass_particle(src, dst)
            
        
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)
        
        self.trail_idx = dst
        self.update()

        
        

    def resizeGL(self, w: int, h: int) -> None:
        """
        Called whenever the window is resized.
        It's crucial to update the viewport and projection matrix here.

        Args:
            w: The new width of the window.
            h: The new height of the window.
        """
        # Update the stored width and height, considering high-DPI displays
        self.window_width = int(w * self.ratio)
        self.window_height = int(h * self.ratio)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Escape:
            QApplication.exit(0)

        elif key == Qt.Key_P:
            self.draw_mode = DrawMode.Pixels
        elif key == Qt.Key_L:
            self.draw_mode = DrawMode.Lines
        elif key == Qt.Key_Space:
            self.clear_buffer()
            self.update_texture_buffer()
            self.update()
        elif key == Qt.Key_F:
            self.showFullScreen()
        elif key == Qt.Key_N:
            self.showNormal()
        elif key == Qt.Key_A:
            self.animate = not self.animate
        else:
            super().keyPressEvent(event)
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """
        Handles mouse movement events for camera control.

        Args:
            event: The QMouseEvent object containing the new mouse position.
        """
        # Rotate the scene if the left mouse button is pressed
        if event.buttons() == Qt.LeftButton:
            self.update()
        # Translate (pan) the scene if the right mouse button is pressed
        elif event.buttons() == Qt.RightButton:
            self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """
        Handles mouse button press events to initiate rotation or translation.

        Args:
            event: The QMouseEvent object.
        """
        event.position()
        # Left button initiates rotation

    def wheelEvent(self, event: QWheelEvent) -> None:
        """
        Handles mouse wheel events for zooming.

        Args:
            event: The QWheelEvent object.
        """
        num_pixels = event.angleDelta()
        # Zoom in or out by adjusting the Z position of the model
        if num_pixels.x() > 0:
            self.zoom += 0.01
        elif num_pixels.x() < 0:
            self.zoom -= 0.01
        self.zoom = max(0.05, min(10.0, self.zoom))
        self.update()









class FboScene(QOpenGLWidget):
    """
    The main window for the OpenGL application.

    Inherits from QOpenGLWindow to provide a canvas for OpenGL rendering within a PySide6 GUI.
    It handles user input (mouse, keyboard) for camera control and manages the OpenGL context.
    """

    def __init__(self, parent: object = None) -> None:
        """
        Initializes the main window and sets up default scene parameters.
        """
        super().__init__()
        self.ratio = self.devicePixelRatio()
        # A constant vector to simulate wind, pushing all particles.
        # --- Window and UI Attributes ---
        self.window_width: int = 1024  # Window width
        self.window_height: int = 720  # Window height
        # self.setTitle("ScreenTri")
        self.diffuse = 0.06
        self.decay = 0.95
        # self.vao = None

        # self.texture_id = None
        # # use an RGBA uint8 buffer for easy uploading
        # self.buffer = np.zeros((TEXTURE_HEIGHT, TEXTURE_WIDTH, 4), dtype=np.uint8)
        # self.draw_mode = DrawMode.Pixels
        # self.animate = True
        # self.rng = np.random.default_rng()
        self.width_dist = (0, TEXTURE_WIDTH - 1)
        self.height_dist = (0, TEXTURE_HEIGHT - 1)
        self.colour_dist = (0, 255)
    
    @Slot(int)
    def update_decay(self,value):
        self.decay = value
        
    def initializeGL(self) -> None:
        """
        Called once when the OpenGL context is first created.
        This is the place to set up global OpenGL state, load shaders, and create geometry.
        """
        self.makeCurrent()
        
        # 1) create screen VAO
        self.screen_vao = gl.glGenVertexArrays(1)
         
        # 2) create particles
        self.num_particles = 200
       
        self.particles = np.random.rand(self.num_particles, 2).astype(np.float32) * 2 - 1
        self.velocities = (np.random.rand(self.num_particles, 2).astype(np.float32) - 0.5) * 0.1
        self.particle_vao = gl.glGenVertexArrays(1)
        self.particle_vbo = gl.glGenBuffers(1)
        
        
        gl.glBindVertexArray(self.particle_vao)
        gl.glBindBuffer(gl.GL_ARRAY_BUFFER, self.particle_vbo)
        gl.glBufferData(gl.GL_ARRAY_BUFFER, self.particles.nbytes, self.particles, gl.GL_DYNAMIC_DRAW)
        gl.glEnableVertexAttribArray(0)
        gl.glVertexAttribPointer(0, 2, gl.GL_FLOAT, False, 0, None)
        gl.glBindVertexArray(0)
        
        
       
       
        self.load_shaders()
        
        # 4) create trail FBO (VERY IMPORTANT)
        self.create_trail_fbo()
        
        
        # 5) enable point size
        gl.glEnable(gl.GL_PROGRAM_POINT_SIZE)
        self.startTimer(16)
    
    def update_particles(self, dt):
        self.particles += self.velocities * dt
 
        # 反弹边界（让它别飞出屏幕）
        self.particles = np.clip(self.particles, -1.0, 1.0)
        
    def load_shaders(self):
        # 3) load shaders
        ShaderLib.load_shader("ScreenTri", "shaders/ScreenTriVertex.glsl", "shaders/ScreenTriFragment.glsl")
        ShaderLib.load_shader("Particle", "shaders/ParticleVertex.glsl", "shaders/ParticleFragment.glsl")
        ShaderLib.load_shader("Decay", "shaders/ScreenTriVertex.glsl","shaders/DecayFragment.glsl")


    def create_trail_fbo(self):
        self.trail_tex = []
        self.trail_fbo = []
    
        for i in range(2):
            # 1️⃣ create texture
            tex = gl.glGenTextures(1)
            gl.glBindTexture(gl.GL_TEXTURE_2D, tex)
            gl.glTexImage2D(
                gl.GL_TEXTURE_2D,
                0,
                gl.GL_RGBA8,
                TEXTURE_WIDTH,
                TEXTURE_HEIGHT,
                0,
                gl.GL_RGBA,
                gl.GL_UNSIGNED_BYTE,
                None,
            )
    
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MIN_FILTER, gl.GL_LINEAR)
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MAG_FILTER, gl.GL_LINEAR)
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_S, gl.GL_CLAMP_TO_EDGE)
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_T, gl.GL_CLAMP_TO_EDGE)
    
            # 2️⃣ create framebuffer
            fbo = gl.glGenFramebuffers(1)
            gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, fbo)
    
            # 3️⃣ attach texture
            gl.glFramebufferTexture2D(
                gl.GL_FRAMEBUFFER,
                gl.GL_COLOR_ATTACHMENT0,
                gl.GL_TEXTURE_2D,
                tex,
                0,
            )
    
            # 4️⃣ check completeness
            status = gl.glCheckFramebufferStatus(gl.GL_FRAMEBUFFER)
            if status != gl.GL_FRAMEBUFFER_COMPLETE:
                raise RuntimeError(f"FBO incomplete: {status}")
    
            # 5️⃣ clear once
            gl.glViewport(0, 0, TEXTURE_WIDTH, TEXTURE_HEIGHT)
            gl.glClearColor(0.0, 0.0, 0.0, 1.0)
            gl.glClear(gl.GL_COLOR_BUFFER_BIT)
    
            # store
            self.trail_tex.append(tex)
            self.trail_fbo.append(fbo)
    
        # current trail index
        self.trail_idx = 0
    
        # unbind
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)
    
    def pass_decay(self, src, dst):
        ShaderLib.use("Decay")
        self.diffuse = max(0.0, self.diffuse - 0.0001)
        
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.trail_fbo[dst])
        gl.glViewport(0, 0, TEXTURE_WIDTH, TEXTURE_HEIGHT)
        
        
        gl.glActiveTexture(gl.GL_TEXTURE0)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.trail_tex[src])
        ShaderLib.set_uniform("u_trail", 0)
        ShaderLib.set_uniform("u_decay", self.decay)
        ShaderLib.set_uniform("u_diffuse", self.diffuse)

        
        
        gl.glBindVertexArray(self.screen_vao)
        gl.glDrawArrays(gl.GL_TRIANGLES, 0, 3)

    def pass_particle(self, src, dst):
        ShaderLib.use("Particle")
        
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.trail_fbo[dst])
        gl.glEnable(gl.GL_BLEND)
        # gl.glBlendFunc(gl.GL_ONE, gl.GL_ONE)   # additive
        gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)
        
        gl.glBindVertexArray(self.particle_vao)
        gl.glDrawArrays(gl.GL_POINTS, 0, self.num_particles)
        
        gl.glDisable(gl.GL_BLEND)
   


  


    def paintGL(self) -> None:
        """
        Called every time the window needs to be redrawn.
        This is the main rendering loop where all drawing commands are issued.
        """
        self.makeCurrent()
        # Set the viewport to cover the entire window
        gl.glViewport(0, 0, self.window_width, self.window_height)
        # gl.glClearColor(0.1, 0.1, 0.1, 1.0)
        # # Clear the color and depth buffers from the previous frame
        # gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)
        
        ShaderLib.use("ScreenTri")
        gl.glBindVertexArray(self.screen_vao)
        gl.glActiveTexture(gl.GL_TEXTURE0)
        # gl.glBindTexture(gl.GL_TEXTURE_2D, self.trail_tex)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.trail_tex[self.trail_idx])
        
       
        gl.glDrawArrays(gl.GL_TRIANGLES, 0, 3)
        gl.glBindVertexArray(0)

    def timerEvent(self, event: QTimerEvent) -> None:
        """
        This event is called at a regular interval (set by startTimer).
        It's used to update the animation of the scene.

        Here, it updates the positions of the points and makes them bounce
        off the edges of the simulation area.

        Args:
            event: The QTimerEvent object, not used in this method but required by the API.


        """
      
        self.makeCurrent()
        
        dt = 1.0 / 60.0 # 或者用真实时间
        
        
        # 0) 更新粒子位置
        self.update_particles(dt)
        gl.glBindBuffer(gl.GL_ARRAY_BUFFER, self.particle_vbo)
        gl.glBufferSubData(gl.GL_ARRAY_BUFFER, 0, self.particles.nbytes, self.particles)
        
        src = self.trail_idx
        dst = 1 - self.trail_idx
        
        self.pass_decay(src, dst)
        self.pass_particle(src, dst)
           
        
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)
        
        self.trail_idx = dst
        self.update()

       
       

    def resizeGL(self, w: int, h: int) -> None:
        """
        Called whenever the window is resized.
        It's crucial to update the viewport and projection matrix here.

        Args:
            w: The new width of the window.
            h: The new height of the window.
        """
        # Update the stored width and height, considering high-DPI displays
        self.window_width = int(w * self.ratio)
        self.window_height = int(h * self.ratio)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Escape:
            QApplication.exit(0)

        elif key == Qt.Key_P:
            self.draw_mode = DrawMode.Pixels
        elif key == Qt.Key_L:
            self.draw_mode = DrawMode.Lines
        elif key == Qt.Key_Space:
            self.clear_buffer()
            self.update_texture_buffer()
            self.update()
        elif key == Qt.Key_F:
            self.showFullScreen()
        elif key == Qt.Key_N:
            self.showNormal()
        elif key == Qt.Key_A:
            self.animate = not self.animate
        else:
            super().keyPressEvent(event)
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """
        Handles mouse movement events for camera control.

        Args:
            event: The QMouseEvent object containing the new mouse position.
        """
        # Rotate the scene if the left mouse button is pressed
        if event.buttons() == Qt.LeftButton:
            self.update()
        # Translate (pan) the scene if the right mouse button is pressed
        elif event.buttons() == Qt.RightButton:
            self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """
        Handles mouse button press events to initiate rotation or translation.

        Args:
            event: The QMouseEvent object.
        """
        event.position()
        # Left button initiates rotation

    def wheelEvent(self, event: QWheelEvent) -> None:
        """
        Handles mouse wheel events for zooming.

        Args:
            event: The QWheelEvent object.
        """
        num_pixels = event.angleDelta()
        # Zoom in or out by adjusting the Z position of the model
        if num_pixels.x() > 0:
            self.zoom += 0.01
        elif num_pixels.x() < 0:
            self.zoom -= 0.01
        self.zoom = max(0.05, min(10.0, self.zoom))
        self.update()


