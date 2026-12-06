# Strategy

The judge picks the cuter puppy at first glance, then weighs craft, originality, and theme fit. So the image is built around instant "aww" signals, in order:

1. **Baby proportions first.** The head fills most of the frame, the eyes are oversized and glossy with double catchlights, the ears flop long, and the paws are tiny with visible pink pads. These are the features a viewer reads as "puppy" in under a second.
2. **Soft craft.** Everything is drawn with feathered, radially shaded ellipses and warm gradients — no hard vector edges, no flat clip-art look. A golden-hour palette (cream, caramel, sage, teal accent) keeps the mood warm and the puppy the brightest object in frame.
3. **Distinctive details.** A caramel eye patch, a daisy clipped to one ear, a butterfly by the other, a gold heart collar tag, a wagging tail, blush, freckles, and a tongue sticking out. Each detail is small, readable at thumbnail size, and makes this puppy a specific character rather than a generic dog icon.
4. **Clean composition.** Face centered and large, background kept simple (sky, clouds, grass hill, daisies) so nothing competes with the face in a pairwise comparison.

Technically: pure-stdlib procedural drawing (custom canvas, shaded primitives, hand-rolled PNG encoder), deterministic output, 1024x1024 well under the 1 MiB gate. Three visual iterations were rendered and reviewed: fixing a spiky forehead tuft, a segmented tail, hard-edged highlight ovals, and floating collar ends before settling on the final.
