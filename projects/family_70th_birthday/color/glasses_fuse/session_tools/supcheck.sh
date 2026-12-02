# slice each part with tree supports (build plate only), map the support contacts, test whether the frame is joined there
cd /c/Users/tejas/Documents/figurines || exit 1
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
SP=C:/Users/tejas/AppData/Local/Temp/claude/593baead25c5560b/b1598c72-b507-4be4-be8a-88c75ece836f/scratchpad
for nl in "grandpa 1 105" "grandma 1 95" "boy 3 70"; do
  set -- $nl; n=$1; fl=$2; zm=$3; N=$(echo $n | sed 's/./\U&/')
  out=$SP/sup2_$n
  $P scripts/slice_cli.py projects/family_70th_birthday/models/parts/Family70-$N-U1.3mf -o $out --filaments 4 \
     --set process.enable_support=1 --set "process.support_type=tree(auto)" --set process.support_on_build_plate_only=1 \
     --label supports > $out.log 2>&1 || { echo "$n: slice failed"; tail -5 $out.log; continue; }
  $P projects/family_70th_birthday/color/tools_ac/support_contacts.py $n $out $zm 2>&1 | head -3
  $P projects/family_70th_birthday/color/tools_ac/support_joined.py $n $out $fl $zm
done
