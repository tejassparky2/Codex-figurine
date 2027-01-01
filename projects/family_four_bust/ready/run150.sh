# run150.sh VERSION part... : the family at 150 mm (website order 64 = 15 cm), every step of the 130 mm files, scaled
cd /c/Users/tejas/Documents/figurines; J=projects/family_four_bust; V=$1; shift
for k in "$@"; do ( bash $J/ready/build150.sh $J/parts/s150 $k $V > $J/ready/s150/$k/build.out 2>&1; echo "== $k"; grep -vE "owner rule|LOOK" $J/ready/s150/$k/ready.log | grep -E "FAIL|estimated|used \[g\]|REAL TIME|air-start|no-lines|necks|brim|tower-behind|dot [0-9]|Error" | cut -c1-190; tail -1 $J/ready/s150/$k/build.out | cut -c1-200 ) & done; wait; date; echo RUN150
