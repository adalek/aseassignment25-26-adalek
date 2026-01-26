#version 330 core
out vec4 FragColor;

in vec2 v_uv;
uniform sampler2D u_trail;
uniform float u_decay;   // 比如 0.97


uniform float u_diffuse; // 0.0 ~ 1.0


void main()
{
vec2 texel = 4.0 / textureSize(u_trail, 0);


vec4 c0 = texture(u_trail, v_uv);
vec4 c1 = texture(u_trail, v_uv + vec2(-texel.x, 0));
vec4 c2 = texture(u_trail, v_uv + vec2(texel.x, 0));
vec4 c3 = texture(u_trail, v_uv + vec2(0, -texel.y));
vec4 c4 = texture(u_trail, v_uv + vec2(0, texel.y));


vec4 neighbor = (c1 + c2 + c3 + c4) * 0.25;


// decay + diffusion
// FragColor = c0 * (1.0 - u_diffuse) * u_decay + neighbor * u_diffuse;
// FragColor = vec4(c0.rgb * u_decay*(1.05 - u_diffuse) + neighbor.rgb * u_diffuse, 1.0);
FragColor = vec4(c0.rgb * u_decay + neighbor.rgb * u_diffuse, 1.0);
}
// void main()
// {
//     vec4 c = texture(u_trail, v_uv);
//     FragColor = c * u_decay;
// }