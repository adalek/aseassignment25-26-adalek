
#version 410 core

in vec2 v_uv;
out vec4 fragment_colour;

uniform sampler2D u_trailTex;

void main()
{
    fragment_colour = texture(u_trailTex, v_uv);
}