/* =====================================================================
   figurine_base.scad -- the name plinth the figurines stand on.

   One editable line of text on the front face of a chamfered plate:

        [heart]   AMITA  [note]  YOGI   [heart]

   Every name, size and ornament is a parameter at the top of this file.
   Open it in OpenSCAD and hit Design > Customizer to edit them without
   touching the code.

   WHY IT IS SPLIT INTO PARTS
   The plate prints black, the letters white, the ornaments red. A slicer
   cannot separate those from one mesh, so this file can emit each colour
   as its own STL (part = "base" / "text" / "ornaments"). All three are
   built from the same booleans, so they interlock exactly with no overlap
   and no gap: the base carries a pocket where every glyph plugs in. Load
   the three STLs into Bambu Studio as one object's parts and assign a
   filament to each -- see scad/README.md.

   part = "preview" shows the three in colour. part = "all" is the single
   fused body, for a one-colour print.
   ===================================================================== */


/* [What to build] */
// preview = coloured assembly, all = one fused body, or one colour's STL
part = "preview"; // [preview, all, base, text, ornaments]


/* [Names] */
// Left name. Leave name_right empty to centre this one on its own.
name_left = "AMITA";
// Right name. Empty = single-name plate, and no centre ornament.
name_right = "YOGI";
// Optional smaller second line: a date, a surname, "est. 2024"
subtitle = "";
// Any font installed on this machine. Indic scripts: "Nirmala UI:style=Bold"
name_font = "DejaVu Sans:style=Bold";
name_size = 7.5;
subtitle_size = 4.5;
subtitle_font = "DejaVu Sans:style=Bold";
// How the two names are placed. OpenSCAD 2021 cannot measure a string, so only
// two of these three are centred without help -- and they get there by never
// needing a width.
//   balanced   = each name centred in its own half of the plate. Symmetric
//                about the middle whatever the names are, live, and the centre
//                ornament stays a separate colour. This is the default.
//   one_string = names and the separator below set as one centred string.
//                Also exact, but the separator prints in the letters' colour.
//   split      = names butted against the centre ornament at name_gap. Tightest
//                typography, but the line lands wherever the names' combined
//                width puts it -- centre it with export_base.py --center.
line_mode = "balanced"; // [balanced, one_string, split]
// Used by one_string only. Keep the spaces; they are the gap. It is set in
// name_font, so it has to be a character that font has -- DejaVu Sans Bold has
// & + - and also the symbols below.
separator = " ♥ ";
// Gap between each name and the centre ornament, mm. split mode only.
name_gap = 6;
// Vertical gap between the names and the subtitle, mm
subtitle_gap = 3;
// 1.0 = the font's own spacing. 1.1 opens the letters up a little.
letter_spacing = 1.0;
// mm added to every letter edge. A stroke thinner than two extrusion widths
// (0.8 mm) prints as a dashed line, and Indic scripts have much thinner strokes
// than a Latin bold at the same size. 0.1-0.2 fixes that without changing font.
// Too much and the counters in a, e, o close up -- check front.png.
stroke_grow = 0;


/* [Text from an SVG -- Bengali, Devanagari, any script OpenSCAD mangles] */
// Path to an SVG whose text has been converted to paths. Replaces BOTH names.
svg_file = "";
// Width the SVG is scaled to, mm. Height follows its aspect ratio.
svg_width = 70;


/* [Plate] */
base_length = 110;
base_width = 32;
base_height = 14;
// mm the top is pulled in on every side, so the plinth tapers like the ones in
// the product photos: wider at the bottom, front face leaning back. The text
// follows the lean. 0 = a straight slab.
taper = 2.5;
// Rounding of the four vertical corners, mm
corner_radius = 3;
// Bevel around the top face, mm. Also what the front face loses at the top.
top_chamfer = 1.2;
// Small bevel at the bottom -- kills the first-layer elephant foot look
bottom_chamfer = 0.6;


