// ---------------------------------------------------------------------------
// porsche_clock.scad -- a 911-tachometer wall clock
//
// A round gauge dial in the style of a classic air-cooled rev counter, turned
// into a 12-hour clock. Prints flat on the bed, no supports, no overhangs.
//
// Deliberately carries NO crest and NO wordmark -- those are trademarks. The
// silhouette and the gauge styling are the design.
//
// Colours work the way scad/figurine_base.scad does: every coloured element is
// a POCKET cut into the dial and a PLUG that fills it exactly, both from the
// same boolean, so the parts register with no gap and no overlap.
//
//   part="dial"    the black body, with a pocket under every coloured element
//   part="markers" hour numerals, minute ticks, centre ring   (white)
//   part="redline" the tachometer redline arc                 (red)
//   part="badge"   the 911 silhouette at six o'clock          (silver)
//   part="hands"   hour, minute and second hands, laid flat
//   part="all"     dial+markers+redline+badge fused, single colour
//   part="preview" coloured mock-up on screen (default)
// ---------------------------------------------------------------------------

part = "preview";  // [preview,dial,markers,redline,badge,hands,all]

/* [Dial] */
dia        = 220;   // outer diameter, mm
thick      = 4.0;   // dial thickness -- keep <= 4.8 so standard movements fit
inlay      = 1.2;   // depth of the coloured inlays, mm
bezel_w    = 9;     // raised outer bezel width, mm
bezel_h    = 3.0;   // how far the bezel stands proud, mm

/* [Movement] */
shaft_hole = 9.6;   // 3/8 inch clearance for a 7.9 mm shaft
boss_dia   = 26;    // centre ring diameter
boss_ring  = 3.0;   // its stroke width

/* [Chapter ring] */
num_size   = 17;    // hour numeral height, mm
num_font   = "Arial:style=Bold";
num_r      = 76;    // radius the numerals sit on
tick_r     = 96;    // outer radius of the minute ticks
tick_minor = 5;     // minute tick length
tick_major = 11;    // 5-minute tick length
tick_w     = 1.8;   // minute tick width
tick_w_maj = 3.2;   // 5-minute tick width

/* [Redline] */
redline_from = 1;   // clock position where the redline starts
redline_to   = 3;   // ...and ends
redline_rout = 99;  // outer radius
redline_w    = 6;   // band width

/* [Badge] */
// OFF by default. The built-in outline below is a generic sports-car profile
// and it is NOT good enough to print -- five rewrites did not make it read as a
// 911. Do not ship it as one. Instead drop a real side-profile SVG in here:
//   badge_svg = "911.svg";   badge = true;
// The SVG is scaled to badge_len and inlaid like every other coloured element.
badge      = false;
badge_svg  = "";    // path to an SVG outline; empty = use the built-in shape
badge_len  = 78;    // silhouette length, mm
badge_y    = -36;   // its centre height on the dial (negative = below middle)

/* [Index] */
index_12   = true;  // red index wedge at twelve, the way a rev counter marks TDC
index_w    = 13;     // width at the rim, mm
index_len  = 15;    // how far it reaches in, mm

/* [Back] */
keyhole    = true;  // keyhole hanger slot on the back
key_y      = 86;    // how far above centre the hanger sits
flush_ring = false; // rear ring so the clock hangs flush (adds height)
ring_h     = 17;

/* [Hands] */
hand_hour_len = 62;
hand_min_len  = 92;
hand_sec_len  = 96;
hand_thick    = 2.4;
hub_hour      = 5.6;  // MEASURE YOUR MOVEMENT -- hour tube outside diameter
hub_min       = 3.2;  // minute shaft across the flats
hub_sec       = 1.3;  // second pin

$fn = 160;

