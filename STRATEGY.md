# Strategy — Draw the Cutest Puppy v2

Goal: beat the standing v1 (#1.027/1.618, score 458.246) on the pairwise
image judge, whose criteria in order are cuteness of the puppy, aww factor
at first glance, craft (composition, colour, detail), originality, and fit.

Approach: a completely different scene from v1. A big-eyed puppy sits in a
woven basket that fills the frame, with a ball of yarn and a butterfly as
secondary props. The puppy stays the dominant subject (large, centred,
warm palette), the basket gives the composition a cosy frame, and the yarn
plus butterfly add story and detail without competing with the subject.

Technical: pure Python standard library. The picture is rasterised by hand
into a byte buffer and encoded as PNG with zlib — no PIL, no external
files, no network. Fully deterministic (two runs produce identical bytes),
and the output is kept small (40.728 B) because the tie-break rewards
smaller files after earlier receipt.
