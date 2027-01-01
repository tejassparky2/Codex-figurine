import subprocess, sys; Q = 'projects/family_four_bust/ready/'; P = sys.executable
subprocess.run([P, 'scripts/face_block.py', sys.argv[1], Q + 'father/n.npz', Q + 'father/t2b.3mf', '--box=-78,-41,-42,-10,83.5,107', '--box=-36,6,-32,4,89,113', '--under=-40,10,-20,14,98.5,112'], check=True)
subprocess.run([P, Q + 'eye_parts.py', Q + 'father/t2b.3mf', sys.argv[2], Q + 'father/n.npz', 'father'], check=True)
