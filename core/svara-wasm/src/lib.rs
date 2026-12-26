//! The C-style face of `svara-core`: numbers and pointers, no imports, one engine per instance.
//!
//! A host writes text or reads sound and notes through the addresses given by the `*_at` functions. Nothing here allocates after
//! `svara_begin`.

use svara_core::engine::{Dial, Engine, What, BLOCK};
use svara_core::follow::Source;
use svara_core::taal::Taal;

const TEXT: usize = 2048;
/// The most samples of the microphone taken at once.
const MIC: usize = 4096;
const FIELDS: usize = 6;
const NOTES: usize = 96;
const STATE: usize = 9;

struct Host {
    engine: Option<Engine>,
    text: [u8; TEXT],
    mic: [f32; MIC],
    left: [f32; BLOCK],
    right: [f32; BLOCK],
    notes: [[f64; FIELDS]; NOTES],
    state: [f64; STATE],
}

static mut HOST: Host = Host {
    engine: None,
    text: [0; TEXT],
    mic: [0.0; MIC],
    left: [0.0; BLOCK],
    right: [0.0; BLOCK],
    notes: [[0.0; FIELDS]; NOTES],
    state: [0.0; STATE],
};

fn host() -> &'static mut Host {
    // SAFETY: WASM here has one thread, and no function below keeps this reference or calls another that takes it.
    unsafe { &mut *core::ptr::addr_of_mut!(HOST) }
}

/// Starts a fresh engine at this sample rate.
#[no_mangle]
pub extern "C" fn svara_begin(rate: f64) {
    host().engine = Some(Engine::new(rate));
}

/// Where to write text. It holds 2,048 bytes.
#[no_mangle]
pub extern "C" fn svara_text_at() -> *mut u8 {
    host().text.as_mut_ptr()
}

/// Reads a taal of `length` bytes from the text into a slot. 0 is good, 1 to 4 is `Unreadable`, 9 means it doesn't fit the slot.
#[no_mangle]
pub extern "C" fn svara_taal(slot: u32, length: u32) -> u32 {
    let h = host();
    let (Some(engine), Ok(text)) = (h.engine.as_mut(), core::str::from_utf8(&h.text[..(length as usize).min(TEXT)])) else {
        return 9;
    };
    match Taal::read(text) {
        Ok(taal) if engine.load(slot as usize, &taal) => 0,
        Ok(_) => 9,
        Err(why) => why as u32,
    }
}

/// Changes one of the numbers behind the follower or the ear; its name is the first `length` bytes of the text. Only in the build for the search.
#[cfg(feature = "tune")]
#[no_mangle]
pub extern "C" fn svara_way(length: u32, to: f64) -> u32 {
    let h = host();
    match (h.engine.as_mut(), core::str::from_utf8(&h.text[..(length as usize).min(TEXT)])) {
        // the ear's numbers are asked for by "ear." and their name, the voice tracker's by "voice.", and those that take our own tones away by "own."
        (Some(engine), Ok(name)) => u32::from(match name.split_once('.') {
            Some(("ear", name)) => engine.ear().ears.set(name, to),
            Some(("voice", name)) => engine.voice().ways.set(name, to),
            Some(("own", name)) => engine.own_tones().ways.set(name, to),
            _ => engine.follower().ways.set(name, to),
        }),
        _ => 0,
    }
}

/// Turns a dial. The numbers are those of `Dial`.
#[no_mangle]
pub extern "C" fn svara_set(dial: u32, to: f64) {
    let dial = match dial {
        0 => Dial::Sa,
        1 => Dial::Tanpura,
        2 => Dial::FirstString,
        3 => Dial::Tabla,
        4 => Dial::JoinAfter,
        5 => Dial::OwnBefore,
        6 => Dial::OwnAfter,
        7 => Dial::Air,
        8 => Dial::Mute,
        9 => Dial::VaryEvery,
        10 => Dial::Jawari,
        11 => Dial::Voice,
        12 => Dial::OwnDrum,
        13 => Dial::Round,
        _ => return,
    };
    if let Some(e) = host().engine.as_mut().filter(|_| to.is_finite()) {
        e.set(dial, to);
    }
}