/* [Lettering] */
// Which face the line sits on
text_face = "front"; // [front, top]
// true = letters stand proud. false = letters are sunk in as an inlay.
emboss = true;
// How far the letters stand out of (or sink into) the face, mm
relief_height = 0.8;
// Extra depth the coloured glyphs plug INTO the plate. Emboss only.
plug_depth = 0.4;
// Slide the whole line up or down the face, mm (front), or fore/aft (top)
text_v_offset = 0;
// Slide the names AND the centre ornament sideways, mm. The line is centred on
// the ornament, not on the plate, so a long name on one side pushes that way --
// this is the knob for optically re-centring it. The end hearts do not move.
text_h_offset = 0;


/* [Ornaments] */
// The two symbols at the ends of the line. heart/note/star/dot are drawn as
// geometry here; the rest are font glyphs -- see the table further down.
end_ornament = "heart"; // [heart, note, star, dot, none, glyph, fire, sparkles, star_emoji, glow_star, heart_red, two_hearts, sparkle_heart, ring, music, notes, guitar, cake, balloon, gift, party, crown, paw, dog, cat, blossom, rose, sun, moon, rainbow, camera, plane, football, cricket, trophy, grad_cap, baby, clover, diya, lotus, elephant, coffee, book, anchor, snowflake, flower_sym, infinity, star_sym, diamond, spade, club, sun_sym, cross, peace, yin_yang, scissors, om]
// The symbol between the two names
centre_ornament = "note"; // [heart, note, star, dot, none, glyph, fire, sparkles, star_emoji, glow_star, heart_red, two_hearts, sparkle_heart, ring, music, notes, guitar, cake, balloon, gift, party, crown, paw, dog, cat, blossom, rose, sun, moon, rainbow, camera, plane, football, cricket, trophy, grad_cap, baby, clover, diya, lotus, elephant, coffee, book, anchor, snowflake, flower_sym, infinity, star_sym, diamond, spade, club, sun_sym, cross, peace, yin_yang, scissors, om]
end_size = 6.5;
centre_size = 6;
// Distance from each end of the plate to the centre of the end ornament, mm
end_margin = 9;
// Facets used for the curves in an ornament. They are drawn at unit size and
// scaled up afterwards, so $fs would give them five sides -- hence the explicit
// count. 72 is smooth at any plausible ornament size.
ornament_fn = 72;
// Used when an ornament is set to "glyph": any character your font has
ornament_glyph = "♥";
ornament_font = "Segoe UI Symbol";
// The fonts the named glyphs above come from. On a Mac: "Apple Color Emoji".
emoji_font = "Segoe UI Emoji";
symbol_font = "Segoe UI Symbol";
indic_font = "Nirmala UI";


/* [Mounting -- holes in the top for figurine pegs] */
// 0 = no holes
mount_hole_d = 0;
mount_hole_depth = 6;
mount_holes = [[-25, 0], [25, 0]];


/* [Quality] */
$fa = 2;
$fs = 0.35;


/* =====================================================================
   Nothing below here needs editing for a normal job.
   ===================================================================== */

eps = 0.01;

has_svg = (svg_file != "");
two_names = (!has_svg && name_right != "");
has_letters = has_svg || name_left != "" || name_right != "" || subtitle != "";
// one_string carries its own separator inside the text, so the drawn centre
// ornament belongs to the other two modes only.
has_centre = two_names && line_mode != "one_string" && centre_ornament != "none";
has_ornaments = (end_ornament != "none") || has_centre;

// The face loses top_chamfer at each edge, and artwork that runs past that
// bevel hangs over the rounded edge instead of plugging into a flat surface.
// Font size is an em, so this is about 10% conservative -- which is the margin
// you want on a nameplate anyway. It fires at F5, before anything is exported.
face_h = (text_face == "front") ? base_height - 2 * top_chamfer
                                : base_width - 2 * top_chamfer;
block_h = max((subtitle == "") ? name_size
                               : name_size + subtitle_gap + subtitle_size,
              (end_ornament != "none") ? end_size : 0,
              has_centre ? centre_size : 0);
assert(has_svg || block_h <= face_h,
       str("The artwork needs ", block_h, " mm of face but the ", text_face,
           " face only offers ", face_h, " mm. Raise base_height",
           (text_face == "front") ? "" : " / base_width",
           ", or cut name_size / subtitle_size / end_size."));


/* ---------- 2D ornament shapes, all normalised to height 1 ---------- */

