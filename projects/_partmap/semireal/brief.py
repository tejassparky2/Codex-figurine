import json,sys
d=json.load(open(f'projects/_partmap/semireal/{sys.argv[1]}/analysis.json'))
for k in ['compared_mm2','left_out_mm2','differs_pct','without_face_features_pct','without_head_zone_pct','seen_only_without_face_pct','by_place_mm2','pairs_truth_to_pred_mm2','components_0_3_mm2','components_3_20_mm2','components_20_9999_mm2']: print(k, d[k])
for b in d['biggest'][:12]: print(b)
print(d['colour_outside_face'])
