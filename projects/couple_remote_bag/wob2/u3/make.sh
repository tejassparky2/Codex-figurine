cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; W=projects/couple_remote_bag/wob2/u3; O=$W/upright/Her-Body-one-piece-U1-upright-READY-v1.3mf
TW=1 RULES=$W/answers.json PART=$W/Her-Body-U1.3mf FACES="none: body only, her head is printed separately" KIND=u1,split,wobble bash scripts/print_chain.sh $W $O 0 "65.10:3" > $W/ready.log 2>&1
