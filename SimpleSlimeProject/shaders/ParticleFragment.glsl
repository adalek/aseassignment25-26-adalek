#version 410 core
out vec4 fragColor;

void main()
{
    // fragColor = vec4(0.6); // white dot
    // fragColor = vec4(0.03, 1.0, 1.0, 0.5);
    float intensity = 0.1;
    fragColor = vec4(
    intensity, // R: intensity
    intensity,
    intensity,
    1.0 // A: full life
    );
}
