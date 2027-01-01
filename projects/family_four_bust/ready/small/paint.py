import subprocess, sys; Q = 'projects/family_four_bust/ready/'; P = sys.executable
subprocess.run([P, 'scripts/face_block.py', sys.argv[1], Q + 'small/n.npz', Q + 'small/t2b.3mf', '--box=53,86,-35,-10,52.5,75.5'], check=True)
subprocess.run([P, Q + 'eye_parts.py', Q + 'small/t2b.3mf', sys.argv[2], Q + 'small/n.npz', 'small'], check=True)
