/** The rope on a phone, on which the ways in hang: it goes with the finger, runs on when flicked, and comes back from its ends. */
export class Rope {
  /** How far it is pulled to the left, in pixels, and how fast it goes. */
  at = 0;
  speed = 0;
  most = 0;
  /** 0 where it belongs, 1 drawn up out of the room with everything on it. */
  lift = 0;
  private lifting = 0;
  up = false;
  /** Seconds until it moves up or down. */
  waits = 0;
  private held: { x: number; from: number } | null = null;
  private goal: number | null = null;
  /** The speed as the things on it feel it. */
  private felt = 0;

  get pulled(): boolean {
    return this.held !== null;
  }

  grab(x: number): void {
    this.held = { x, from: this.at };
    this.goal = null;
    this.speed = 0;
  }

  /** The finger is at `x` now. Past its ends the rope gives way less and less. */
  drag(x: number, seconds: number): void {
    if (!this.held) return;
    const want = this.held.from + this.held.x - x;
    const past = want < 0 ? want : Math.max(0, want - this.most);
    const to = want - past + (past * 90) / (90 + Math.abs(past));
    if (seconds > 0) this.speed += ((to - this.at) / Math.max(seconds, 0.004) - this.speed) * 0.45;
    this.at = to;
  }

  drop(): void {
    this.held = null;
  }

  /** Brings a place on the rope into sight. */
  show(x: number, wide: number): void {
    const to = Math.min(this.most, Math.max(0, x - wide / 2));
    if (x - this.at < 50 || x - this.at > wide - 50) this.goal = to;
  }

  /** Returns how hard whatever hangs on it is jerked, in pixels a second squared. */
  move(dt: number): number {
    if (this.waits > 0) this.waits -= dt;
    else {
      this.lifting += ((this.up ? 60 : 130) * ((this.up ? 1 : 0) - this.lift) - (this.up ? 15 : 13) * this.lifting) * dt;
      this.lift += this.lifting * dt;
    }
    if (!this.held) {
      const end = this.goal ?? (this.at < 0 ? 0 : this.at > this.most ? this.most : null);
      if (end === null) this.speed *= Math.exp(-2.4 * dt);
      else this.speed += (120 * (end - this.at) - 21 * this.speed) * dt;
      this.at += this.speed * dt;
      if (this.goal !== null && Math.abs(this.goal - this.at) < 0.5) this.goal = null;
    } else this.speed *= Math.exp(-9 * dt);
    const before = this.felt;
    this.felt += (this.speed - this.felt) * Math.min(1, 16 * dt);
    return (this.felt - before) / dt;
  }
}
