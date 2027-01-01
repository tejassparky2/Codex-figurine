import subprocess, sys; Q = 'projects/family_four_bust/ready/'; W = Q + 's150/'; P = sys.executable
subprocess.run([P, 'scripts/face_block.py', sys.argv[1], W + 'small/n.npz', W + 'small/t2b.3mf', '--under=60,92,-36,-14,77.5,92', '--box=61.15,99.23,-40.38,-11.54,60.58,87.12'], check=True)
subprocess.run([P, Q + 'eye_parts.py', W + 'small/t2b.3mf', sys.argv[2], W + 'small/n.npz', 'small', 'scale=1.153846', 'obj:brim_type=no_brim'], check=True)
