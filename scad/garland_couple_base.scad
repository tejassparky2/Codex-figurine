// Figurine display base, fitted to the 150 mm garland couple (Codex/Pixar model,
// Wedding-U1-150mm-reviewed.3mf).
// A low wedge with a flat top for a figurine and a sloped front face carrying
// a name plaque, with an optional heart and an optional matching back face.
// The plaque prints flat and separately, so its lettering comes out crisp in
// a second colour, then drops into a chamfered pocket on the sloped face.
//
// FIT (added 2026-11-19): the couple's real feet were measured from the printed
// mesh. Shallow locating pockets match the bride's sari hem and the groom's
// shoes (cross-section 1.5 mm above the lowest point, +0.4 mm clearance), so the
// couple drops in square, centred and facing the plaque, with a well for glue.
// The base is sized so the couple's whole top-down outline (93.0 x 50.4 mm:
// garland, elbows, sari) sits on the flat top with a margin all round.
//
// show_assembled = false lays the base and plaque out flat, ready to slice.
// show_assembled = true shows the plaque fitted into the base and, in preview,
// a transparent outline of where the couple stands.
//
// Needs a recent OpenSCAD (textmetrics): 2026 nightly or MakerWorld's customizer.

/* [Plaque text] */
// Up to three centred lines. Leave a line empty to hide it.
line1 = "Pretty Little Forever";
line2 = "";
line3 = "";
font1 = "Poppins"; // font
// Font for lines 2 and 3
font2 = "Poppins"; // font
size1 = 6.4;
// Size for lines 2 and 3
size2 = 4;
// Vertical space between lines
line_gap = 2.4;
// Lines shrink to fit the plaque width, keeping this clear margin each side
text_side_margin = 4;
text_raise = 0.85;
// Thickens thin strokes so small text prints cleanly
font_boldening = 0.12;

/* [Heart] */
// A modelled heart after line 1, so it never depends on an emoji glyph
show_heart = true;
heart_width = 7.4;
heart_height = 5.2;
heart_gap = 2.2;

/* [Base] */
// Couple outline is 93.0 mm wide: 100 leaves about 3.5 mm each side (min 99 with min_edge_margin 3)
base_width = 100;
// Couple outline is 50.4 mm deep; flat top = base_depth - face_setback
base_depth = 72;
base_height = 15;
// How far the top of the sloped face is set back from the front edge.
// A larger setback reclines the face and makes the plaque taller.
face_setback = 9;
// Adds a matching sloped face and blank plaque on the back
two_sided = false;

/* [Figurine fit] */
// Shallow pockets shaped like the couple's feet, to locate and glue the figurine
foot_pockets = true;
// Depth of the foot pockets (the hem and shoes curve up about 1.5 mm)
pocket_depth = 1.5;
// Nudge the couple left/right on the flat top (mm, + = right)
figurine_shift_x = 0;
// Nudge the couple forward/back on the flat top (mm, + = back)
figurine_shift_y = 0;
// Smallest allowed gap between the couple's outline and the top edges
min_edge_margin = 3;
// Preview only: transparent outline of the couple on the top face
show_figurine_outline = true;

/* [Colors] */
base_color = "#1F1F1F"; // color
plaque_color = "#1F1F1F"; // color
line1_color = "#FFFFFF"; // color
line2_color = "#E9C46A"; // color
heart_color = "#E63946"; // color

/* [Plaque fit] */
recess_side_margin = 1.5;
recess_top_bottom_margin = 0.7;
recess_depth = 1.7;
recess_chamfer = 0.8;
recess_corner_r = 2.4;
// Gap between plaque and pocket on every side; raise it if the fit is tight
plaque_clearance = 0.35;
plaque_thickness = 1.5;

/* [Preview] */
show_assembled = true;

/* [Hidden] */
$fn = 72;
heart_segments = 120;

