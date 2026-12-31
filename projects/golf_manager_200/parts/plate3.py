"""plate3.py : small golf parts for the A1, print_sequence by object: red flag | long gold line + flag plate (no brim: big) | cup, small plate, badge; brim 4 mm on the small ones only (owner 31 Dec)"""
import numpy as np; A='projects/golf_manager_200/parts/a/'; W='projects/golf_manager_200/parts/w/'
def put(src,dst,xy,lab=None,flip=False):
    z=np.load(src); f=z['f'] if lab is None else z['f'][np.isin(z['l'],lab)]; v=z['v'].astype(float); u=np.unique(f); g=np.full(len(v),-1); g[u]=np.arange(len(u)); v=v[u]; f=g[f]; all_=z['v']; c=[(all_[:,0].min()+all_[:,0].max())/2,(all_[:,1].min()+all_[:,1].max())/2,all_[:,2].min()]; np.savez(A+dst,v=v-c+[xy[0],xy[1],0],f=f,l=np.zeros(len(f),int))
put(A+'pr_redflag.npz','q_flag',(-90,106)); put(A+'gold_line.npz','q_line',(0,-60)); put(A+'pr_plaque.npz','q_plaque',(95,84)); put(W+'p_badge.npz','q_badge_blue',(25,84),[3]); put(W+'p_badge.npz','q_badge_gold',(25,84),[5]); put(A+'pr_cup.npz','q_cup',(60,84))
z=np.load(A+'brace.npz'); v=z['v'].astype(float); v=np.c_[v[:,1],-v[:,0],v[:,2]]; lo,hi=v.min(0),v.max(0); np.savez(A+'q_brace.npz',v=v-[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]+[0,-14,0],f=z['f'],l=z['l'])
