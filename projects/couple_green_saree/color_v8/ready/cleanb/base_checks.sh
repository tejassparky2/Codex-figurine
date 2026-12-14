cd /c/Users/tejas/Documents/figurines
$1 scripts/clay_check.py $2 $3/cc --palette "#E6BAA8,#141416,#F4F4F4,#D4AF37,#00B51B,#C41E1E" --relief-labels 3 > $3/cc.log 2>&1; echo EXIT $? >> $3/cc.log
$1 projects/couple_green_saree/color_v8/leaks.py $2 0 $3/leaks > $3/leaks.log 2>&1
$1 scripts/hair_edge_score.py $2 --job projects/couple_green_saree/JOB.yaml --style semi_real --report $3/hair.json --sheet $3/hair_sheet > $3/hair.log 2>&1
echo BASE_DONE >> $3/cc.log
