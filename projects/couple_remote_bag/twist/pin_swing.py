"""pin_swing.py : swing with the pins (3D simulation of sim3d.py): moving rings x wire"""
import sys; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; sys.argv=['x']; import sim3d as Z,pins as p
for n in('HIM','HER'):
    for N,d in((7,.46e-3),(8,.46e-3),(8,.44e-3),(8,.48e-3),(9,.46e-3)): h=Z.Head(n,d,N,p.MOVE*1e-3,7.55e-3,1+p.BASE+1.4,.038,True).tap(Z.P0,Z.DR); s=Z.stats(h); print(f"{n} {N} open rings, wire {d*1e3:.2f}, {p.MOVE:.1f} mm: {s['per_s']:.1f} a second, {s['top_mm']:.0f} mm, {s['end_n']:.0f} swings, {s['end_s']:.0f} s")
