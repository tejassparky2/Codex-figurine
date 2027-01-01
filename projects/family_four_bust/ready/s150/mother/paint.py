import subprocess, sys; Q = 'projects/family_four_bust/ready/'; W = Q + 's150/'; P = sys.executable
subprocess.run([P, Q + 'eye_parts.py', sys.argv[1], sys.argv[2], W + 'mother/n.npz', 'mother', 'scale=1.153846', 'obj:brim_type=no_brim'], check=True)