// --- the 911 side profile ---------------------------------------------------
// Built from points, not traced art. Units are percent-of-length so the
// proportions hold at any scale: a 4.2 m car, 1.31 m tall, on 0.63 m wheels.
// The 911 cues, in order along the car: short front overhang; the nose dipping
// between two standing headlight crowns; a steep screen; the roof peaking just
// behind the front wheel; then one unbroken fastback slope to a tail that sits
// HIGHER than the nose, because the engine is behind the rear axle.
body_pts = [
  [  4,  7.4], [  0, 10.2], [  1, 14.2], [  4, 16.6],               // bumper, then up
  [ 10, 17.4], [ 15, 17.0],                                         // headlight crown
  [ 21, 16.2], [ 27, 16.0], [ 32, 16.6],                            // the bonnet dip
  [ 37, 18.8], [ 42, 22.4], [ 47, 25.8], [ 52, 27.9],               // windscreen
  [ 58, 28.6], [ 64, 28.2],                                         // roof
  [ 71, 26.8], [ 78, 24.6], [ 85, 22.0], [ 91, 19.6],               // fastback
  [ 96, 18.0], [ 99, 17.0], [100, 14.0], [ 99, 10.4],               // tail, high
  [ 95,  8.2], [ 88,  7.4], [ 76,  7.0], [ 60,  6.8], [ 44,  6.8],
  [ 30,  7.0], [ 18,  7.2]
];
wheel_f     = [22, 7.6];
wheel_r     = [78, 7.6];
wheel_r_out = 7.6;   // tyre radius -- 0.48x body height, as on the real car
wheel_r_in  = 3.7;   // rim cut

// Hulls of circles, not a traced outline: the 911 is all continuous curvature,
// and a hull gives that for free. Three masses -- the lower body, the cabin
// that peaks behind the front axle, and the fastback that runs from the cabin
// to a tail sitting higher than the nose.
module car_profile() {
  difference() {
    union() {
      difference() {
        hull() {                       // ONE arc, nose to tail, peaking at x=52
          translate([  7, 12.0]) circle(r = 5.0);
          translate([ 18, 14.0]) circle(r = 6.0);   // front wing crown
          translate([ 34, 16.0]) circle(r = 8.0);
          translate([ 52, 17.0]) circle(r = 11.0);  // roof
          translate([ 68, 16.0]) circle(r = 10.0);
          translate([ 84, 14.0]) circle(r = 7.5);   // fastback
          translate([ 95, 13.0]) circle(r = 5.0);
        }
        // scoop the bonnet down between the front wing and the screen -- the
        // dip between the headlights is the line that says 911
        translate([27, 31.5]) circle(r = 13.0);
      }
      translate(wheel_f) circle(r = wheel_r_out);
      translate(wheel_r) circle(r = wheel_r_out);
    }
    translate(wheel_f) circle(r = wheel_r_in);
    translate(wheel_r) circle(r = wheel_r_in);
    translate([-10, -20]) square([130, 20]);   // keep it above the ground line
  }
}

module badge_2d() {
  if (badge_svg != "")
    scale(badge_len / 100) translate([-50, -15]) import(badge_svg, center = false);
  else
    scale(badge_len / 100) translate([-50, -15]) car_profile();
}

module badge_at() { if (badge) translate([0, badge_y]) badge_2d(); }

module index_2d() {
  if (index_12)
    translate([0, tick_r])
      polygon([[-index_w / 2, 0], [index_w / 2, 0], [0, -index_len]]);
}

// --- chapter ring -----------------------------------------------------------
module tick(i) {
  major = (i % 5 == 0);
  len   = major ? tick_major : tick_minor;
  w     = major ? tick_w_maj : tick_w;
  rotate([0, 0, -i * 6])
    translate([-w / 2, tick_r - len]) square([w, len]);
}

module ticks_2d() { for (i = [0:59]) tick(i); }

module numerals_2d() {
  for (h = [1:12]) {
    a = h * 30;                       // 12 at the top, running clockwise
    translate([num_r * sin(a), num_r * cos(a)])
      text(str(h), size = num_size, font = num_font,
           halign = "center", valign = "center");
  }
}

module boss_2d() {
  difference() {
    circle(d = boss_dia);
    circle(d = boss_dia - 2 * boss_ring);
  }
}

