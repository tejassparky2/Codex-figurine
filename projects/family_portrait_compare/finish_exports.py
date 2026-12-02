from pathlib import Path
import subprocess,sys
p=Path(__file__).resolve().parent
for cmd in [
 [sys.executable,'-u',str(p/'package_and_check.py')],
 [r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe','--background','--python',str(p/'render_print_files_blender.py')]
]:
 print('Running',Path(cmd[0]).name,Path(cmd[-1]).name,flush=True)
 subprocess.run(cmd,check=True)
print('Export checks and Blender renders complete.',flush=True)
