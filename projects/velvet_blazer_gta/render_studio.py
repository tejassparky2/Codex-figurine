"""Studio pipeline (yourideas3d/lib/ai/render.ts, prompts copied VERBATIM): gpt-image-2 edit medium with the pixar
prompt + customer note on a new line, then gpt-image-2 edit low with the proportion fix. Run from the figurines root:
    python projects/velvet_blazer_gta/render_studio.py <n_variants>"""
import sys
from pathlib import Path
sys.path.insert(0, 'scripts')
import fal_utils

FACIAL_HAIR = "Facial hair must be either clean-shaven OR a beard/moustache sculpted as a raised 3D volume — never stubble, five o'clock shadow, scruff, or a darker tint/speckle painted on the jaw. Light stubble in the photo becomes clean-shaven smooth skin; heavy stubble or a short beard becomes a short beard volume. Keep the beard's sculpted strand and clump texture carved into the surface, but paint the whole beard ONE solid color with a crisp color edge against the skin."
PIXAR_BASE = f"""Priority: the figurine must be immediately recognizable as the person in the source images
Transform the subject into a DreamWorks-style 3D figurine that clearly reads as a stylized animated character (not a real person). Use bold, playful proportions with an oversized head (~45–50% of the figure's height) and a compact, sturdy body with a cohesive DreamWorks silhouette. Ensure strong visual resemblance to the character(s) in the source image by faithfully matching key facial features, hairstyle, proportions, and overall likeness, while maintaining DreamWorks-style stylization. Preserve the subject's recognizable facial identity while exaggerating expressiveness: large animated eyes, thick brows, a simplified rounded nose, and a warm smile. Render clean 3D surfaces with flat colors—smooth skin with no pores and no lifelike skin texture. Keep facial planes soft, rounded, and lively. Model hair and any facial hair as stylized sculpted volumes with clear shape separation, keeping carved strand and clump texture in the surface, each painted in one solid color. {FACIAL_HAIR} Keep all geometry solid and 3D-printable. For sarees and dresses, use a single color in the clothing. If relevant, add a golden/silver border but no other pattern. Present the figurine full-length on a pure white background. No base/platform/stand, no text, no logos, no names. use solid colored clothes no pattern or text."""
PIXAR = f"{PIXAR_BASE} simple standing pose"
PROPORTION_FIX = "now try changing the proportions - head should be larger about 40% of image, and body smaller. DO NOT CHANGE ANYTHING ELSE"

# customer note (owner: "Customer need pixar gta style"), on a new line after STEP 1 as the studio does
NOTE = ("Customer style request: Pixar style with a GTA (Grand Theft Auto cover-art) attitude — a cool, confident, "
        "slightly swaggering stance and a confident half-smile, one hand in the trouser pocket as in the photo. "
        "Keep his slicked-back dark hair and clean-shaven face. Outfit: deep burgundy wine velvet blazer (one solid colour, "
        "peak lapels, silver buttons), the printed shirt becomes a plain solid off-white shirt with an open collar, "
        "black trousers, black shoes.")

root = Path('projects/velvet_blazer_gta'); src = root / 'nobg' / 'customer.png'
n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
(root / 'renders').mkdir(exist_ok=True); (root / 'renders_fixed').mkdir(exist_ok=True)
url = fal_utils.upload(src)
for i in range(1, n + 1):
    r1 = root / 'renders' / f'gta_v{i}.png'; r2 = root / 'renders_fixed' / f'gta_v{i}.png'
    if not r1.exists():
        res = fal_utils.subscribe('openai/gpt-image-2/edit', {'prompt': PIXAR + '\n' + NOTE, 'image_urls': [url],
                                                              'quality': 'medium', 'output_format': 'png', 'num_images': 1})
        fal_utils.download(fal_utils.first_image_url(res), r1); print('step 1 ->', r1)
    if not r2.exists():
        res = fal_utils.subscribe('openai/gpt-image-2/edit', {'prompt': PROPORTION_FIX, 'image_urls': [fal_utils.upload(r1)],
                                                              'quality': 'low', 'output_format': 'png', 'num_images': 1})
        fal_utils.download(fal_utils.first_image_url(res), r2); print('step 2 ->', r2)
