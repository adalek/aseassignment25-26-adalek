import pytest
from simpleslime import Vec2

def test_init():
    a = Vec2(1, 2)
    b = Vec2(3, 4)
    c = a + b
    assert c[0] == 4
    assert c.y == 6

