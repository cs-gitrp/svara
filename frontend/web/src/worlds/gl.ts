/** The little WebGL we need: one program, one mesh, uniforms by name. */

export type Uniform = number | readonly number[] | Float32Array;

export class Paint {
  readonly gl: WebGL2RenderingContext;
  private readonly program: WebGLProgram;
  private readonly at = new Map<string, { where: WebGLUniformLocation; type: number }>();

  constructor(canvas: HTMLCanvasElement, vertex: string, fragment: string, options: WebGLContextAttributes = {}) {
    const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, powerPreference: "high-performance", ...options });
    if (!gl) throw new Error("this browser has no WebGL 2");
    this.gl = gl;
    const program = gl.createProgram();
    for (const [kind, text] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]] as const) {
      const shader = gl.createShader(kind) as WebGLShader;
      gl.shaderSource(shader, `#version 300 es\nprecision highp float;\n${text}`);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader) ?? "shader");
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) ?? "program");
    this.program = program;
    gl.useProgram(program);
    for (let i = 0; i < gl.getProgramParameter(program, gl.ACTIVE_UNIFORMS); i++) {
      const u = gl.getActiveUniform(program, i) as WebGLActiveInfo;
      this.at.set(u.name.replace("[0]", ""), { where: gl.getUniformLocation(program, u.name) as WebGLUniformLocation, type: u.type });
    }
  }

  set(name: string, to: Uniform): void {
    const u = this.at.get(name);
    if (!u) return;
    const { gl } = this;
    const list = typeof to === "number" ? [to] : to;
    if (u.type === gl.FLOAT) gl.uniform1fv(u.where, list);
    else if (u.type === gl.FLOAT_VEC2) gl.uniform2fv(u.where, list);
    else if (u.type === gl.FLOAT_VEC3) gl.uniform3fv(u.where, list);
    else if (u.type === gl.FLOAT_VEC4) gl.uniform4fv(u.where, list);
    else if (u.type === gl.FLOAT_MAT3) gl.uniformMatrix3fv(u.where, false, list);
    else if (u.type === gl.FLOAT_MAT4) gl.uniformMatrix4fv(u.where, false, list);
    else if (u.type === gl.INT || u.type === gl.SAMPLER_2D_ARRAY) gl.uniform1iv(u.where, list);
  }

  /** Where a vertex attribute goes. */
  where(name: string): number {
    return this.gl.getAttribLocation(this.program, name);
  }

  use(): void {
    this.gl.useProgram(this.program);
  }

  end(): void {
    // the context stays with its canvas, which may be used again
    this.gl.deleteProgram(this.program);
  }
}

export function ink(hex: string): [number, number, number] {
  const n = Number.parseInt(hex.slice(1), 16);
  return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}
