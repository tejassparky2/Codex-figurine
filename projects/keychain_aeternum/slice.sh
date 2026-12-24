# slice.sh : the keychain plate for the A1.  medallion + loop left, ring right; 0.2 mm, three spools
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/keychain_aeternum
$P - <<'X'
import numpy as np; K='projects/keychain_aeternum/w/'
for n in ('silver','black','red','ringred','ringblack'): z=np.load(K+f'k_{n}.npz'); v=z['v']+(np.array([28,3,0]) if n.startswith('ring') else np.array([-22,-3,0])); np.savez(K+f'p_{n}.npz',v=v,f=z['f'])
X
$P scripts/a1_volumes_project.py projects/clock_aeternum_quote/models/print_ready/AeternumClock-200mm-A1-v6-onepiece.3mf $K/Aeternum-Keychain-A1-v1.3mf $K/w/s $K/w/p_silver.npz:1 $K/w/p_black.npz:2 $K/w/p_red.npz:3 $K/w/p_ringblack.npz:2:2 $K/w/p_ringred.npz:3:2 colour1=#8C979D colour2=#0E0E10 colour3=#BB1D11 layer_height=0.2 wall_loops=4 sparse_infill_density=30% brim_type=no_brim enable_support=0 initial_layer_speed=25 initial_layer_infill_speed=45 initial_layer_acceleration=300 outer_wall_speed=60 top_surface_speed=60 seam_position=back wipe_tower_x=${TX:-60} wipe_tower_y=${TY:-160} flush=0,250,250,500,0,500,500,250,0 "$@"
