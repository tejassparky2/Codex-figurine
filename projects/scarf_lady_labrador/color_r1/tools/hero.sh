# studio pictures, 4 sides with our own engine (scripts/quick_render.py, 1-2 s a picture).  hero.sh RR [palette hex list] [out name]   (run from color_r1)
# palette default = H in tools/common.py (preview colours); add --fast to the quick_render line ONLY for your own working checks
RR=${1:-r1}; OUT=${3:-figure}; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; mkdir -p $J/renders/$RR
PAL=${2:-$(cd tools && $PY -c "from common import H; print(','.join(H))")}
HERO_SHOTS=${HERO_SHOTS:-}
$PY $R/scripts/quick_render.py $J/renders/$RR/$OUT $J/color_r1/work/final_$RR.npz --pal "$PAL" $HERO_SHOTS
