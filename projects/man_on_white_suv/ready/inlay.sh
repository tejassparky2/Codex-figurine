# inlay.sh : back half with tail lights, bar and badge printed in (owner 30 Dec: "Why suv has so many parts?")
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/man_on_white_suv; W=$J/car/w; O=$J/ready/car; TA=projects/spool_clip/old/v4/SpoolClip-2-Kittens-24-all-M-A1.3mf
$P $J/car/car.py --split --inlay > $W/in/run.txt 2>&1 || { tail -5 $W/in/run.txt; exit 1; }; tail -2 $W/in/run.txt; ls $W/in
$P - <<'P2'
import numpy as np,glob,manifold3d as mf; W='projects/man_on_white_suv/car/w/in/'; T=1.25; V=[]; Z={}
for f in sorted(glob.glob(W+'h_rear_*.npz')): z=np.load(f); Z[f[-5]]=(z['v'],z['f'])
lo=np.min([v.min(0) for v,_ in Z.values()],0); hi=np.max([v.max(0) for v,_ in Z.values()],0); print('size',(hi-lo).round(2))
for c,(v,f) in Z.items():
    m=mf.Manifold(mf.Mesh((v-[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2+15,lo[2]+T]).astype(np.float32),f.astype(np.uint32))).trim_by_plane((0,0,1),0.); m=mf.Manifold.compose([q for q in m.decompose() if q.volume()>.05]); u=m.to_mesh(); np.savez(W+f'k_rear_{c}.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(np.int64),l=np.zeros(len(u.tri_verts),int)); print('colour',c,round(m.volume()/1000,2),'cm3',len(m.decompose()),'bodies')
P2
L=""; for c in 0 1 2 4; do [ -f $W/in/k_rear_$c.npz ] && L="$L $W/in/k_rear_$c.npz:$([ $c = 0 ] && echo 1 || { [ $c = 1 ] && echo 2 || { [ $c = 2 ] && echo 3 || echo 4; }; })"; done
$P scripts/a1_volumes_project.py $TA $O/SUV-1-Rear-Half-lights-in-A1-v2.3mf $O/s_in $L $W/x_rear.npz:BLOCK colour1=#FFFFFF colour2=#0E0E10 colour3=#8C979D colour4=#BB1D11 wall_loops=3 sparse_infill_density=10% "enable_support=1" "support_type=normal(auto)" support_style=snug support_base_pattern=rectilinear support_base_pattern_spacing=4 support_threshold_angle=30 brim_type=no_brim layer_height=0.16 wipe_tower_x=95 wipe_tower_y=215 | tail -c 260; date