module heart_unit() {
    union() {
        translate([-0.26, 0.17]) circle(r = 0.30, $fn = ornament_fn);
        translate([0.26, 0.17]) circle(r = 0.30, $fn = ornament_fn);
        polygon([[-0.545, 0.245], [0.545, 0.245], [0, -0.55]]);
    }
}

// The stem is deliberately fat: at centre_size = 6 the whole glyph is scaled
// by about 5, so 0.16 here is 0.8 mm on the plate -- two extrusion widths, the
// thinnest thing that prints as a solid line rather than a dashed one.
module note_unit() {
    union() {
        // head
        translate([-0.17, -0.34]) rotate(-20) scale([1, 0.78])
            circle(r = 0.24, $fn = ornament_fn);
        // stem
        translate([-0.02, -0.34]) square([0.16, 0.90]);
        // flag
        translate([0.17, 0.40]) rotate(-55) scale([1, 0.45])
            circle(r = 0.27, $fn = ornament_fn);
    }
}

module star_unit(n = 5, ro = 0.5, ri = 0.21) {
    polygon([for (i = [0 : 2 * n - 1])
        let (a = 90 + i * 180 / n, r = (i % 2 == 0) ? ro : ri)
            [r * cos(a), r * sin(a)]]);
}

/* The named glyph ornaments: [name, character, font].

   Every one of these was rendered and confirmed to produce an outline. Colour
   emoji carve as their monochrome layer -- a one-colour silhouette with the
   interior detail lines, not the coloured picture. Widths vary a lot at the
   same height (rose 4.7 mm, infinity 14.0 mm at 7 mm tall), which is what the
   exporter's clearance check is for.

   This file must stay UTF-8. Anything not listed here: set the ornament to
   "glyph" and put the character in ornament_glyph. */
ORNAMENTS = [
    ["fire", "🔥", emoji_font],         ["sparkles", "✨", emoji_font],
    ["star_emoji", "⭐", emoji_font],    ["glow_star", "🌟", emoji_font],
    ["heart_red", "❤️", emoji_font],     ["two_hearts", "💕", emoji_font],
    ["sparkle_heart", "💖", emoji_font], ["ring", "💍", emoji_font],
    ["music", "🎵", emoji_font],        ["notes", "🎶", emoji_font],
    ["guitar", "🎸", emoji_font],       ["cake", "🎂", emoji_font],
    ["balloon", "🎈", emoji_font],      ["gift", "🎁", emoji_font],
    ["party", "🎉", emoji_font],        ["crown", "👑", emoji_font],
    ["paw", "🐾", emoji_font],          ["dog", "🐶", emoji_font],
    ["cat", "🐱", emoji_font],          ["blossom", "🌸", emoji_font],
    ["rose", "🌹", emoji_font],         ["sun", "☀️", emoji_font],
    ["moon", "🌙", emoji_font],         ["rainbow", "🌈", emoji_font],
    ["camera", "📷", emoji_font],       ["plane", "✈️", emoji_font],
    ["football", "⚽", emoji_font],      ["cricket", "🏏", emoji_font],
    ["trophy", "🏆", emoji_font],       ["grad_cap", "🎓", emoji_font],
    ["baby", "👶", emoji_font],         ["clover", "🍀", emoji_font],
    ["diya", "🪔", emoji_font],         ["lotus", "🪷", emoji_font],
    ["elephant", "🐘", emoji_font],     ["coffee", "☕", emoji_font],
    ["book", "📖", emoji_font],         ["anchor", "⚓", emoji_font],
    ["snowflake", "❄", symbol_font],   ["flower_sym", "✿", symbol_font],
    ["infinity", "∞", symbol_font],    ["star_sym", "★", symbol_font],
    ["diamond", "♦", symbol_font],     ["spade", "♠", symbol_font],
    ["club", "♣", symbol_font],        ["sun_sym", "☼", symbol_font],
    ["cross", "✝", symbol_font],       ["peace", "☮", symbol_font],
    ["yin_yang", "☯", symbol_font],    ["scissors", "✂", symbol_font],
    ["om", "ॐ", indic_font],
];

function ornament_entry(kind) =
    let (hits = [for (e = ORNAMENTS) if (e[0] == kind) e])
    len(hits) > 0 ? hits[0] : undef;

