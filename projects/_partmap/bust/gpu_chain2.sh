cd C:/Users/tejas/Documents/figurines
while pgrep -f "partmap_masks.py sam2" > /dev/null; do sleep 3; done
C:/Users/tejas/.venvs/partfield/Scripts/python.exe scripts/auto/partmap_masks.py sam3 projects/_partmap/bust/views projects/_partmap/bust/prompts_b.json --thr 0.4 --tag sam3c > projects/_partmap/bust/sam3c.log 2>&1
