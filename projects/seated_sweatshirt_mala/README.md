# seated_sweatshirt_mala (new job 2026-12-08, art from the owner: semi-realistic, seated man)
Art: art/client_art_v1.png (owner chat 2026-12-08 21:xx, "Now for this"). NOT approved for Tripo yet.

## Art checklist (docs/ART_CHECKLIST.md) on client_art_v1.png
- Fingers: top hand (holds phone) 4 fingers visible, thumb hidden behind the phone; lower hand 4 fingertips, thumb
  hidden, hand half under the other -> FAIL-risk (stub / fused lump). Fix: both thumbs visible, phone clearly in one hand.
- Bindi: red dot on the forehead -> FAIL: remove from art, paint flat after colouring (RULES 3.6).
- Hair solid, moustache solid: PASS.
- Clothes plain (white sweatshirt, navy trousers): PASS.
- Whole figure: FAIL - no feet/shins at all; the trousers end in a flat cut on the floor (raised knee, the lower leg
  and both feet hidden). Tripo guesses hidden parts (tripo-fails-truncated-crops). Fix: show crossed legs with
  feet (bare feet or slippers) or the raised knee's foot flat on the floor.
- Small parts: red bead mala (~2.4 mm beads at 180 mm: relief, proven "mala by relief"), gold ring, gold pendant
  peeking behind the knee (2-3 mm, mostly hidden: suggest remove).
- Colours: skin, black (hair, brows, moustache, phone), white (sweatshirt, eye whites), navy (trousers), red (mala,
  bindi), gold (ring, pendant) = 6 for 4 heads -> pause swaps; exact plan needs the mesh at the print tilt.
  Upright guess: navy below ~30 % of height, red mala 45-72 % -> one head navy -> red; gold ring sits low with navy
  and black (phone) -> gold needs a 5th slot or the owner's choice (merge ring into skin/hand-paint).
- Style: semi-realistic (natural proportions; face must match the art exactly). Size to ask: 130/150/180/200.

## 2026-12-08 owner: "It's bust model"
-> Bust: head, shoulders, chest with the whole mala loop, flat cut below the mala. Feet, hands, phone, ring and pendant
   drop out. Remaining art fix: remove the forehead red dot (paint flat later); keep the face exactly. Art edit via
   ChatGPT in Chrome (rule 2026-11-30), one edit off the pristine client_art_v1.png: "turn into a chest-up bust,
   plain sweatshirt, mala fully visible, no bindi". Colours: Apricot skin, Black (hair, brows, moustache, irises),
   Pure White (sweatshirt, eye whites), Red (mala; bindi painted flat) = 4 heads, no pause expected (check at tilt).
   Size to ask: 130 / 150 / 180 (teal bust was 130).
- 2026-12-08 owner "Yes 130mm" -> JOB.yaml bust / semi_real / 130 (validate 0/0; palette still to fill).
  ChatGPT in Chrome (owner account, chat "Edit Bust Image"), one edit off client_art_v1.png -> art/bust_chatgpt_v1.png
  (1254^2): chest-up front bust, dot removed, plain off-white crew-neck sweatshirt, full red mala (~3 mm beads at 130),
  solid hair, flat bottom. Head turned to the front: expression more neutral than the client art's slight smirk.
  Compare: art/compare_bust_v1.jpg. Waiting: owner OK on the art + Tripo spend (HD ~70 cr, ~2 M polycount).
- Owner on v1: "Na keep the same style" -> v2 (new ChatGPT chat "Create 3D Bust Image", off client_art_v1.png): same
  head angle/tilt, slight smile, torso turned left, bust cut below the mala, dot removed -> art/bust_chatgpt_v2.png,
  art/compare_bust_v2.jpg. Lesson: say "keep the same pose, head angle and expression; do NOT turn to the front" -
  a plain "bust" prompt re-posed him frontal and neutral.
