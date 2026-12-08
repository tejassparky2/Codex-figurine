// name_keychain.scad -- name keychain: plate + raised letters + keyring loop, two colours.
//
// Works in OpenSCAD 2021.01 (the current stable) and newer. With 2023+ / nightly the name is measured with
// textmetrics() and fitted exactly; on 2021 the width is estimated from the character count and the name is
// resize()d to it, so check the F5 preview for long or very narrow names.
//
//   part = "plate"    the body + loop (colour 1)
//   part = "letters"  the raised name on its own (colour 2)
//   part = "all"      both fused, single-colour print
//   part = "preview"  coloured mock-up (default; F5 only -- STL never carries colour)
//
// Export one STL per part with the same parameters, then:
//   python ../scripts/parts_to_3mf.py plate.stl:#1A1A1A letters.stl:#F5F5F5 -o keychain.3mf
// The letters sit ON the plate (they meet on the plane z = plate_t), so the parts touch but never overlap.
// Prints flat, face up, no supports.

part = "preview";  // [preview, plate, letters, all]

/* [Name] */
name = "ALEX";
font = "Liberation Sans:style=Bold";   // any installed font; Indic scripts: "Nirmala UI:style=Bold" (Windows)
text_size = 12;          // MAXIMUM cap height; long names shrink to fit
text_raise = 1.2;        // letters stand this far off the plate (>= 3 layers)
font_grow = 0.15;        // fattens thin strokes; keep every stroke >= 0.45 mm (one 0.4 nozzle line)
text_margin = 2.5;       // clear space between ink and plate edge
text_shift_x = 2;        // nudge right to balance the loop on the left

/* [Plate] */
plate_w = 60;
plate_h = 18;
plate_t = 3.0;           // >= 3 mm or the keychain bends
corner_r = 3.5;

/* [Keyring loop] */
show_ring = true;
ring_outer = 11;
ring_hole = 5;           // >= 4 mm for a split ring; >= 3 mm absolute minimum
ring_overlap = 3;        // loop overlaps the plate so it fuses instead of touching

/* [Colors -- preview only] */
plate_color = "#1A1A1A";
letter_color = "#F5F5F5";

/* [Hidden] */
$fn = 96;

module rounded_rect(w, h, r) offset(r = r) square([w - 2 * r, h - 2 * r], center = true);

module plate_2d() {
    union() {
        rounded_rect(plate_w, plate_h, corner_r);
        if (show_ring) difference() {
            hull() {
                translate([-plate_w / 2 - ring_outer / 2 + ring_overlap, 0]) circle(d = ring_outer);
                translate([-plate_w / 2 + corner_r, 0]) circle(d = ring_outer * 0.8);
            }
            translate([-plate_w / 2 - ring_outer / 2 + ring_overlap, 0]) circle(d = ring_hole);
        }
    }
}

avail_w = plate_w - 2 * (corner_r + text_margin);
avail_h = plate_h - 2 * text_margin;
has_tm = version()[0] >= 2022;
tm = has_tm ? textmetrics(name, size = text_size, font = font, halign = "center", valign = "center") : undef;
ink_w = has_tm ? tm.size.x + 2 * font_grow : len(name) * text_size * 0.72 + 2 * font_grow;   // 0.72 em: bold sans caps
ink_h = has_tm ? tm.size.y + 2 * font_grow : text_size + 2 * font_grow;
fit = min(1, avail_w / ink_w, avail_h / ink_h);
assert(fit > 0.3, str("\"", name, "\" would shrink to ", round(fit * 100), "% -- widen plate_w or shorten the name"));
assert(ring_hole >= 3, "ring_hole under 3 mm will not take a split ring");

module name_2d() {
    translate([text_shift_x, 0])
        if (has_tm)
            scale([fit, fit]) offset(delta = font_grow / fit)
                translate([-(tm.position.x + tm.size.x / 2), -(tm.position.y + tm.size.y / 2)])
                    text(name, size = text_size, font = font, halign = "center", valign = "center");
        else
            resize([ink_w * fit, 0], auto = true) offset(delta = font_grow)
                text(name, size = text_size, font = font, halign = "center", valign = "center");
}

module plate() color(plate_color) linear_extrude(height = plate_t) plate_2d();

module letters()
    color(letter_color) translate([0, 0, plate_t]) linear_extrude(height = text_raise)
        intersection() { name_2d(); rounded_rect(plate_w, plate_h, corner_r); }   // never overhang the edge

if      (part == "plate")   plate();
else if (part == "letters") letters();
else                        { plate(); letters(); }