// s is the finished height in mm; the width follows the shape's own aspect.
module ornament_2d(kind, s) {
    entry = ornament_entry(kind);
    if (kind == "heart") resize([0, s, 0], auto = true) heart_unit();
    else if (kind == "note") resize([0, s, 0], auto = true) note_unit();
    else if (kind == "star") resize([0, s, 0], auto = true) star_unit();
    else if (kind == "dot") circle(d = s * 0.45);
    // Resized like the others, so end_size always means finished height. An
    // emoji's outline fills far more of its em box than a symbol font's does --
    // at size 8, "fire" came out 12.5 mm tall and ran onto the chamfer.
    else if (kind == "glyph")
        resize([0, s, 0], auto = true)
            text(ornament_glyph, font = ornament_font, size = s,
                 halign = "center", valign = "center");
    else if (!is_undef(entry))
        resize([0, s, 0], auto = true)
            text(entry[1], font = entry[2], size = s,
                 halign = "center", valign = "center");
    else
        assert(kind == "none", str("Unknown ornament: \"", kind, "\". Pick one ",
                                   "from the dropdown, or use \"glyph\"."));
}


/* ---------- the 2D artwork, in face coordinates (x right, y up) ---------- */

// The midpoint of one name's zone, for balanced mode: from the inner edge (the
// centre ornament plus name_gap) to the outer edge (the end ornament's space).
function name_zone() =
    let (inner = name_gap + (has_centre ? centre_size * 0.6 : 0),
         outer = base_length / 2 - (end_ornament == "none"
                                    ? corner_radius + 4
                                    : end_margin + end_size * 0.6 + 2))
    (inner + outer) / 2;

module names_2d() {
    if (has_svg) {
        resize([svg_width, 0, 0], auto = true)
            import(file = svg_file, center = true);
    } else if (two_names && line_mode == "balanced") {
        // Centre each name in the space between the centre ornament and the end
        // ornament on its side. Both halves are the same size by construction,
        // so the composition is symmetric about the plate's middle no matter how
        // long the names are -- no measuring anywhere.
        translate([-name_zone(), 0])
            text(name_left, font = name_font, size = name_size,
                 spacing = letter_spacing, halign = "center", valign = "center");
        translate([name_zone(), 0])
            text(name_right, font = name_font, size = name_size,
                 spacing = letter_spacing, halign = "center", valign = "center");
    } else if (two_names && line_mode == "one_string") {
        // One string, so halign does the centring exactly -- the only way to
        // centre a two-name line live in OpenSCAD 2021, which has no way to
        // measure text.
        text(str(name_left, separator, name_right), font = name_font,
             size = name_size, spacing = letter_spacing,
             halign = "center", valign = "center");
    } else if (two_names) {
        // Right-align the left name and left-align the right name against the
        // centre, so names of any length stay balanced around the ornament
        // without measuring a single glyph.
        translate([-name_gap, 0])
            text(name_left, font = name_font, size = name_size,
                 spacing = letter_spacing, halign = "right", valign = "center");
        translate([name_gap, 0])
            text(name_right, font = name_font, size = name_size,
                 spacing = letter_spacing, halign = "left", valign = "center");
    } else {
        text(name_left, font = name_font, size = name_size,
             spacing = letter_spacing, halign = "center", valign = "center");
    }
}

module letters_2d() {
    if (stroke_grow != 0) offset(delta = stroke_grow) letters_raw_2d();
    else letters_raw_2d();
}

module letters_raw_2d() {
    dy = (subtitle == "") ? 0 : (subtitle_size + subtitle_gap) / 2;
    translate([text_h_offset, dy]) names_2d();
    if (subtitle != "")
        translate([text_h_offset,
                   dy - (name_size + subtitle_gap + subtitle_size) / 2])
            text(subtitle, font = subtitle_font, size = subtitle_size,
                 spacing = letter_spacing, halign = "center", valign = "center");
}

module ornaments_2d() {
    ex = base_length / 2 - end_margin;
    if (end_ornament != "none") {
        translate([-ex, 0]) ornament_2d(end_ornament, end_size);
        translate([ex, 0]) ornament_2d(end_ornament, end_size);
    }
    if (has_centre)
        translate([text_h_offset, 0]) ornament_2d(centre_ornament, centre_size);
}


