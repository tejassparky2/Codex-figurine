# front2.sh : car.py with the windscreen corner fixed -> loosened small parts -> front half v2 (only the U1 file changes)
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/man_on_white_suv; W=$J/car/w; O=$J/ready/car; F=$O/SUV-3-Front-Half-U1-v2.3mf
mkdir -p $W/v1; cp $W/h_*.npz $W/i_*.npz $W/m_*.npz $W/k_*.npz $W/b_*.npz $W/e_*.npz $W/v1/
$P $J/car/car.py --split > $W/run31.txt 2>&1 || { tail -5 $W/run31.txt; exit 1; }
for n in w_1 w_2 u_floor u_apron u_rail i_glass_rear; do cp $W/$n.npz $W/orig/; done
$P $J/car/sim_parts.py > $J/car/sim/parts.txt; $P $J/car/loosen.py; $P $J/car/plates.py > /dev/null; $P $J/car/sim_parts.py > $J/car/sim/parts.txt; $P $J/car/real_car.py
$P - <<'P2'
import numpy as np,glob,os,manifold3d as mf
W='projects/man_on_white_suv/car/w/'; mk=lambda f:(lambda z:mf.Manifold(mf.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))))(np.load(f))
for f in sorted(glob.glob(W+'v1/*.npz')):
    n=os.path.basename(f)
    if not os.path.exists(W+n) or 'front_up' in n or 'rear_up' in n: continue
    a,b=mk(f),mk(W+n); d=(a-b).volume()+(b-a).volume()
    if d>.05: print('changed',n,'%.1f mm3'%d,[round(x,1) for x in ((a-b)+(b-a)).bounding_box()])
print('compared')
P2
V=v2 bash $J/ready/car.sh front > $O/front.log 2>&1; tail -c 200 $O/front.log; $P scripts/set_tower_back.py $O/f0.3mf $F --wall 1 | tail -1
$P scripts/owner_rules.py say $F $O/ans_front.json 'approved=owner 30 Dec: "got that car one order", "Yes 2"; "Make sure the car is perfect"' 'one-piece=owner 29 Dec: "even with split it want all to fit perfectly and glue like peoples do multi color 3d printing in multiple parts"; only the parts that save time' 'wobble-spring=no spring: this is the car' 'one-stop=no stop in this file' 'glue-fit=assembly_sim.py: all 21 parts go in, also when pushed 0.12 mm to every side; slot and tongue read back from both G-codes: 0.12-0.15 mm a side' 'up-or-tilt=a car half stands on its belly' 'strong=no thin parts: bars of the grille sit on black fillets' "leaks=looked at from 6 sides and in 4 close-ups, windscreen corner fixed | $J/renders/Car-close-ups.jpg" "no-black-mouth=no face on it | $J/renders/Car-close-ups.jpg" | tail -1
$P scripts/check_ready.py $F --faces "none: car, no face" --soles "car half: stands flat on 3131 mm2 of its belly" --ship "none: car, no ankles" --kind split --rules $O/ans_front.json --out $O/s_f3 > $O/front_check.txt 2>&1; grep -E "FAIL|LOOK|RESULT|estimated|used|rules:" $O/front_check.txt | cut -c1-180; date