// Measured from the couple mesh (mm, figurine coordinates: x = right, y = back,
// origin = centre of the top-down outline). Front of the couple faces -y.
figurine_pockets = [
    [[17.10, -18.10], [16.40, -17.40], [15.60, -15.90], [15.50, -13.50], [15.70, -12.60], [16.40, -11.10], [18.30, -8.40], [19.60, -7.30], [21.70, -6.00], [22.60, -5.10], [24.30, -1.60], [26.40, -0.50], [27.60, -0.20], [28.90, -0.20], [30.50, -0.80], [32.20, -2.00], [33.20, -3.20], [33.50, -4.00], [33.60, -5.80], [33.40, -7.00], [32.70, -8.70], [29.70, -13.10], [28.40, -14.70], [26.70, -16.40], [25.20, -17.50], [23.80, -18.30], [21.60, -19.10], [19.80, -19.20], [18.30, -18.80]],
    [[-30.30, -16.20], [-30.70, -14.00], [-30.60, -11.80], [-32.00, -9.90], [-32.90, -7.50], [-33.00, -4.50], [-32.80, -3.10], [-32.40, -2.00], [-32.80, 0.00], [-32.70, 2.60], [-31.50, 5.20], [-29.70, 7.10], [-28.40, 8.00], [-27.50, 10.30], [-26.60, 11.50], [-25.20, 12.90], [-22.90, 14.10], [-21.60, 14.40], [-19.00, 14.20], [-17.40, 15.50], [-16.30, 16.10], [-14.10, 16.70], [-12.70, 16.70], [-11.20, 16.40], [-9.80, 15.80], [-9.10, 15.30], [-7.70, 13.70], [-7.30, 13.50], [-4.80, 13.60], [-3.30, 13.20], [-1.90, 12.40], [-0.60, 11.20], [0.60, 8.80], [0.80, 6.50], [3.40, 4.20], [4.30, 2.20], [5.10, 1.60], [6.10, 1.80], [8.80, 4.70], [10.80, 6.10], [16.10, 8.30], [18.20, 8.80], [19.90, 8.80], [21.70, 8.20], [23.30, 6.70], [24.20, 4.80], [24.40, 2.60], [24.00, 1.30], [23.10, -0.40], [20.80, -1.50], [18.10, -1.90], [14.90, -4.90], [11.90, -6.30], [10.90, -6.60], [9.20, -6.60], [7.80, -6.20], [7.10, -5.80], [6.30, -5.00], [5.00, -2.90], [4.60, -2.70], [3.60, -2.90], [2.90, -3.60], [2.70, -4.20], [3.30, -5.80], [3.20, -8.60], [2.80, -9.40], [2.50, -10.70], [1.90, -11.40], [1.20, -11.70], [-0.60, -13.00], [-0.90, -13.70], [-0.60, -14.60], [-0.60, -15.60], [-1.10, -17.20], [-2.10, -18.50], [-3.90, -19.50], [-5.30, -19.90], [-6.70, -19.90], [-8.10, -19.40], [-8.80, -19.40], [-9.20, -19.60], [-10.60, -21.20], [-12.20, -22.10], [-14.00, -22.60], [-15.40, -22.60], [-17.60, -21.90], [-20.00, -20.10], [-20.70, -20.10], [-22.20, -20.70], [-23.80, -20.70], [-25.50, -20.30], [-28.00, -19.00], [-29.10, -17.90]]
];
figurine_outline = [
    [[-45.70, -5.50], [-46.50, -1.10], [-46.50, 3.90], [-45.60, 7.10], [-43.50, 10.80], [-40.80, 13.20], [-28.50, 20.00], [-25.60, 20.60], [-21.30, 20.60], [-17.70, 19.70], [-10.10, 15.50], [-7.70, 13.30], [-4.80, 13.20], [-1.50, 12.10], [0.40, 13.20], [1.90, 16.20], [4.50, 19.20], [9.20, 22.60], [18.30, 25.10], [26.80, 25.00], [33.50, 22.40], [41.20, 15.90], [45.20, 9.60], [46.50, 4.90], [46.50, -0.30], [45.00, -5.10], [40.10, -11.10], [38.30, -14.50], [31.40, -20.40], [26.40, -21.60], [18.50, -21.90], [14.90, -20.40], [11.20, -20.60], [9.10, -19.00], [0.90, -17.20], [-0.70, -17.60], [-2.00, -18.90], [-4.00, -24.10], [-6.30, -25.30], [-11.20, -24.10], [-14.50, -24.90], [-18.30, -24.90], [-21.50, -24.00], [-25.70, -21.40], [-28.90, -21.40], [-32.80, -20.30], [-42.10, -12.20], [-44.30, -9.10]]
];

// The couple's outline is centred on the flat top (between the slope and the back).
top_front_y = -base_depth / 2 + face_setback;
top_back_y = two_sided ? base_depth / 2 - face_setback : base_depth / 2;
figurine_x = figurine_shift_x;
figurine_y = (top_front_y + top_back_y) / 2 + figurine_shift_y;
outline_pts = [for (p = figurine_outline) for (q = p) q];
outline_min = [min([for (q = outline_pts) q[0]]), min([for (q = outline_pts) q[1]])];
outline_max = [max([for (q = outline_pts) q[0]]), max([for (q = outline_pts) q[1]])];

