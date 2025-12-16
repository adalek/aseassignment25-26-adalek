#!/usr/bin/env -S uv run --script


import sys

import OpenGL.GL as gl
from ncca.ngl import Primitives, Prims, ShaderLib, Transform, Vec3, look_at, perspective,Mat4, ortho, VAOFactory, VAOType, VertexData
from PySide6.QtCore import Qt
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtOpenGL import QOpenGLWindow
from PySide6.QtWidgets import QApplication

from simpleslime import Population

SIM_WIDTH = 200
SIM_HEIGHT = 200

class MainWindow(QOpenGLWindow):
    def __init__(self):
        super().__init__()
        self.setTitle("Slime Project Demo")
        self.project: Mat4 = ortho(-SIM_WIDTH / 2, SIM_WIDTH / 2, -SIM_HEIGHT / 2, SIM_HEIGHT / 2, 0, 100 )
        self.ratio = self.devicePixelRatio()
        self.window_width: int = 1024  # Window width
        self.window_height: int = 720  # Window height

    def initializeGL(self):
        self.makeCurrent()  # Make the OpenGL context current in this thread
        
        self.population = Population(SIM_WIDTH, SIM_HEIGHT, 10)

        gl.glClearColor(0.4, 0.4, 0.4, 1.0)
        
        self.vao = VAOFactory.create_vao(VAOType.MULTI_BUFFER, gl.GL_POINTS)
        with self.vao as vao:
            # setup the points data
            data = VertexData(data=self.population.positions.flatten(), size=self.population.positions.nbytes)
            vao.set_data(data, index=0)  # index 0 is positions
            vao.set_vertex_attribute_pointer(0, 2, gl.GL_FLOAT, 0, 0)  # vec2
           
            vao.set_num_indices(len(self.population.positions))
            
        ShaderLib.load_shader("Pass", "shaders/Vertex.glsl", "shaders/Fragment.glsl")
        ShaderLib.use("Pass")
        ShaderLib.set_uniform("projection_matrix", self.project)

        
        self.startTimer(16)
        gl.glEnable(gl.GL_DEPTH_TEST)
        gl.glEnable(gl.GL_MULTISAMPLE)

    def resizeGL(self, w: int, h: int):
        print(f"Resize {w} {h}")
        self.window_width = int(w * self.ratio)
        self.window_height = int(h * self.ratio)
        aspect = self.window_width / self.window_height
      
        world_h = SIM_HEIGHT
        world_w = world_h * aspect
      
        self.project = ortho(
            -world_w / 2, world_w / 2,
            -world_h / 2, world_h / 2,
            0, 100
        )
        ShaderLib.use("Pass")
        ShaderLib.set_uniform("projection_matrix", self.project)


    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Escape:
            self.close()
        elif key == Qt.Key_W:
            gl.glPolygonMode(gl.GL_FRONT_AND_BACK, gl.GL_LINE)
        elif key == Qt.Key_S:
            gl.glPolygonMode(gl.GL_FRONT_AND_BACK, gl.GL_FILL)

        self.update()

    def paintGL(self):
        self.makeCurrent()

        gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)
        gl.glViewport(0, 0, self.window_width, self.window_height)
        gl.glPointSize(10)
        ShaderLib.use("Pass")
    
        with self.vao as vao:
            data = VertexData(data=self.population.positions.flatten(), size=self.population.positions.nbytes)
            vao.set_data(data, index=0)
            vao.set_vertex_attribute_pointer(0, 2, gl.GL_FLOAT, 0, 0)  # vec2

            vao.set_num_indices(len(self.population.positions))
            vao.draw()
      
        
       

    def timerEvent(self, event):
        self.population.update(1)
        self.update()


if __name__ == "__main__":
    app = QApplication()
    format = QSurfaceFormat()
    format.setMajorVersion(4)
    format.setMinorVersion(6)
    format.setProfile(QSurfaceFormat.CoreProfile)
    QSurfaceFormat.setDefaultFormat(format)
    print(f"{format.profile()} OpenGL {format.majorVersion()} {format.minorVersion()}")

    win = MainWindow()

    win.resize(1024, 720)
    win.show()
    sys.exit(app.exec())