# Written by core/schema.sh from core/svara-schema. Change it there.
"""The most that can ever be allowed, by where a phrase was heard and whose it is."""

from svara_schema.phrase import Kind, Owner, Rights

MOST = {
    (Kind.mic, Owner.me): Rights(save=True, export=True, share=True, send=True),
    (Kind.mic, Owner.other): Rights(save=True, export=True, share=False, send=True),
    (Kind.mic, Owner.svara): Rights(save=True, export=True, share=True, send=True),
    (Kind.tab, Owner.me): Rights(save=False, export=False, share=False, send=False),
    (Kind.tab, Owner.other): Rights(save=False, export=False, share=False, send=False),
    (Kind.tab, Owner.svara): Rights(save=False, export=False, share=False, send=False),
    (Kind.upload, Owner.me): Rights(save=True, export=True, share=True, send=True),
    (Kind.upload, Owner.other): Rights(save=True, export=True, share=False, send=True),
    (Kind.upload, Owner.svara): Rights(save=True, export=True, share=True, send=True),
    (Kind.lesson, Owner.me): Rights(save=True, export=True, share=True, send=True),
    (Kind.lesson, Owner.other): Rights(save=True, export=True, share=False, send=True),
    (Kind.lesson, Owner.svara): Rights(save=True, export=True, share=True, send=True),
    (Kind.clip, Owner.me): Rights(save=True, export=True, share=True, send=True),
    (Kind.clip, Owner.other): Rights(save=True, export=True, share=False, send=True),
    (Kind.clip, Owner.svara): Rights(save=True, export=True, share=True, send=True),
    (Kind.generated, Owner.me): Rights(save=True, export=True, share=True, send=True),
    (Kind.generated, Owner.other): Rights(save=True, export=True, share=False, send=True),
    (Kind.generated, Owner.svara): Rights(save=True, export=True, share=True, send=True),
}
