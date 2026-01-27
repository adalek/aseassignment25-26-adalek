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
from PySide6.QtOpenGL import QOpenGLWindow
from PySide6.QtWidgets import QApplication

TEXTURE_WIDTH = 1024
TEXTURE_HEIGHT = 720

class DrawMode(Enum):
    Pixels = 0
    Lines = 1

class MainWindow(QOpenGLWindow):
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
        self.setTitle("SlimeMold")
        
        #trial decay shader parameters
        self.diffuse = 0.2
        self.decay = 0.995
           
       
        self.width_dist = (0, TEXTURE_WIDTH - 1)
        self.height_dist = (0, TEXTURE_HEIGHT - 1)
        self.colour_dist = (0, 255)

    def initializeGL(self) -> None:
        """
        Called once when the OpenGL context is first created.
        This is the place to set up global OpenGL state, load shaders, and create geometry.
        """
        self.makeCurrent()
        
        # 1) create screen VAO
        self.screen_vao = gl.glGenVertexArrays(1)
         
        # 2) create particles
        self.num_particles = 500
       

        # # 粒子位置：normalized [0,1]
        # self.positions = np.random.rand(self.num_particles, 2).astype(np.float32)
        
        
        # # 粒子朝向（角度，弧度）
        # self.angles = np.random.rand(self.num_particles).astype(np.float32) * 2.0 * np.pi
        
        # # slime parameters
        # self.speed = 0.25
        # self.turn_speed = 3.0
        # self.sense_dist = 0.04
        # self.sense_angle = np.pi / 6
        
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
    
        # 只取 alpha 通道作为“粘液强度”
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
    


    def update_particles_slime_new(self, dt):
        H, W = TEXTURE_HEIGHT, TEXTURE_WIDTH
    
        for i in range(self.num_particles):
            pos = self.positions[i]
            ang = self.angles[i]
    
            # --- direction vectors ---
            forward = np.array([np.cos(ang), np.sin(ang)])
            left    = np.array([np.cos(ang + self.sense_angle),
                                np.sin(ang + self.sense_angle)])
            right   = np.array([np.cos(ang - self.sense_angle),
                                np.sin(ang - self.sense_angle)])
    
            # --- probe positions ---
            pf = pos + forward * self.sense_dist
            pl = pos + left    * self.sense_dist
            pr = pos + right   * self.sense_dist
    
            # --- sample trail with boundary bias ---
            sf = self.sample_trail_safe(pf)
            sl = self.sample_trail_safe(pl)
            sr = self.sample_trail_safe(pr)
    
            # --- decision ---
            if sf > sl and sf > sr:
                d_ang = 0.0
            elif sl > sr:
                d_ang = +self.turn_speed
            else:
                d_ang = -self.turn_speed
    
            # --- noise (VERY IMPORTANT) ---
            d_ang += np.random.uniform(-0.2, 0.2)
    
            # --- smooth turning ---
            self.angles[i] += d_ang * dt
    
            # --- move ---
            vel = np.array([np.cos(self.angles[i]),
                            np.sin(self.angles[i])]) * self.speed
    
            pos += vel * dt
    
            # --- soft boundary avoidance ---
            margin = 0.02
            for axis in [0, 1]:
                if pos[axis] < margin:
                    self.angles[i] += 0.5 * dt
                elif pos[axis] > 1.0 - margin:
                    self.angles[i] -= 0.5 * dt
    
            # --- wrap or clamp ---
            pos[:] = np.clip(pos, 0.0, 1.0)
    
            self.positions[i] = pos
    
    def update_particles_slime(self, dt):
        trail = self.read_trail_to_cpu()
    
        # direction vector (unit vector)
        if not hasattr(self, "heading"):
            self.heading = np.random.rand(self.num_particles, 2).astype(np.float32) * 2 - 1
            norm = np.linalg.norm(self.heading, axis=1, keepdims=True)
            self.heading /= (norm + 1e-6)
    
        probe_len = 20
    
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
        smooth = 0.01  # adjustable: larger value makes it more jittery
        self.heading = new_heading * (1.0 - smooth) + target * smooth
    
        # normalize heading
        norm = np.linalg.norm(self.heading, axis=1, keepdims=True)
        self.heading /= (norm + 1e-6)
    
        # update position
        speed = 0.3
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


class DebugApplication(QApplication):
    """
    A custom QApplication subclass for improved debugging.

    By default, Qt's event loop can suppress exceptions that occur within event handlers
    (like paintGL or mouseMoveEvent), making it very difficult to debug as the application
    may simply crash or freeze without any error message. This class overrides the `notify`
    method to catch these exceptions, print a full traceback to the console, and then
    re-raise the exception to halt the program, making the error immediately visible.
    """

    def __init__(self, argv: list[str]) -> None:
        super().__init__(argv)
        logger.info("Running in full debug mode")

    def notify(self, receiver: QObject, event: QEvent) -> bool:
        """
        Overrides the central event handler to catch and report exceptions.
        """
        try:
            # Attempt to process the event as usual
            return super().notify(receiver, event)
        except Exception:
            # If an exception occurs, print the full traceback
            traceback.print_exc()
            # Re-raise the exception to stop the application
            raise


if __name__ == "__main__":
    # --- Application Entry Point ---

    # Create a QSurfaceFormat object to request a specific OpenGL context
    format: QSurfaceFormat = QSurfaceFormat()
    # Request 4x multisampling for anti-aliasing
    format.setSamples(4)
    # Request OpenGL version 4.1 as this is the highest supported on macOS
    format.setMajorVersion(4)
    format.setMinorVersion(1)
    # Request a Core Profile context, which removes deprecated, fixed-function pipeline features
    format.setProfile(QSurfaceFormat.CoreProfile)
    # Request a 24-bit depth buffer for proper 3D sorting
    format.setDepthBufferSize(24)
    # Set default format for all new OpenGL contexts
    QSurfaceFormat.setDefaultFormat(format)

    # Apply this format to all new OpenGL contexts
    QSurfaceFormat.setDefaultFormat(format)

    # Check for a "--debug" command-line argument to run the DebugApplication
    if len(sys.argv) > 1 and "--debug" in sys.argv:
        app = DebugApplication(sys.argv)
    else:
        app = QApplication(sys.argv)

    # Create the main window
    window = MainWindow()
    # Set the initial window size
    window.resize(1024, 720)
    # Show the window
    window.show()
    # Start the application's event loop
    sys.exit(app.exec())