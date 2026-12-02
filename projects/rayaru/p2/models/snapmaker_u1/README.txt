# SNAPMAKER U1

Snapmaker U1 / Snapmaker Orca -- and anything else.

These are STANDARD 3MF files: geometry plus a <m:colorgroup> with one
colour index per triangle. That is the 3MF Materials Extension, which
Bambu Studio, OrcaSlicer and PrusaSlicer all read natively -- the
slicer shows a 'Standard 3mf Import color' dialog and maps each region
to a filament slot you choose.

The .obj + .mtl beside each 3MF is the last-resort fallback: five plain
materials, no vendor encoding at all. If a slicer shows no colour from
the 3MF, the OBJ still carries the assignment.

Set the filament colours in slot order, or every region shows the
wrong colour.

