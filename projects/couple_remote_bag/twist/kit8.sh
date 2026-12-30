# kit8.sh : build the screw-on kit v8 (order 61) and run every check on it
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; D=projects/couple_remote_bag/twist; W=$D/w; F=$D/Wobble-Kit-Screw-On-A1-v8.3mf; G=$W/s8/re/plate_1.gcode
$P $D/plate8.py < /dev/null; $P scripts/a1_volumes_project.py projects/couple_remote_bag/heads/a1/Wobble-Spare-Holders-Discs-A1.3mf $F $W/s8 $W/plate8.npz:1 colour1=#E6BAA8 layer_height=0.16 enable_support=0 < /dev/null 2>&1 | tail -1
g(){ echo -n "$1=$W/g8_$2.npz "; }
$P scripts/qa/glue_area.py $(g wn w_npin; g wd w_ndisc; g wk w_neck; g wh w_hpin; g whd w_hdisc; g mn m_npin; g md m_ndisc; g mh m_hpin; g mhd m_hdisc) --joint "wn>wd+wk@0,0,-1" --joint "wh>whd@0,0,1" --joint "mn>md@0,0,-1" --joint "mh>mhd@0,0,1" --min 55 --file $F < /dev/null 2>&1 | tail -6 &
( $P scripts/qa/first_layer.py $G < /dev/null 2>&1 | tail -1; $P scripts/qa/new_islands.py $G < /dev/null 2>&1 | tail -1; $P scripts/qa/air_lines.py $G < /dev/null | tail -1 ) & $P $D/lines8.py < /dev/null | grep -E "foot|ring 6.3|ring 6.9" | head -12 & $P $D/screw_in.py < /dev/null & wait
$P scripts/owner_rules.py check $F --gcode $G --answers $D/answers8.json --kind split,wobble < /dev/null 2>&1 | grep -E "FAIL|LOOK|RESULT|rules" | cut -c1-240