module markers_2d() { ticks_2d(); numerals_2d(); boss_2d(); }

// --- redline ----------------------------------------------------------------
module wedge(a_from, a_to) {
  // a sector of a big disc, between two clock-face angles
  step = (a_to - a_from) / 8;
  pts  = concat([[0, 0]],
                [for (k = [0:8]) let (a = a_from + k * step)
                   [2 * dia * sin(a), 2 * dia * cos(a)]]);
  polygon(pts);
}

module redline_arc() {
  intersection() {
    difference() {
      circle(r = redline_rout);
      circle(r = redline_rout - redline_w);
    }
    wedge(redline_from * 30, redline_to * 30);
  }
}

// The red band and the white scale overlap geometrically. They must not both
// claim the same volume or the slicer picks one arbitrarily, so the red is cut
// back around the ticks -- which is also how a real tachometer scale reads: the
// white graduations run straight through the redline band.
module redline_raw() { redline_arc(); index_2d(); }
module redline_2d()  { difference() { redline_raw(); markers_2d(); } }

module inlay_2d() { markers_2d(); redline_raw(); badge_at(); }

// --- solids -----------------------------------------------------------------
module plug() { translate([0, 0, thick - inlay]) linear_extrude(inlay) children(); }

module keyhole_cut() {
  translate([0, key_y, -1]) {
    cylinder(d = 9, h = 2.6);
    translate([-2.2, 0, 0]) cube([4.4, 11, 2.6]);
    translate([0, 11, 0]) cylinder(d = 4.4, h = 2.6);
  }
}

module dial_body(cut_inlays = true) {
  difference() {
    union() {
      cylinder(d = dia, h = thick);
      difference() {                                   // raised outer bezel
        cylinder(d = dia, h = thick + bezel_h);
        translate([0, 0, -1])
          cylinder(d = dia - 2 * bezel_w, h = thick + bezel_h + 2);
      }
      if (flush_ring)
        translate([0, 0, -ring_h])
          difference() {
            cylinder(d = dia, h = ring_h);
            translate([0, 0, -1]) cylinder(d = dia - 8, h = ring_h + 2);
          }
    }
    translate([0, 0, -ring_h - 1])
      cylinder(d = shaft_hole, h = thick + ring_h + 3);        // movement shaft
    if (cut_inlays)
      translate([0, 0, thick - inlay]) linear_extrude(inlay + 1) inlay_2d();
    if (keyhole) keyhole_cut();
  }
}

module markers() { plug() markers_2d(); }
module redline() { plug() redline_2d(); }
module badge()   { plug() badge_at();   }

// --- hands ------------------------------------------------------------------
module hand(len, w_root, w_tip, hub_d, hub_out) {
  linear_extrude(hand_thick)
    difference() {
      union() {
        polygon([[-w_root / 2, 0], [w_root / 2, 0],
                 [w_tip / 2, len], [0, len + w_tip], [-w_tip / 2, len]]);
        circle(d = hub_out);
      }
      circle(d = hub_d);
    }
}

module hands() {
  translate([-70, 40, 0]) hand(hand_hour_len, 9, 5.0, hub_hour, 14);
  translate([  0, 40, 0]) hand(hand_min_len,  8, 4.0, hub_min,  12);
  translate([ 70, 40, 0]) hand(hand_sec_len,  4, 2.0, hub_sec,   8);
}

// --- parts ------------------------------------------------------------------
if      (part == "dial")    dial_body();
else if (part == "markers") markers();
else if (part == "redline") redline();
else if (part == "badge")   badge();
else if (part == "hands")   hands();
// The plugs fill the pockets exactly, so the fused single-colour body is just
// the dial that was never pocketed. Building it that way avoids unioning
// coincident faces, which leaves the mesh non-watertight.
else if (part == "all") dial_body(cut_inlays = false);
else {
  color("#1A1A1A") dial_body();
  color("#F2F2F2") markers();
  color("#D40000") redline();
  color("#C8C8C8") badge();
}
