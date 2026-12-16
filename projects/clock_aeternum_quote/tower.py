import zipfile, json, sys
for p in sys.argv[1:]:
    z = zipfile.ZipFile(p); D = {n: z.read(n) for n in z.namelist()}; z.close(); c = json.loads(D["Metadata/project_settings.config"])
    print(p, "tower was", c.get("wipe_tower_x"), c.get("wipe_tower_y"), c.get("prime_tower_width")); c["wipe_tower_x"] = ["14"]; c["wipe_tower_y"] = ["222"]; D["Metadata/project_settings.config"] = json.dumps(c, indent=4).encode()
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as o: [o.writestr(n, b) for n, b in D.items()]
