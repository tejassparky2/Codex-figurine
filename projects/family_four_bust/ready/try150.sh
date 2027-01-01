# try150.sh part VERSION : paint steps + tower + one slice, then only the two quick tests (patches in the air, supports on the face)
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_bust; k=$1; V=$2
bash $J/ready/build150.sh $J/parts/s150 $k $V > $J/ready/s150/$k/build.out 2>&1; W=$J/ready/s150/$k
grep -E "no-air-start|estimated|no-lines" $W/ready.log | cut -c1-120 | sort -u; $P scripts/qa/support_touch.py $W/n.npz $W/slice/plate_1.gcode 0 --png $W/touch.png | cut -c1-240; date; echo TRY150