/* ---------- the plate ---------- */

module rrect(l, w, r) {
    rr = max(r, 0.1);
    offset(r = rr) square([max(l - 2 * rr, eps), max(w - 2 * rr, eps)],
                          center = true);
}

module slab(z, l, w, r) {
    translate([0, 0, z]) linear_extrude(eps) rrect(l, w, r);
}

// Convex hull of four thin cross-sections: a chamfer top and bottom, and the
// taper in between. Cheaper and far more robust than minkowski.
module plate() {
    top_l = base_length - 2 * taper;
    top_w = base_width - 2 * taper;
    hull() {
        slab(0, base_length - 2 * bottom_chamfer, base_width - 2 * bottom_chamfer,
             corner_radius - bottom_chamfer);
        slab(bottom_chamfer, base_length, base_width, corner_radius);
        slab(base_height - top_chamfer, top_l, top_w, corner_radius);
        slab(base_height - eps, top_l - 2 * top_chamfer, top_w - 2 * top_chamfer,
             corner_radius - top_chamfer);
    }
}

module mount_cuts() {
    if (mount_hole_d > 0)
        for (p = mount_holes)
            translate([p[0], p[1], base_height - mount_hole_depth])
                cylinder(d = mount_hole_d, h = mount_hole_depth + 1);
}


/* ---------- putting the artwork on a face ---------- */

// How far the front face leans back, in degrees. The face runs from
// (-base_width/2, 0) at the bottom to (-base_width/2 + taper, base_height) at
// the top, so this is the angle of that line off vertical.
face_tilt = atan(taper / base_height);

// Places 2D children on the chosen face with their local +z pointing out of it.
// On a tapered plinth the front face is a slope, so the artwork is rotated to
// lie in it and offset to meet it at the height the line sits at -- otherwise
// the letters float off the lower half of the face.
module on_face() {
    if (text_face == "front") {
        z = base_height / 2 + text_v_offset;
        translate([0, -(base_width / 2 - taper * z / base_height), z])
            rotate([90 - face_tilt, 0, 0]) children();
    } else {
        translate([0, text_v_offset, base_height]) children();
    }
}

// The 3D solid for a piece of 2D artwork.
//   emboss  : stands relief_height proud, and plug_depth into the plate
//   engrave : fills the pocket, flush with the face. overshoot = true when it
//             is cutting that pocket, so the boolean is never coplanar.
module relief(overshoot = false) {
    on_face()
        if (emboss)
            translate([0, 0, -plug_depth])
                linear_extrude(relief_height + plug_depth) children();
        else
            translate([0, 0, -relief_height])
                linear_extrude(relief_height + (overshoot ? 1 : 0)) children();
}


/* ---------- the three printable parts ---------- */

module base_part() {
    difference() {
        plate();
        if (has_letters) relief(overshoot = true) letters_2d();
        if (has_ornaments) relief(overshoot = true) ornaments_2d();
        mount_cuts();
    }
}

module text_part() {
    if (has_letters) {
        if (emboss) relief() letters_2d();
        else intersection() { relief() letters_2d(); plate(); }
    }
}

module ornaments_part() {
    if (has_ornaments) {
        if (emboss) relief() ornaments_2d();
        else intersection() { relief() ornaments_2d(); plate(); }
    }
}


/* ---------- what gets rendered ---------- */

if (part == "preview") {
    color("#1a1a1a") base_part();
    color("#f5f5f5") text_part();
    color("#d62828") ornaments_part();
} else if (part == "all") {
    union() {
        base_part();
        text_part();
        ornaments_part();
    }
} else if (part == "base") {
    base_part();
} else if (part == "plate") {
    // The plate with no pockets cut in it: a blank plinth, or a base for
    // artwork added elsewhere. NOT what the coloured 3MF uses -- letters
    // overlapping into a solid plate interpenetrate it, and render_3mf.py
    // cannot sort intersecting faces, so the plate renders striped. The
    // pocket-and-plug parts are the ones that survive being looked at.
    difference() {
        plate();
        mount_cuts();
    }
} else if (part == "text") {
    text_part();
} else if (part == "ornaments") {
    ornaments_part();
}