slope_len = sqrt(face_setback * face_setback + base_height * base_height);
recess_w = base_width - 2 * recess_side_margin;
recess_h = slope_len - 2 * recess_top_bottom_margin;
inner_recess_w = recess_w - 2 * recess_chamfer;
inner_recess_h = recess_h - 2 * recess_chamfer;
inner_corner_r = recess_corner_r - recess_chamfer;
plaque_w = inner_recess_w - 2 * plaque_clearance;
plaque_h = inner_recess_h - 2 * plaque_clearance;
plaque_corner_r = inner_corner_r - plaque_clearance;

// [text, size, font, colour] for each visible line, top to bottom.
lines = [
    for (l = [[line1, size1, font1, line1_color],
              [line2, size2, font2, line2_color],
              [line3, size2, font2, line2_color]])
        if (l[0] != "") l
];
metrics = [
    for (l = lines)
        textmetrics(l[0], size = l[1], font = l[2], halign = "center", valign = "center")
];
heart_space = show_heart ? heart_gap + heart_width : 0;
max_text_w = plaque_w - 2 * text_side_margin;
// Line 1 shares its row with the heart, so it gets less width.
scales = [
    for (i = [0 : len(lines) - 1])
        let(avail = max_text_w - (i == 0 ? heart_space : 0),
            ink_w = metrics[i].size.x + 2 * font_boldening)
        min(1, avail / ink_w)
];
inks = [for (i = [0 : len(lines) - 1]) metrics[i].size.y * scales[i]];
block_h = sum(inks) + line_gap * (len(lines) - 1);
row_y = [
    for (i = [0 : len(lines) - 1])
        block_h / 2 - sum([for (j = [0 : i]) inks[j]]) - line_gap * i + inks[i] / 2
];

function sum(v) = len(v) == 0 ? 0 : v[0] + sum([for (i = [1 : 1 : len(v) - 1]) v[i]]);

assert(len(lines) > 0, "Set at least one of line1, line2 or line3.");
assert(plaque_w > 0 && plaque_h > 0 && plaque_corner_r > 0,
       "The plaque has no room: enlarge the base or reduce the recess margins and chamfer.");
assert(block_h <= plaque_h - 1,
       str("The text is ", block_h, "mm tall but the plaque is only ", plaque_h,
           "mm. Reduce the text sizes or line_gap, or raise face_setback/base_height."));
assert(figurine_x + outline_min[0] >= -base_width / 2 + min_edge_margin
       && figurine_x + outline_max[0] <= base_width / 2 - min_edge_margin,
       str("The couple (", outline_max[0] - outline_min[0], " mm wide) overhangs the sides: raise base_width or reduce figurine_shift_x."));
assert(figurine_y + outline_min[1] >= top_front_y + min_edge_margin
       && figurine_y + outline_max[1] <= top_back_y - min_edge_margin,
       str("The couple (", outline_max[1] - outline_min[1], " mm deep) does not fit the flat top (",
           top_back_y - top_front_y, " mm): raise base_depth or reduce face_setback/figurine_shift_y."));
assert(pocket_depth < base_height - 2, "pocket_depth is too deep for this base_height.");

module rounded_rectangle(w, h, r) {
    offset(r = r) square([w - 2 * r, h - 2 * r], center = true);
}

// Wedge body with a sloped plaque face at the front, and at the back too
// when two_sided is on.
module wedge() {
    x0 = -base_width / 2; x1 = base_width / 2;
    yf = -base_depth / 2; yb = base_depth / 2;
    yft = yf + face_setback;
    ybt = two_sided ? yb - face_setback : yb;
    polyhedron(
        points = [[x0, yf, 0], [x1, yf, 0], [x1, yb, 0], [x0, yb, 0],
                  [x0, yft, base_height], [x1, yft, base_height],
                  [x1, ybt, base_height], [x0, ybt, base_height]],
        faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5],
                 [2, 3, 7, 6], [3, 0, 4, 7]]
    );
}

// Local axes on a sloped face: X = across, Y = up the face, Z = into the base.
// side = -1 is the front; side = 1 is the back.
module on_face(side = -1, start_outward = 0) {
    center_y = side * (base_depth / 2 - face_setback / 2);
    out_y = side * base_height / slope_len;
    out_z = face_setback / slope_len;
    up_y = -side * face_setback / slope_len;
    up_z = base_height / slope_len;
    multmatrix([
        [1, 0, 0, 0],
        [0, up_y, -out_y, center_y + start_outward * out_y],
        [0, up_z, -out_z, base_height / 2 + start_outward * out_z],
        [0, 0, 0, 1]
    ]) children();
}

