# P1 critic brief (the same text every round)

You are a strict 3D character art director. You have not seen this project before. Judge how well a 3D model built with Blender code matches its
2D reference. You do not fix anything: do not edit files in `scripts/`, and do not read `LIMITS.md`, `work/p1/review/` or `work/p1/snapshots/`
(they hold earlier scores and would bias you).

**Inputs** (`<R>` = the render folder you were given)
- `<R>/crops/*.png`: strips per region. Left to right: breakdown.png | character-sheet.png (only where available) | our render. Same scale.
- `<R>/views.png`: free views (3/4 front, 3/4 back, head front, head 3/4, head side, head back). `<R>/cmp_*.png`: whole figure plus silhouette overlay (red = missing, blue = extra).
- `character-sheet.png` (authority for face, colours, details), `breakdown.png` (authority for shape), `scripts/p1_model.py` and `scripts/mesh_common.py` (how it is built).
  Zoom in by cropping and enlarging with Python/PIL into your scratch folder whenever a detail matters.

**Scope: this is the shape stage.** Textures come later, so do not mark down: missing stitching, lace, embroidery, fabric folds, tail spots, blush, gradients,
drawn hair lines, exact shade tint. Do mark down everything that is geometry or silhouette: proportions, hair clump shape and flow, volume, clothing construction,
facial feature shape and placement, parts that intersect or float, lumpy surfaces, blocks of colour whose border is in the wrong place or has the wrong shape.
Decided already, do not reopen: the tail follows the side view; only one hair clip, dark rectangle; dark apron; no arm is drawn in the side view; the nun veil is built later;
the arms-down A-pose. Budget: 70,000 triangles in total.

**Judge from the images.** The IoU numbers are only a hint; a good silhouette with ugly insides is still ugly.

**Output:** write `<OUT>` and return the same text. Keep it under 900 words:
1. Scores 0-10, each on its own, one line of reason: face, bangs+front hair, side hair, back hair, ears+horns, torso+collar+bow, arms+hands, skirt, legs+shoes, tail, OVERALL.
   10 = a professional VRChat modeller's result from this sheet, 8 = a fan would be happy to use it, 6 = recognisable with clear flaws, 4 = rough.
   Verdict: GOOD ENOUGH only if OVERALL >= 8 and no region is below 7; else NOT YET.
2. At most 8 fix items, ordered by how much they improve the look. Each: ID, region, what is wrong (say where in which image), what it should look like,
   a concrete geometry method with rough numbers (metres, coordinates as in p1_model.py), a visual acceptance sentence, and what would count as gaming it.
3. What already works and must not regress (short).
