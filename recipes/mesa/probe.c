/* Real surfaceless EGL/GLES2 pixels; no display/window system or fake driver. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <stdio.h>
#include <stdlib.h>

/* Exercise the first sample and a different texture on the same unit.
 * A clear and readback alone never require a sampler tile cache.
 */
static int check_texture_rebind(void)
{
    static const GLfloat triangle[] = {-1, -1, 3, -1, -1, 3};
    static const GLubyte colors[][4] = {{255, 0, 0, 255}, {0, 255, 0, 255}};
    const GLchar *vertex = "attribute vec2 p;"
        "void main() { gl_Position = vec4(p, 0.0, 1.0); }";
    const GLchar *fragment = "precision mediump float; uniform sampler2D tex;"
        "void main() { gl_FragColor = texture2D(tex, vec2(0.5)); }";
    GLuint vs = glCreateShader(GL_VERTEX_SHADER), fs = glCreateShader(GL_FRAGMENT_SHADER);
    GLuint program = glCreateProgram(), textures[2] = {0};
    GLint linked = 0;
    int ok = 0;

    glShaderSource(vs, 1, &vertex, NULL);
    glShaderSource(fs, 1, &fragment, NULL);
    glCompileShader(vs);
    glCompileShader(fs);
    glAttachShader(program, vs);
    glAttachShader(program, fs);
    glBindAttribLocation(program, 0, "p");
    glLinkProgram(program);
    glGetProgramiv(program, GL_LINK_STATUS, &linked);
    if (!linked) goto done;
    glUseProgram(program);
    glUniform1i(glGetUniformLocation(program, "tex"), 3);
    glActiveTexture(GL_TEXTURE3);
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, triangle);
    glEnableVertexAttribArray(0);
    glGenTextures(2, textures);
    for (int i = 0; i < 2; ++i) {
        GLubyte pixel[4] = {0};
        glBindTexture(GL_TEXTURE_2D, textures[i]);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 1, 1, 0, GL_RGBA, GL_UNSIGNED_BYTE, colors[i]);
        glDrawArrays(GL_TRIANGLES, 0, 3);
        glReadPixels(1, 1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, pixel);
        if (glGetError() != GL_NO_ERROR) goto done;
        for (int c = 0; c < 4; ++c)
            if (pixel[c] != colors[i][c]) goto done;
        glBindTexture(GL_TEXTURE_2D, 0);
        glFlush();
    }
    ok = 1;
done:
    glDisableVertexAttribArray(0);
    glUseProgram(0);
    glDeleteTextures(2, textures);
    glDeleteProgram(program);
    glDeleteShader(fs);
    glDeleteShader(vs);
    return ok;
}

int main(void) {
    EGLDisplay display=EGL_NO_DISPLAY;
    EGLSurface surface=EGL_NO_SURFACE;
    EGLContext context=EGL_NO_CONTEXT;
    const char *stage="surfaceless display";
    int result=1;
    display=eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,NULL);
    if(display==EGL_NO_DISPLAY)goto done;
    stage="initialize"; if(!eglInitialize(display,NULL,NULL))goto done;
    stage="bind GLES";if(!eglBindAPI(EGL_OPENGL_ES_API))goto done;
    EGLConfig config;EGLint count=0;
    const EGLint config_attributes[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    stage="choose config";if(!eglChooseConfig(display,config_attributes,&config,1,&count)||count<1)goto done;
    const EGLint surface_attributes[]={EGL_WIDTH,4,EGL_HEIGHT,4,EGL_NONE};
    stage="create pbuffer";surface=eglCreatePbufferSurface(display,config,surface_attributes);if(surface==EGL_NO_SURFACE)goto done;
    const EGLint context_attributes[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
    stage="create GLES2 context";context=eglCreateContext(display,config,EGL_NO_CONTEXT,context_attributes);if(context==EGL_NO_CONTEXT)goto done;
    stage="make current";if(!eglMakeCurrent(display,surface,surface,context))goto done;
    unsigned char pixel[4]={0};
    glClearColor(0.25f,0.5f,0.75f,1.0f);glClear(GL_COLOR_BUFFER_BIT);
    glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
    stage="pixel readback";
    if(glGetError()!=GL_NO_ERROR||abs((int)pixel[0]-64)>2||abs((int)pixel[1]-128)>2||abs((int)pixel[2]-191)>2||pixel[3]!=255)goto done;
    stage="texture sampling and rebind";
    if (!check_texture_rebind()) goto done;
    result=0;
done:
    if(result)fprintf(stderr,"MESA EGL FAIL stage=%s error=0x%x\n",stage,eglGetError());
    if(display!=EGL_NO_DISPLAY){eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);if(context!=EGL_NO_CONTEXT)eglDestroyContext(display,context);if(surface!=EGL_NO_SURFACE)eglDestroySurface(display,surface);eglTerminate(display);}
    puts(result?"MESA EGL FAIL":"MESA EGL PASS real software pixel readback");return result;
}
