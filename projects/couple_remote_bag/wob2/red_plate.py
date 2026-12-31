"""red_plate.py : three small A1 prints on ONE plate, all red (31 Dec 09:45 "next print", "both a1 u1"): her test head, holders for the metal spring, tail lights of the car"""
import numpy as np
W='projects/couple_remote_bag/wob2/w/'
for src,out,d in((W+'p_whead',W+'z_head',(-35,25,0)),(W+'p_wsolid',W+'z_solid',(-35,25,0)),(W+'p_hook',W+'z_hook',(38,25,0)),('projects/man_on_white_suv/car/w/r_red2',W+'z_lights',(10,-30,0))):
    z=np.load(src+'.npz'); v=z['v']+np.array(d); np.savez(out+'.npz',v=v,f=z['f'],l=np.zeros(len(z['f']),int)); print(out.split('/')[-1],v.min(0).round(1),v.max(0).round(1))
