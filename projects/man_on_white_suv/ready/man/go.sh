cd /c/Users/tejas/Documents/figurines; R=projects/man_on_white_suv/ready/man; C=$R/chain
PART=$C/part.3mf FACES=$R/faces.json SOLES="he sits on the bonnet, shoes hang free" SHIP="none: he sits, glued with his whole seat and both heels" TW=1 KIND=split bash scripts/print_chain.sh $C projects/man_on_white_suv/ready/SUV-5-Man-U1-tilt45-READY-v1.3mf -45 "35.67:2" > $C/log.txt 2>&1
