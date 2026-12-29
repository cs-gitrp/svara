# Written by core/schema.sh from core/svara-schema. Change it there.

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class Beat(BaseModel):
    """
    One moment whose place in the cycle is known.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    at_ms: Annotated[int, Field(ge=0)]
    """
    When.
    """
    tick: Annotated[int, Field(ge=0)]
    """
    Where: twenty-fourths of a matra from the sam the phrase's first cycle began with.
    """


class Contour(BaseModel):
    """
    The melody as it was sung: one point every ten milliseconds. The glides are here, before anyone calls them notes.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    cents: list[int | None]
    """
    Cents from Sa; null where nobody sings.
    """
    db: list[int]
    """
    How loud, in decibels under full scale (0 is the loudest there is).
    """


class Doubt(StrEnum):
    """
    How sure we are of a raga.
    """

    cant_tell = "cant_tell"
    """
    It could be too many things.
    """
    narrowing = "narrowing"
    """
    It is one of these few.
    """
    sure = "sure"
    """
    It is this one, at the promised rate of being right.
    """
    told = "told"
    """
    Somebody who knows said so: a teacher, a label, the person who sang it.
    """


class Kind(StrEnum):
    """
    Where a phrase was heard.
    """

    mic = "mic"
    """
    The microphone: you, or the concert you are sitting in.
    """
    tab = "tab"
    """
    A browser tab that is playing.
    """
    upload = "upload"
    """
    A recording you gave us.
    """
    lesson = "lesson"
    """
    A class with your guru.
    """
    clip = "clip"
    """
    One of Svara's own clips.
    """
    generated = "generated"
    """
    Made by Svara, note by note.
    """


class OrnamentKind(StrEnum):
    """
    The kinds of movement we name.
    """

    meend = "meend"
    """
    A glide from one note to another.
    """
    andolan = "andolan"
    """
    A slow swing on one note.
    """
    kan = "kan"
    """
    A touch of a neighbour on the way in.
    """
    murki = "murki"
    """
    A quick turn through a few notes.
    """
    gamak = "gamak"
    """
    A heavy, fast shake.
    """
    khatka = "khatka"
    """
    A fast cluster around one note.
    """


class Owner(StrEnum):
    """
    Whose music it is.
    """

    me = "me"
    """
    The person using Svara.
    """
    other = "other"
    """
    Anyone else: a guru, a singer on stage, the makers of a song.
    """
    svara = "svara"
    """
    Us.
    """


class Raga(BaseModel):
    """
    One raga it could be.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    p: float
    """
    The model's probability.
    """
    raga: str
    """
    Its id in the raga files.
    """


class RagaSet(BaseModel):
    """
    The ragas it could be. "Can't tell yet" is one of the answers.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    doubt: Doubt
    """
    How sure.
    """
    heard_ms: Annotated[int, Field(ge=0)]
    """
    How much music this rests on, which is often more than the phrase.
    """
    members: list[Raga]
    """
    The likeliest first. Empty when it can't be told at all.
    """


class Rights(BaseModel):
    """
    What may be done with a phrase. Practising is always allowed.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    export: bool
    """
    Write it out as notes, for your own use.
    """
    save: bool
    """
    Keep it.
    """
    send: bool
    """
    Show its notes to an assistant.
    """
    share: bool
    """
    Let someone else have it.
    """


class Source(BaseModel):
    """
    Where it was heard, so it can always be traced back.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    at_ms: Annotated[int, Field(ge=0)]
    """
    Where in that recording it begins.
    """
    kind: Kind
    """
    Where.
    """
    of: str | None = None
    """
    The recording, class or clip it comes from, if we keep it.
    """
    owner: Owner
    """
    Whose music it is.
    """
    sa_hz: float
    """
    The Sa it was sung in, in hertz. This never changes, however far the phrase travels.
    """


class SwaraName(StrEnum):
    """
    The twelve places in an octave. Small letters are komal, except Ma: `m` is the natural one and `M` the sharp one.
    """

    S = "S"
    r = "r"
    R = "R"
    g = "g"
    G = "G"
    m = "m"
    M = "M"
    P = "P"
    d = "d"
    D = "D"
    n = "n"
    N = "N"


class Timing(BaseModel):
    """
    Where the phrase stands in its taal. With this it can be sung faster or slower and still land.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    beats: list[Beat]
    """
    At least two, in order. Between two of them time runs evenly.
    """
    taal: str
    """
    The taal's id in the taal files.
    """


class Ornament(BaseModel):
    """
    A movement the contour shows, given its name.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    end_ms: Annotated[int, Field(ge=0)]
    """
    When it ends.
    """
    from_cents: Annotated[int, Field(ge=-32768, le=32767)]
    """
    The lowest or first place it touches, in cents from Sa.
    """
    kind: OrnamentKind
    """
    Which.
    """
    per_minute: Annotated[int | None, Field(ge=0, le=65535)] = None
    """
    Swings a minute, for the ones that swing.
    """
    start_ms: Annotated[int, Field(ge=0)]
    """
    When it begins.
    """
    to_cents: Annotated[int, Field(ge=-32768, le=32767)]
    """
    The highest or last.
    """


class Swara(BaseModel):
    """
    One note, held or passed through.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    end_ms: Annotated[int, Field(ge=0)]
    """
    When it ends.
    """
    held: bool
    """
    Whether it was held. A note only touched on the way is false.
    """
    name: SwaraName
    """
    Which.
    """
    octave: Annotated[int, Field(ge=-128, le=127)]
    """
    The octave: -1 mandra, 0 madhya, 1 taar.
    """
    off_cents: Annotated[int, Field(ge=-32768, le=32767)]
    """
    How far its middle was from the even-tempered place, in cents. A description, not a mistake: ragas move their notes.
    """
    start_ms: Annotated[int, Field(ge=0)]
    """
    When it begins.
    """


class Phrase(BaseModel):
    """
    A phrase.
    """

    model_config = ConfigDict(
        extra="forbid",
    )
    contour: Contour
    """
    The melody.
    """
    id: str
    """
    Its name for the machine.
    """
    made_at: Annotated[int, Field(ge=0)]
    """
    When it was made, in milliseconds since 1970.
    """
    ornaments: list[Ornament]
    """
    The movements in it, in order of their beginning.
    """
    parent: str | None = None
    """
    The phrase this one was made from.
    """
    raga: RagaSet | None = None
    """
    The ragas it could be, if anyone has asked.
    """
    rights: Rights
    """
    What may be done with it.
    """
    sa_hz: float
    """
    The Sa it is in now, in hertz.
    """
    source: Source
    """
    Where it was heard.
    """
    swaras: list[Swara]
    """
    The notes in it, in order.
    """
    timing: Timing | None = None
    """
    Where it stands in a taal, if it does.
    """
    version: Annotated[int, Field(ge=0)]
    """
    The version of this shape: 1.
    """
