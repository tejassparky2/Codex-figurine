cd /c/Users/tejas/Documents/figurines/projects/couple_green_saree/color_v8
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work
"$PY" s4b_brow_specks.py $W/s4a0_4c.npz $W/s4a_4c.npz bride
"$PY" s4_eyes.py $W/s4a_4c.npz $W/s4b_4c.npz bride
"$PY" s4_eyefill.py $W/s4b_4c.npz $W/s4b2_4c.npz
S4S_CAPD=0 "$PY" s4_strands.py $W/s4b2_4c.npz $W/s4c0_4c.npz groom
"$PY" s4b_fringefill.py $W/s4c0_4c.npz $W/s4c_4c.npz groom
S4H_ONLY=bride_rtemple,bride_rtemple2,groom_fringe "$PY" s4_hairline.py $W/s4c_4c.npz $W/s4d_4c.npz
"$PY" s4_done.py $W/s4d_4c.npz $W/final_s4_4c.npz
echo RUN4C_DONE
