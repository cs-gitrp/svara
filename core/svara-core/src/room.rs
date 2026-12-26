//! A small room and a ceiling: enough air to sound like a place, and never a clipped sample.

const LINES: usize = 4;
const LONGEST: usize = 2400;

/// Four short echoes that feed each other.
#[derive(Clone)]
pub struct Room {
    lines: [[f32; LONGEST]; LINES],
    lengths: [usize; LINES],
    at: usize,
    dull: [f32; LINES],
    /// How much of the room is heard.
    pub air: f32,
    held: f32,
}

impl Room {
    /// A room for this sample rate.
    pub fn new(rate: f32) -> Self {
        let ms = |t: f32| ((t * 0.001 * rate) as usize).min(LONGEST - 1);
        Self {
            lines: [[0.0; LONGEST]; LINES],
            lengths: [ms(23.3), ms(29.9), ms(37.1), ms(43.7)],
            at: 0,
            dull: [0.0; LINES],
            air: 0.16,
            held: 1.0,
        }
    }

    /// Puts the block in the room, and keeps it under full scale.
    pub fn play(&mut self, left: &mut [f32], right: &mut [f32]) {
        let mut top = 0.0f32;
        for (l, r) in left.iter_mut().zip(right.iter_mut()) {
            for ((dull, line), length) in self.dull.iter_mut().zip(&self.lines).zip(self.lengths) {
                // wood and people take the top off
                *dull += 0.35 * (line[(self.at + LONGEST - length) % LONGEST] - *dull);
            }
            let out = self.dull;
            let sum = 0.5 * (out[0] + out[1] + out[2] + out[3]);
            let into = [*l, *r, *l, *r];
            for k in 0..LINES {
                self.lines[k][self.at] = into[k] * 0.5 + 0.74 * (out[k] - sum);
            }
            self.at = (self.at + 1) % LONGEST;
            *l += self.air * (out[0] - out[2] + 0.5 * out[3]);
            *r += self.air * (out[1] - out[3] + 0.5 * out[2]);
            top = top.max(l.abs()).max(r.abs());
        }
        // a ceiling that ducks before it bends, and bends before it breaks
        let goal = if top * self.held > 0.89 { 0.89 / top } else { (self.held * 1.004).min(1.0) };
        let step = (goal - self.held) / left.len() as f32;
        for (l, r) in left.iter_mut().zip(right.iter_mut()) {
            self.held += step;
            *l = (*l * self.held).clamp(-1.4, 1.4);
            *r = (*r * self.held).clamp(-1.4, 1.4);
            *l -= 0.11 * *l * *l * *l;
            *r -= 0.11 * *r * *r * *r;
        }
    }
}
