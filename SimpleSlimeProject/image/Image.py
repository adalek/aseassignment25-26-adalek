from dataclasses import dataclass
from typing import Tuple,Union

import numpy as np
from PIL import Image as PILImage

import math
@dataclass
class rgba:
    r: int = 0
    g: int = 0
    b: int = 0
    a: int = 255

    def as_tuple(self) -> tuple[int, int, int, int]:
        """get the rgba as tuple for easy test"""
        return (self.r, self.g, self.b, self.a)

    def __post_init__(self):
        for component in ("r", "g", "b", "a"):
            value = getattr(self, component)
            if not isinstance(value, int) or not (0 <= value <= 255):
                raise ValueError(f"RGBA component {component} must be and int 0 - 255")

#this is a custom exception
class ImageAccessError(Exception) :
    """This exception is throen away trying to change size of image"""
    pass

class Image:
    def __init__(self, width: int, height: int, fill_color : Union[rgba,tuple,None] = None) -> None:
        self._width = width
        self._height = height
        if fill_color is None:
            fill = rgba(255,255,255)
        elif isinstance(fill_color, tuple) :
            if len(fill_color) == 3:
                fill = rgba(r=fill_color[0],g=fill_color[1], b=fill_color[2],a=255)
            elif len(fill_color) == 4:
                fill = rgba(r=fill_color[0],g=fill_color[1], b=fill_color[2],a=fill_color[3])
            else:
                raise ValueError("fill color not correct size")
        elif isinstance(fill_color, rgba):
            fill = fill_color
        else:
            raise ValueError("wrong type")
        self._rgba_data = np.full((self._height,self._width,4), fill.as_tuple(), dtype=np.uint8)

    @property
    def width(self) -> int:
        return self._width
        
    @width.setter
    def width(self,value) -> None:
        raise ImageAccessError("Trying to set read-only property width")
        
    @property
    def height(self) -> int:
        return self._height
        
    @height.setter
    def height(self,value) -> None:
        raise ImageAccessError("Trying to set read-only property height")
        
    def save(self,name : str) :
        img = PILImage.fromarray(self._rgba_data)
        img.save(name)
        
        
    def get_pixel(self,x:int,y:int) -> Tuple[int,int,int,int] :
        """
        get the pixel at x,y and return as tuple
        
        Args:
            x (int) : x cord of the pixel
            y (int) : y cord of the pixel
            
        Returns current r,g,b,a of the pixel if range valid
        """
        if 0<= x < self.width and 0<= y < self.height :
            return self._rgba_data[y,x]
        else :
            raise IndexError(f"x,y values out of range {x=} {self.width=}{y=}{self.height=}")
            
    def set_pixel(self, x : int, y : int, value : Union[tuple,rgba]) -> None :
        if 0<= x <self.width and 0<= y <self.height :
            if isinstance(value,rgba):
                self._rgba_data[y,x] = (value.r, value.g, value.b, value.a)
            elif isinstance(value,tuple):
                if len(value) == 3 :
                    self._rgba_data[y,x] = (*value, 255)
                elif len(value) == 4 :
                    self._rgba_data[y,x] = value
                else :
                    raise ValueError("list not valid size")
                    
            else:
                raise ValueError("Wrong data type for pixel data")
        else:
            raise IndexError(f"x,y values out of range {x=} {self.width=}{y=}{self.height=}")
            
    
    def clear(self, color) :
        self._rgba_data[:] = color
        
    
    
    
    
    
    
    
    
    
    def line(self, x1 : int, y1 : int, x2 : int, y2 : int ) -> None:
        x_max = max(x1,x2)
        y_max = max(y1,y2)
        if 0 <= x_max < self.width and 0 <= y_max < self.height:
            cols = abs(x2 - x1)
            rows = abs(y2 - y1)
            if cols >= rows:
                for i in range(cols):
                    add_y = math.floor((y2-y1)*i/cols)
                    new_x = x1 + i
                    new_y = y1 + add_y
                    self.set_pixel(new_x,new_y,rgba(255,0,0,255))
            else:
                for i in range(rows):
                    add_x = math.floor((x2-x1)*i/rows)
                    new_x = x1 + add_x
                    new_y = y1 + i
                    self.set_pixel(new_x,new_y,rgba(255,0,0,255))
        else:
            raise IndexError(f"line position values out of range {x1=}{x2=}{self.width=}{y1=}{y2=}{self.height=}")
            
    def  Bresenham(self, x1,y1,x2,y2)-> None:
        steep = False
        if (abs(y2 - y1) > abs (x2 - x1) ):
           steep = True
        else:
           steep = False
           
        if steep:
            x1,y1 = y1,x1
            x2,y2 = y2,x2
        
        if (x1 > x2):
            x1,x2 = x2,x1
        
        deltax = x2 - x1
        deltay = abs(y2 - y1)
        error = deltax / 2
        ystep = 1 if y1 < y2 else -1
        y = y1
        x = x1
        while x <= x2:
            if steep :
                self.set_pixel(y,x,rgba(255,0,0,255))
            else:
                self.set_pixel(x,y,rgba(255,0,0,255))
            error -= deltay
            if error < 0:
                y += ystep
                error += deltax
            x += 1