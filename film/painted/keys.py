"""Key pictures for the painted girl: one moment, eight ways of painting it. Runs on a Kaggle T4.

    python ../film/painted/keys.py looks       eight looks, two pictures each

FLUX.2 [klein] 4B by Black Forest Labs (Apache 2.0), at a fixed version. The words below are ours and name no artist, no
studio and no film. Everything is kept with its seed so any picture can be made again.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import torch
from diffusers import Flux2KleinPipeline

MODEL, VERSION = "black-forest-labs/FLUX.2-klein-4B", "e7b7dc27f9"
OUT = Path("/kaggle/working/keys")

GIRL = "a small Indian girl, seven years old, warm brown skin, round cheeks, short messy black hair cut at the chin with one tiny clip, big ears, a loose sleeveless cotton frock, bare feet"
MOMENT = (
    f"{GIRL}, kneels on the floor and leans towards an old gramophone almost as tall as she is, with a huge fluted horn that opens like a "
    "morning glory flower. Her eyes are closed, her chin is lifted and her lips are pressed together: she is humming along with the record. "
    "A quiet, nearly empty room on a rainy monsoon afternoon, a tall open window with wet leaves behind it, a thin curtain lifting in the wind. "
    "Wide shot, seen from the side, the girl on the left, the gramophone on the right, a lot of empty wall. "
)
COLOUR = "Muted blue-grey and sea-green everywhere, and one warm colour only: the coral pink inside of the horn. "
LOOKS = {
    "gouache": "Hand-painted gouache on toned paper, visible dry brush strokes, flat shapes with soft lost edges, animation background painting.",
    "riso": "Two-colour risograph print from a modern picture book, coarse grain, overlapping inks, simple bold shapes, slight misprint.",
    "wash": "Loose ink line and watercolour wash with a lot of untouched white paper, the line broken and quick, drawn from life.",
    "pastel": "Soft oil pastel and wax crayon drawing on rough paper, thick waxy strokes, colours rubbed into each other.",
    "modern": "Mid-century modern animated cartoon design, flat geometric shapes, textured paint, playful proportions, tiny hands and feet.",
    "pencil": "Hand-drawn animation frame, delicate coloured pencil line that changes thickness, soft flat colours, gentle paper grain.",
    "lino": "Linocut print, carved white lines in deep blue-green ink, bold light and shadow, one extra block of coral.",
    "glass": "Oil paint pushed with fingertips on backlit glass, glowing, soft blurred edges, luminous, a frame of paint-on-glass animation.",
}


def main(part: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pipe = Flux2KleinPipeline.from_pretrained(MODEL, revision=VERSION, torch_dtype=torch.bfloat16)
    pipe.enable_model_cpu_offload()
    pipe.set_progress_bar_config(disable=True)
    made = []
    if part == "looks":
        for seed in (11, 47):
            for name, look in LOOKS.items():
                began = time.time()
                prompt = f"{look} {MOMENT}{COLOUR}"
                image = pipe(
                    prompt=prompt, height=768, width=1344, guidance_scale=1.0, num_inference_steps=4,
                    generator=torch.Generator("cpu").manual_seed(seed),
                ).images[0]  # fmt: skip
                file = f"{name}-{seed}.png"
                image.save(OUT / file)
                made.append({"file": file, "seed": seed, "prompt": prompt, "seconds": round(time.time() - began, 1)})
                print(made[-1]["file"], made[-1]["seconds"], "s", flush=True)
                (OUT / "made.json").write_text(json.dumps({"model": MODEL, "version": VERSION, "made": made}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