// The tapered entry avoids a sharp, unsupported lip at the top of the pocket.
module chamfered_recess_cutter() {
    hull() {
        translate([0, 0, -0.10]) linear_extrude(height = 0.10)
            rounded_rectangle(recess_w, recess_h, recess_corner_r);
        translate([0, 0, recess_chamfer]) linear_extrude(height = 0.02)
            rounded_rectangle(inner_recess_w, inner_recess_h, inner_corner_r);
    }
    translate([0, 0, recess_chamfer])
        linear_extrude(height = recess_depth - recess_chamfer + 0.15)
            rounded_rectangle(inner_recess_w, inner_recess_h, inner_corner_r);
}

// Where the couple stands, in base coordinates.
module at_figurine() {
    translate([figurine_x, figurine_y, 0]) children();
}

module foot_pocket_cutter() {
    at_figurine()
        translate([0, 0, base_height - pocket_depth])
            linear_extrude(height = pocket_depth + 0.2)
                for (p = figurine_pockets) polygon(p);
}

module recessed_base() {
    color(base_color) difference() {
        wedge();
        on_face(-1) chamfered_recess_cutter();
        if (two_sided) on_face(1) chamfered_recess_cutter();
        if (foot_pockets) foot_pocket_cutter();
    }
}

// Smooth, font-independent heart, centred on the origin.
module heart_2d(w, h) {
    scale([w / 32, h / 30])
        translate([0, 2])
            polygon([
                for (i = [0 : heart_segments])
                    let(a = 360 * i / heart_segments)
                    [16 * pow(sin(a), 3),
                     13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a)]
            ]);
}

// One line of text centred on its ink rather than the font's nominal box.
module line_2d(i) {
    m = metrics[i];
    offset(delta = font_boldening)
        scale([scales[i], scales[i]])
            translate([-(m.position.x + m.size.x / 2), -(m.position.y + m.size.y / 2)])
                text(lines[i][0], size = lines[i][1], font = lines[i][2],
                     halign = "center", valign = "center");
}

module plaque_artwork(with_text = true, with_heart = true) {
    for (i = [0 : len(lines) - 1]) {
        // The heart sits after line 1; the pair is centred together.
        row_w = metrics[i].size.x * scales[i] + (i == 0 ? heart_space : 0);
        line_x = i == 0 ? -row_w / 2 + metrics[i].size.x * scales[i] / 2 : 0;
        if (with_text)
        color(lines[i][3])
            translate([line_x, row_y[i]])
                linear_extrude(height = text_raise) line_2d(i);
        if (i == 0 && show_heart && with_heart)
            color(heart_color)
                translate([row_w / 2 - heart_width / 2, row_y[0]])
                    linear_extrude(height = text_raise) heart_2d(heart_width, heart_height);
    }
}

module plaque_plate() {
    linear_extrude(height = plaque_thickness)
        rounded_rectangle(plaque_w, plaque_h, plaque_corner_r);
}

module installed_plaques() {
    color(plaque_color) on_face(-1, start_outward = 0.05) plaque_plate();
    on_face(-1, start_outward = 0.08)
        mirror([0, 0, 1]) plaque_artwork();
    if (two_sided)
        color(plaque_color) on_face(1, start_outward = 0.05) plaque_plate();
}

// Flat, separate print layout: the lettered front plaque, plus a blank back
// plaque when two_sided is on.
module loose_plaques() {
    front_y = -base_depth / 2 - plaque_h / 2 - 10;
    translate([0, front_y, 0]) {
        color(plaque_color) plaque_plate();
        translate([0, 0, plaque_thickness]) plaque_artwork();
    }
    if (two_sided)
        color(plaque_color)
            translate([0, base_depth / 2 + plaque_h / 2 + 10, 0]) plaque_plate();
}

// Preview-only ghost of the couple's top-down outline (not exported).
module figurine_outline_guide() {
    %at_figurine() translate([0, 0, base_height + 0.05])
        linear_extrude(height = 0.6)
            difference() {
                for (p = figurine_outline) polygon(p);
                offset(delta = -0.8) for (p = figurine_outline) polygon(p);
            }
}

// export_part (set from the command line) renders one colour at a time in the
// flat print layout, so each filament reaches the slicer as its own mesh:
//   "base", "plate", "text", "heart". "all" (default) is the normal model.
export_part = "all";
front_plaque_y = -base_depth / 2 - plaque_h / 2 - 10;

if (export_part == "base") recessed_base();
else if (export_part == "plate") translate([0, front_plaque_y, 0]) plaque_plate();
else if (export_part == "text")
    translate([0, front_plaque_y, plaque_thickness]) plaque_artwork(true, false);
else if (export_part == "heart")
    translate([0, front_plaque_y, plaque_thickness]) plaque_artwork(false, true);
else {
    recessed_base();
    if (show_assembled) {
        installed_plaques();
        if (show_figurine_outline) figurine_outline_guide();
    } else loose_plaques();
}
