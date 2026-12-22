set -e
cd /c/Users/tejas/Documents/figurines
/c/Users/tejas/.venvs/e3d/Scripts/python.exe projects/family_70th_birthday/color/tools_ac/tilt_project.py projects/anime_elf_staff/models/parts_e4/Elf-Figure-U1.3mf projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf projects/anime_elf_staff/work/ready_e4/s1_tilt.3mf --tilt-x -45 --infill-density 15% > projects/anime_elf_staff/work/ready_e4/tilt.log 2>&1
/c/Users/tejas/.venvs/e3d/Scripts/python.exe - <<'PY'
import json, zipfile
old=json.loads(zipfile.ZipFile("projects/anime_elf_staff/work/ready_n4/Elf-Figure-150mm-U1-tilt45-READY.3mf").read("Metadata/project_settings.config"))
zi=zipfile.ZipFile("projects/anime_elf_staff/work/ready_e4/s1_tilt.3mf")
with zipfile.ZipFile("projects/anime_elf_staff/work/ready_e4/s2_col.3mf","w",zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        b=zi.read(it.filename)
        if it.filename=="Metadata/project_settings.config":
            c=json.loads(b)
            for k in ("filament_colour","filament_multi_colors","nozzle_volume_type"): c[k]=old[k]
            b=json.dumps(c,indent=4).encode()
        zo.writestr(it,b)
PY
cp projects/anime_elf_staff/work/ready_e4/s2_col.3mf projects/anime_elf_staff/work/ready_e4/s3_blk.3mf
cd projects/anime_elf_staff && /c/Users/tejas/.venvs/e3d/Scripts/python.exe work/tools/a20_block_tunnel.py work/ready_e4/s3_blk.3mf parts/Figure.npz > work/ready_e4/blk.log 2>&1 && cd /c/Users/tejas/Documents/figurines
/c/Users/tejas/.venvs/e3d/Scripts/python.exe projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py projects/anime_elf_staff/work/ready_e4/s3_blk.3mf projects/anime_elf_staff/work/ready_e4/s4_sup.3mf > projects/anime_elf_staff/work/ready_e4/sup.log 2>&1
cd projects/anime_elf_staff && /c/Users/tejas/.venvs/e3d/Scripts/python.exe work/tools/a22_solid_band.py work/ready_e4/s4_sup.3mf work/ready_e4/Elf-Figure-150mm-U1-tilt45-READY.3mf 59:75 --walls 6 && cd /c/Users/tejas/Documents/figurines
/c/Users/tejas/.venvs/e3d/Scripts/python.exe scripts/verify_3mf.py projects/anime_elf_staff/work/ready_e4/Elf-Figure-150mm-U1-tilt45-READY.3mf > projects/anime_elf_staff/work/ready_e4/verify.log 2>&1
/c/Users/tejas/.venvs/e3d/Scripts/python.exe scripts/check_ready.py projects/anime_elf_staff/work/ready_e4/Elf-Figure-150mm-U1-tilt45-READY.3mf --out projects/anime_elf_staff/work/ready_e4/slice > projects/anime_elf_staff/work/ready_e4/check_ready.log 2>&1
echo ALL_DONE
