# Draft registration: a rehearsal of the list of 600 on the stand-in labels

*Draft of 29 November 2026 (TASKS 343), for the user's reading. Nothing has been trained. A draft is not a registration:
it becomes one when the user has read it, the open choices of section 7 are made, and the read script has run on
synthetic records.*

## 1. The question

The list of 600 coupled-cluster anchors (TASKS 339) was drawn by element class and by price. Before about 780,000
core-hours go into it: what error can a network reach that learns its correction from exactly these molecules, and where
does that composition leave holes? The rehearsal answers on the stand-in, ωB97X − B3LYP, where labels are cheap. It is a
forecast of composition and count, not of the coupled-cluster error itself: the earlier count rehearsal (the 167) was
called a simpler task than the real step, and this one is the same kind.

## 2. What is trained

The carried recipe, unchanged, on stand-in labels of the list's molecules only — no other corpus molecule in training.

- Arm L600: the list's molecules that have DFT rows (179 now; 533 once the 354 pending corpus rows are computed).
- Prefixes L100, L200, L300: the cheapest first, the order the anchors would be made in.
- Arm R: as many molecules as arm L600 holds, drawn at random from the corpus's finished rows, three draws — does the
  list's composition beat no design at all?
- Three trained copies per arm; the stopping set is drawn from the arm's own molecules (decision 51).

Left out, and said so: the 50 phosphorus entries and the 17 other entries without a corpus row need rows first, and the
network has no phosphorus (TASKS 342); the 14 yardstick rings and their measured values play no part.

## 3. What is read, and on which molecules

Error against ωB97X, harmonic, rms per kind of vibration (CH stretch, ring in-plane, CH out-of-plane, other), averaged
over the copies, on molecules no arm trained on:

- the 48 test molecules of the licence (8 small unsubstituted, 40 substituted fluoranthenes and fluorenes);
- every finished corpus molecule outside the list and outside the test sets (about 1,100), by cell — the read the list
  never had: an error per cell, with the number of molecules it rests on.

## 4. Lines

- 2 cm⁻¹ per kind of vibration (the supervisor's target, here against the stand-in).
- A cell counts as a hole when its error is above 4 cm⁻¹ on at least ten molecules.
- Arm L600 against arm R: a difference counts beyond two standard errors. The list arm's standard error is over its
  copies; the random arm's is over its draws, each draw the mean of its copies, because the copies of one draw share
  a training set (proposal of 29 Nov after the read script's review; pooling draws and copies would understate it).
- A cell's error is that of its worst kind of vibration, not all modes pooled: a cell whose CH stretches miss by
  9 cm⁻¹ would otherwise hide behind sixty quiet modes (proposal, same review).
- A count is forecast only from a curve that falls at every step, by a power law through all arms, and only when it
  lies above the largest trained count and within ten times it; otherwise the read says 'no forecast' and why. The
  forecast carries no uncertainty and three copies do not separate a small fall from noise (proposal, same review).
- L600 against R is judged on the 48 test molecules only; the cells are read for L600 only.

## 5. What each outcome changes

- L600 within 2 cm⁻¹ on every kind and no hole: the list stands; the forecast is quoted in the proposal as a stand-in
  result.
- A kind above 2 cm⁻¹ but falling along L100–L300–L600: the count is too low; the curve gives the number.
- Holes in named cells: places move to those cells before the anchors are made, taken from the cells with the most
  molecules; the list script gets the rule.
- L600 no better than arm R: the classes do not help on this task; the list is kept for the supervisor's reasons, not for
  this one, and that is said.

## 6. What it cannot show

That the coupled-cluster correction behaves as the stand-in's; anything about phosphorus; anything about molecules above
the corpus's sizes (the four large PAHs stay a separate read); anything against experiment.

## 7. Open choices for the user

1. Decided by the user on 29 Nov 2026: wait for the 533; nothing is trained on the 179.
2. Where the DFT of the 354 runs: the laptop (about three weeks alone), a rented server (about 116 EUR of labels plus the
   optimisations), or the university.
3. The lines of section 4: 4 cm⁻¹ and ten molecules for a hole are my proposal; so are the three rules marked
   'proposal' there (the random arm's standard error, the worst kind per cell, when a count is forecast).
4. Whether arm R is worth its three extra trainings.
