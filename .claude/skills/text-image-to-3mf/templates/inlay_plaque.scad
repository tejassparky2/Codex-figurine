// inlay_plaque.scad -- the POCKET + PLUG pattern for any flat multi-colour object (plaque, sign, dial, coaster).
//
// Every coloured element is cut out of the body as a pocket and emitted again as a plug that fills it exactly, both
// from the SAME 2D shape. Then the parts share faces, never overlap, and their volumes add up to the fused body --
// that sum is the test (see ../SKILL.md). A raised inlay (plug taller than the pocket) reads crisp from the side.
//
//   part = "body" | "ink" | "accent" | "all" | "preview"
// Export each part to STL with the same parameters, then
//   python ../scripts/parts_to_3mf.py body.stl:#1A1A1A ink.stl:#F5F5F5 accent.stl:#D62828 -o plaque.3mf
// Prints flat, face up: no supports, and the letter tops come out clean.

part = "preview";  // [preview, body, ink, accent, all]

/* [Text] */
line1 = "HELLO";
line2 = "";                 // empty = one line
font = "Liberation Sans:style=Bold";
size1 = 10;
size2 = 6;
line_gap = 4;
grow = 0.1;                 // fattens strokes; every stroke must stay >= 0.45 mm

/* [Body] */
w = 100;
h = 40;
t = 4;
corner_r = 4;
chamfer = 0.8;              // top edge chamfer; ink must stay inside the flat top
margin = 4;                 // keep ink this far from the edge (corner radius + chamfer + a bit)

/* [Inlay] */
pocket = 1.0;               // depth cut into the body (>= 3 layers)
raise = 0.6;                // plug stands proud by this much (0 = flush)

/* [Accent shape: a simple bar under the text; replace with import("logo.svg") if you have one] */
show_accent = true;
accent_w = 50;
accent_h = 1.6;

/* [Hidden] */
$fn = 64;

module rr(w, h, r) offset(r = r) square([w - 2 * r, h - 2 * r], center = true);

module ink_2d() {
    two = line2 != "";
    y1 = two ? (size2 + line_gap) / 2 : 0;
    offset(delta = grow) {
        translate([0, y1]) text(line1, size = size1, font = font, halign = "center", valign = "center");
        if (two) translate([0, y1 - (size1 + size2) / 2 - line_gap]) text(line2, size = size2, font = font,
                                                                           halign = "center", valign = "center");
    }
}
module accent_2d() if (show_accent) translate([0, -h / 2 + margin + accent_h]) square([accent_w, accent_h], center = true);

module body_solid()
    hull() {
        linear_extrude(t - chamfer) rr(w, h, corner_r);
        linear_extrude(t) rr(w - 2 * chamfer, h - 2 * chamfer, max(0.1, corner_r - chamfer));
    }

module plug(s2) translate([0, 0, t - pocket]) linear_extrude(pocket + raise) intersection() {
    s2(); rr(w - 2 * margin, h - 2 * margin, 1); }

module body() difference() {
    body_solid();
    translate([0, 0, t - pocket]) linear_extrude(pocket + 1) { ink_2d(); accent_2d(); }
}
module ink() translate([0, 0, t - pocket]) linear_extrude(pocket + raise) ink_2d();
module accent() translate([0, 0, t - pocket]) linear_extrude(pocket + raise) accent_2d();

if      (part == "body")   body();
else if (part == "ink")    ink();
else if (part == "accent") accent();
else if (part == "all")    union() { body(); ink(); accent(); }
else { color("#1A1A1A") body(); color("#F5F5F5") ink(); color("#D62828") accent(); }
