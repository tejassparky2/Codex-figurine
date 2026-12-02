#!/usr/bin/env bash
# Slice a glasses plate for the Bambu A1 exactly as the v6 print files were made (2026-12-03).
# usage: bash slice6.sh <plate.3mf> <out_dir> [extra --set ...]
# The v5 settings (slow, gentle travel, brim joined to the part) plus slicer supports under the back of the front.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
PY="${PY:-/c/Users/tejas/.venvs/e3d/Scripts/python.exe}"
MODEL="$1"; OUT="$2"; shift 2
"$PY" "$ROOT/scripts/slice_cli.py" "$MODEL" -o "$OUT" \
  --slicer-exe "C:/Program Files/Bambu Studio/bambu-studio.exe" \
  --machine "Bambu Lab A1 0.4 nozzle" --process "0.12mm High Quality @BBL A1" --filament "Generic PLA @BBL A1" \
  --label glasses-v6 \
  --set machine.z_hop=0.6 --set "machine.z_hop_types=Normal Lift" \
  --set "process.curr_bed_type=Textured PEI Plate" \
  --set process.wall_loops=3 --set process.wall_generator=arachne \
  --set process.sparse_infill_density=100% --set process.sparse_infill_pattern=zig-zag \
  --set process.seam_position=back \
  --set process.brim_type=outer_only --set process.brim_width=5 --set process.brim_object_gap=0 \
  --set process.initial_layer_speed=20 --set process.initial_layer_infill_speed=30 \
  --set process.outer_wall_speed=30 --set process.inner_wall_speed=50 --set process.gap_infill_speed=30 \
  --set process.internal_solid_infill_speed=80 --set process.sparse_infill_speed=80 --set process.top_surface_speed=30 \
  --set process.bridge_speed=20 --set process.overhang_1_4_speed=25 --set process.overhang_2_4_speed=15 \
  --set process.travel_speed=150 --set process.travel_acceleration=3000 --set process.initial_layer_travel_acceleration=2000 \
  --set process.default_acceleration=2000 --set process.outer_wall_acceleration=1000 --set process.top_surface_acceleration=1000 \
  --set process.enable_support=1 --set "process.support_type=normal(auto)" --set process.support_style=default \
  --set process.support_threshold_angle=40 --set process.support_top_z_distance=0.12 \
  --set process.support_interface_top_layers=3 --set process.support_interface_spacing=0.2 \
  --set process.support_speed=60 --set process.support_interface_speed=40 \
  --set process.independent_support_layer_height=0 --set process.support_expansion=0.8 \
  --set filament.filament_colour=#000000 --set filament.nozzle_temperature_initial_layer=225 \
  --set filament.slow_down_layer_time=12 \
  "$@" --extra --arrange 0 --orient 0
