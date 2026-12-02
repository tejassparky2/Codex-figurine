// Name keychain: black plate, raised letters, keyring loop.
// The figurine is a separate printed part that glues on top of the lettering.
//
// The name AUTO-FITS the plate via textmetrics(), so changing it to a longer
// or shorter name needs no other edits -- it shrinks to stay inside the margin
// and never runs off the edge. text_size is therefore a MAXIMUM, not a fixed
// size: a short name prints at that size, a long one shrinks below it.
// Needs OpenSCAD 2023+ for textmetrics().
//
//   part="plate"    black body, keyring loop, no lettering
//   part="letters"  the raised name on its own, for the second filament
//   part="all"      both fused, for a single-colour print
//   part="preview"  coloured mock-up (default)
//
// Printing: both parts lie flat on the plate and print face-up, so the letter
// tops come out clean. Load plate.stl, then Add part > letters.stl, and assign
// a filament to each -- as parts of one object they stay registered.

part = "preview";  // [preview,plate,letters,all]

/* [Name] */
name = "MANYA";
font = "Arial:style=Bold"; // font
text_size = 14;   // maximum; the name shrinks to fit
// How far the letters stand off the plate
text_raise = 1.6;
// Thickens thin strokes so small lettering prints cleanly
font_boldening = 0.15;
// Nudge the name if it sits off-centre once the ring is accounted for
text_shift_x = 2;
// Clear space kept between the lettering and the plate edge
text_margin = 2.5;

/* [Plate] */
plate_w = 70;
plate_h = 20;
plate_t = 4;
corner_r = 3.5;

/* [Keyring loop] */
show_ring = true;
ring_outer = 11;
ring_hole = 5;
// How far the loop overlaps the plate, so it fuses rather than just touching
ring_overlap = 3;

/* [Colors] */
plate_color = "#1A1A1A";  // color
letter_color = "#D42026"; // color

/* [Hidden] */
$fn = 96;

module rounded_rect(w, h, r) {
    offset(r = r) square([w - 2 * r, h - 2 * r], center = true);
}

// Plate outline plus the ring, as one 2D shape so they fuse into one body.
module plate_2d() {
    union() {
        rounded_rect(plate_w, plate_h, corner_r);
        if (show_ring)
            difference() {
                hull() {
                    translate([-plate_w / 2 - ring_outer / 2 + ring_overlap, 0])
                        circle(d = ring_outer);
                    translate([-plate_w / 2 + corner_r, 0])
                        circle(d = ring_outer * 0.8);
                }
                translate([-plate_w / 2 - ring_outer / 2 + ring_overlap, 0])
                    circle(d = ring_hole);
            }
    }
}

// Auto-fit: measure the name's actual ink, then scale it to sit inside the
// plate with text_margin clear all round. Centred on the INK, not the font's
// nominal box, so letters without descenders are not pushed high.
tm       = textmetrics(name, size = text_size, font = font,
                       halign = "center", valign = "center");
avail_w  = plate_w - 2 * (corner_r + text_margin);
avail_h  = plate_h - 2 * (corner_r + text_margin) + 2 * corner_r;
ink_w    = tm.size.x + 2 * font_boldening;
ink_h    = tm.size.y + 2 * font_boldening;
fit      = min(1, avail_w / ink_w, avail_h / ink_h);

assert(fit > 0.25,
       str("\"", name, "\" would have to shrink to ", fit * 100,
           "% to fit a ", plate_w, " x ", plate_h,
           " plate. Widen plate_w or shorten the name."));

module name_2d() {
    translate([text_shift_x, 0])
        scale([fit, fit])
            offset(delta = font_boldening / fit)
                translate([-(tm.position.x + tm.size.x / 2),
                           -(tm.position.y + tm.size.y / 2)])
                    text(name, size = text_size, font = font,
                         halign = "center", valign = "center");
}

module plate() {
    color(plate_color) linear_extrude(height = plate_t) plate_2d();
}

// Letters sit ON the plate, so there are no pockets to cut and no chance of a
// gap: the two parts meet on a flat plane at z = plate_t.
module letters() {
    color(letter_color)
        translate([0, 0, plate_t])
            linear_extrude(height = text_raise)
                intersection() {
                    name_2d();
                    rounded_rect(plate_w, plate_h, corner_r);  // never overhang the edge
                }
}

if      (part == "plate")   plate();
else if (part == "letters") letters();
else if (part == "all")     { plate(); letters(); }
else                        { plate(); letters(); }