- Owner: "2nd version ok give with red bindi to show to customer for changes" -> v2 is the APPROVED shape art
  (Tripo input = art/bust_chatgpt_v2.png, no dot). Customer preview: art/bust_v2_with_bindi.png (dot painted
  locally with PIL at (761,337) r 15 px, #CE2620, from the client art's dot position scaled 1.56x; face untouched).
  Tripo spend not yet approved (owner waits for the customer's changes).
- Owner: "Give both straight head v1 and v2 let me give customer both choice" -> art/bust_v1_with_bindi.png (dot at
  (637,293) r 17) + art/customer_options_v1_v2.jpg (sheet). Tripo input will be the chosen one WITHOUT the dot
  (bust_chatgpt_v1.png or bust_chatgpt_v2.png). Waiting for the customer's pick + Tripo spend OK.
- Owner 2026-12-08: "V2" -> APPROVED art: approved/seated_sweatshirt_mala_bust_v2.png (= art/bust_chatgpt_v2.png, no
  dot). Bindi painted flat red after colouring. Tripo spend: asked (HD ~70 cr, ~2 M polycount).
- Owner: "Show it in both skin colors" -> art/bust_v2_skin_options.jpg (+ _skin_apricot.png, _skin_matte_beige.png):
  Lab recolour of the face/neck/ear mask (L 20-90, C > 20, hue 45-80 deg, largest component, dark/red excluded),
  shading kept (L offset, a/b deviations x0.6) to the as-printed hexes: Apricot #E6BAA8, Matte Beige #C1A084.
  First try with no component filter also recoloured the sweatshirt and beads: discarded.
- Owner on the measured recolours: "Still not matching use chatgpt" -> ChatGPT (Chrome, owner account) with skin-only
  reference strips of the real prints (skin_ref/ref_apricot.jpg, ref_beige.jpg: no customer faces except the owner's
  own TejasSparky figure). Chat "Match Skin Colour": bust_v2_with_bindi.png + ref_apricot.jpg -> 2 versions
  (art/bust_v2_chatgpt_apricot_a.jpg, _b.jpg; cheek ~#D9A783 / #E1AF86). Fresh chat "Match Figurine Skin Colour" with
  ref_beige.jpg -> 1st came out pale grey and re-drew the face (_matte_beige_a.jpg, rejected); 2nd prompt "start again
  from my FIRST image ... warm tan beige about #C2A07E, not pink not grey" -> art/bust_v2_chatgpt_matte_beige_b.jpg.
  Sheet: art/bust_v2_chatgpt_skin_options.jpg (original | Apricot | Matte Beige, real-print strips underneath).
  Tooling note: ChatGPT's Download button froze the tab twice (no file arrived); images were taken from the page
  canvas and relayed to a localhost receiver opened by a real click (ChatGPT CSP blocks fetch to localhost).
  Waiting: owner's skin pick, then Tripo HD spend OK (~70 cr).
- Owner 2026-12-08: "For bust matte beige prepare model" -> skin = Matte Beige (JOB.yaml palette: Matte Beige, Black,
  Pure White, Red; validate 0/0). Tripo Studio task f7638c8c-3146-4269-8234-04e086d411e9 started from
  approved/seated_sweatshirt_mala_bust_v2.png: H3.5 Preview, HD, Ultra Mesh, 2 M polycount, 4K, Remove Lighting, PBR;
  70 cr (700 -> 630). Id in models/tasks.json. Next: download the original GLB (Chrome), weld/open-edge check, fig.py measure.
- Tripo f7638c8c done in ~4 min: original GLB Downloads/f7638c8c-...glb (63 MB) -> models/bust_h35.glb, sha1 16118fd4.
  fig.py measure: 1,997,432 faces, 112.3 x 89.3 x 130.0 mm, 0 open edges, 0 non-manifold, 2 bodies (main + a 4,638-face
  floating speck left of the shoulder: delete), bottom 32 % on the floor (plane-cut 0.4 mm -> 80 %), head yaw 12 roll
  -12, eye openings 1.52 / 1.60 mm, mouth closed. Sculpt: face, moustache, 1 bead loop, crew-neck rib match the art.
  Sheet renders/model_vs_art.jpg sent. Free retry (x1) still unused. Next after owner OK: plan at -45 + colour round.