/// The player made a sound, heard at `t` seconds.
#[no_mangle]
pub extern "C" fn svara_hear(t: f64, source: u32, force: f64) {
    if let Some(e) = host().engine.as_mut().filter(|_| t.is_finite()) {
        e.hear(t, Source::from_u32(source), force.clamp(0.0, 1.0));
    }
}

/// Where to write what the microphone heard. It holds 4,096 samples.
#[no_mangle]
pub extern "C" fn svara_mic_at() -> *mut f32 {
    host().mic.as_mut_ptr()
}

/// Listens to `frames` samples of the microphone, the first of them made at `t`. What is struck counts as the player's when `source`
/// is one of `Source`; with any other number it is only noted.
#[no_mangle]
pub extern "C" fn svara_listen(t: f64, frames: u32, source: u32) {
    let h = host();
    if let Some(e) = h.engine.as_mut().filter(|_| t.is_finite()) {
        let n = (frames as usize).min(MIC);
        e.listen(t, &h.mic[..n], (source < 4).then(|| Source::from_u32(source)));
    }
}

/// Asks for a tihai.
#[no_mangle]
pub extern "C" fn svara_tihai() {
    if let Some(e) = host().engine.as_mut() {
        e.tihai();
    }
}

/// Stops the tabla.
#[no_mangle]
pub extern "C" fn svara_stop() {
    if let Some(e) = host().engine.as_mut() {
        e.stop();
    }
}

/// Plays `frames` samples (128 at most) that are heard from `now` on. Returns how many notes there are to read.
#[no_mangle]
pub extern "C" fn svara_play(now: f64, frames: u32) -> u32 {
    let h = host();
    let Some(engine) = h.engine.as_mut() else { return 0 };
    let n = (frames as usize).min(BLOCK);
    engine.play(now, &mut h.left[..n], &mut h.right[..n]);
    let count = engine.notes().len().min(NOTES);
    for (note, out) in engine.notes().iter().zip(&mut h.notes) {
        out[0] = f64::from(note.what as u32);
        out[1] = note.time;
        out[2..].copy_from_slice(&note.with);
    }
    engine.forget_notes();
    debug_assert!(What::Plucked as u32 == 12);
    count as u32
}

/// Plays without sound until `until`, for the evals. Stops early when half the room for notes is used; returns the time reached.
/// The notes are read with `svara_notes_count`.
#[no_mangle]
pub extern "C" fn svara_skip(now: f64, until: f64, rate: f64) -> f64 {
    let h = host();
    let Some(engine) = h.engine.as_mut() else { return until };
    let mut t = now;
    while t < until && engine.notes().len() < NOTES / 2 {
        engine.play(t, &mut h.left, &mut h.right);
        t += BLOCK as f64 / rate;
    }
    h.state[STATE - 1] = engine.notes().len() as f64;
    for (note, out) in engine.notes().iter().zip(&mut h.notes) {
        out[0] = f64::from(note.what as u32);
        out[1] = note.time;
        out[2..].copy_from_slice(&note.with);
    }
    engine.forget_notes();
    t
}

/// The left and right samples of the last block.
#[no_mangle]
pub extern "C" fn svara_left_at() -> *const f32 {
    host().left.as_ptr()
}
/// See `svara_left_at`.
#[no_mangle]
pub extern "C" fn svara_right_at() -> *const f32 {
    host().right.as_ptr()
}
/// The notes: six numbers each, what, when and four details.
#[no_mangle]
pub extern "C" fn svara_notes_at() -> *const f64 {
    host().notes.as_ptr().cast()
}

/// Nine numbers: position from the first sam (NaN when the tabla isn't playing), matras a second, then the player's matra in
/// seconds, how sure, habit, how much they lead, the tabla's note in hertz, notes lost, and notes left by `svara_skip`.
#[no_mangle]
pub extern "C" fn svara_state_at() -> *const f64 {
    let h = host();
    if let Some(e) = &h.engine {
        let (at, speed) = e.place().unwrap_or((f64::NAN, 0.0));
        let none = f64::NAN;
        let p = e.pulse().map_or([none; 4], |p| [p.matra, p.sure, p.habit, p.leads]);
        h.state[..8].copy_from_slice(&[at, speed, p[0], p[1], p[2], p[3], f64::from(e.note()), f64::from(e.lost())]);
    }
    h.state.as_ptr()
}
