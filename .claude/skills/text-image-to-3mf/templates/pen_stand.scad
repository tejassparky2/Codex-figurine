// pen_stand.scad -- hexagonal (or n-sided) pen / brush cup with a name inlaid on the front face. Two colours.
//
//   part = "body" | "ink" | "all" | "preview"
// Export body and ink with the same parameters, then
//   python ../scripts/parts_to_3mf.py body.stl:#1A1A1A ink.stl:#F5F5F5 -o pen_stand.3mf
// Prints upright, open end up, no supports: walls are vertical, the floor is flat on the plate. The name is a
// pocket + plug inlay on a FLAT face (text on a flat face stays crisp; on a curve it needs bending, see Blender route).
// Note: an upright inlay means a colour change on every layer the name spans (time, purge). Keep the name short and
// low, or use a raise of 0 and a darker body for a cheaper print.

part = "preview";  // [preview, body, ink, all]

/* [Name] */
name = "PENS";
font = "Liberation Sans:style=Bold";
text_size = 12;          // max cap height; shrinks to fit the face
grow = 0.12;             // fattens strokes (>= 0.45 mm each)
text_z = 0.5;            // vertical position of the name, fraction of the height
vertical = false;        // true: letters stacked down the face (long names on a tall cup)

/* [Cup] */
sides = 6;               // 6 = hexagon; 8 = octagon; 64 = round (the name then needs a flat: keep >= 6)
across_flats = 78;       // mm between opposite flat faces
height = 100;
wall = 2.4;              // >= 3 lines of a 0.4 nozzle
floor_t = 3;
dividers = true;         // a cross inside to keep pens upright
divider_t = 1.6;
divider_h = 60;

/* [Inlay] */
pocket = 0.8;            // cut into the wall (keep < wall - 1.2)
raise = 0.6;             // plug stands proud by this much (0 = flush)

/* [Colors -- preview only] */
body_color = "#1A1A1A";
ink_color = "#F5F5F5";

/* [Hidden] */
$fn = 64;
R = across_flats / 2 / cos(180 / sides);          // circumradius
face_w = 2 * R * sin(180 / sides);                 // width of one flat face
margin = 4;
assert(pocket < wall - 1.2, "pocket too deep for the wall: keep at least 1.2 mm of wall behind the letters");

module prism(r, h) rotate([0, 0, 90 + 180 / sides]) cylinder(r = r, h = h, $fn = sides);   // a flat faces -y

has_tm = version()[0] >= 2022;
tm = has_tm ? textmetrics(name, size = text_size, font = font, halign = "center", valign = "center") : undef;
n_ch = len(name);
ink_w = vertical ? text_size * 0.8 : (has_tm ? tm.size.x : n_ch * text_size * 0.72);
ink_h = vertical ? n_ch * text_size * 1.35 : (has_tm ? tm.size.y : text_size);
fit = min(1, (face_w - 2 * margin) / ink_w, (height - floor_t - 2 * margin) / ink_h);
assert(fit > 0.3, str("\"", name, "\" would shrink to ", round(fit * 100), "% -- shorten it or set vertical = true"));

module name_2d()
    offset(delta = grow)
        if (vertical)
            for (i = [0 : n_ch - 1])
                translate([0, (n_ch - 1) / 2 * text_size * 1.35 * fit - i * text_size * 1.35 * fit])
                    text(name[i], size = text_size * fit, font = font, halign = "center", valign = "center");
        else if (has_tm)
            scale(fit) translate([-(tm.position.x + tm.size.x / 2), -(tm.position.y + tm.size.y / 2)])
                text(name, size = text_size, font = font, halign = "center", valign = "center");
        else
            resize([ink_w * fit, 0], auto = true) text(name, size = text_size, font = font, halign = "center", valign = "center");

// the name stood up on the front face (-y), extruded from depth d1 inside the wall to d2 outside
module name_3d(d_in, d_out)
    translate([0, -across_flats / 2 + d_in, floor_t + (height - floor_t) * text_z])
        rotate([90, 0, 0]) linear_extrude(d_in + d_out) name_2d();

module shell() difference() {
    prism(R, height);
    translate([0, 0, floor_t]) prism(R - wall / cos(180 / sides), height);
}
module divs() if (dividers) intersection() {
    prism(R - wall / cos(180 / sides) + 0.01, floor_t + divider_h);
    union() for (a = [0, 90]) rotate([0, 0, a + 45]) translate([0, 0, floor_t + divider_h / 2])
        cube([2 * R, divider_t, divider_h], center = true);
}

module body() difference() { union() { shell(); divs(); } name_3d(pocket, 1); }
module ink() name_3d(pocket, raise);

if      (part == "body") body();
else if (part == "ink")  ink();
else if (part == "all")  union() { body(); ink(); }
else { color(body_color) body(); color(ink_color) ink(); }
