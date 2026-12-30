"""both_like_video.py : owner 30 Dec ~19:10 "Both should swing like that video": does HER old head have the room, and how strong a tap can each take before the head hits the neck?"""
import sys; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; sys.argv=['x','none']; import sim3d as S,pins as p
R={'HER old head':('HER',(16,10,10,10)),'HER old head, tilted pin':('HER',(18,8,9,10)),'HIM his head':('HIM',(20,14,24,14))}
for lab,(n,rm) in R.items():
    S.ROOM[n,1]=rm
    for tp in(1,1.6): h=S.Head(n,.46e-3,6.5,p.MOVE*1e-3,7.55e-3,1+p.BASE+1.4,.038,True).tap(S.P0*tp,S.DR); q=S.stats(h); print(f"{lab} tap x{tp}: {q['per_s']:.1f} a second, {q['top_mm']:.0f} mm side to side, tips {q['tilt']:.0f} deg, touches {q['hits']} times, {q['end_n']:.0f} swings, {q['end_s']:.0f} s",flush=True)
