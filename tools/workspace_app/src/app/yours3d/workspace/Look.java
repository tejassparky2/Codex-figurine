package app.yours3d.workspace;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.ColorStateList;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.util.TypedValue;
import android.view.Gravity;
import android.widget.TextView;

/** Colours and small building blocks of the dark look: the accent (his theme) = open for work, ice = frozen. */
final class Look {
    private Look() { }

    static final int BG = 0xFF0E1013, CARD = 0xFF181B21, CARD2 = 0xFF242831, LINE = 0xFF2E333D;
    static final int INK = 0xFFF3F0E9, DIM = 0xFF9AA1AC, ICE = 0xFF8FD3FF, RED = 0xFFFF6B5E, GREEN = 0xFF5BD39A;
    /** The accent pair of the chosen theme (GOLD keeps its old name: it is the accent everywhere). */
    static int GOLD = 0xFFE8B33A, GOLD2 = 0xFFFF7A59;

    /** name, accent, second colour of the gradient */
    static final String[] THEME = {"Marigold", "Ocean", "Coral", "Mint", "Violet", "Lime"};
    static final int[][] PAIR = {
        {0xFFE8B33A, 0xFFFF7A59}, {0xFF4FC3F7, 0xFF7C6CFF}, {0xFFFF7E7E, 0xFFFFB86B},
        {0xFF5BE3B0, 0xFF3FA9F5}, {0xFFB89CFF, 0xFFFF6FB5}, {0xFFC6F36B, 0xFF4FD1C5}};

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("look", Context.MODE_PRIVATE);
    }

    static int theme(Context c) {
        int i = prefs(c).getInt("theme", 0);
        return i >= 0 && i < PAIR.length ? i : 0;
    }

    /** Load the chosen theme into GOLD / GOLD2. */
    static void apply(Context c) {
        int i = theme(c);
        GOLD = PAIR[i][0];
        GOLD2 = PAIR[i][1];
    }

    /** Diagonal gradient in the theme colours. */
    static GradientDrawable glow(float radius) {
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[] {GOLD, GOLD2});
        g.setCornerRadius(radius);
        return g;
    }

    /** A bright, friendly colour from an icon: the average of its coloured pixels, saturation lifted. */
    static int tintOf(Bitmap b) {
        if (b == null) return GOLD;
        long r = 0, g = 0, bl = 0, n = 0;
        int w = b.getWidth(), h = b.getHeight();
        for (int y = 0; y < h; y += 3) {
            for (int x = 0; x < w; x += 3) {
                int p = b.getPixel(x, y);
                if (Color.alpha(p) < 200) continue;
                float[] hsv = new float[3];
                Color.colorToHSV(p, hsv);
                if (hsv[1] < 0.25f || hsv[2] < 0.25f) continue;       // skip white, grey, black
                r += Color.red(p); g += Color.green(p); bl += Color.blue(p); n++;
            }
        }
        if (n == 0) return 0xFF8C95A3;
        float[] hsv = new float[3];
        Color.RGBToHSV((int) (r / n), (int) (g / n), (int) (bl / n), hsv);
        hsv[1] = Math.min(1f, hsv[1] * 1.2f + 0.1f);
        hsv[2] = Math.max(hsv[2], 0.85f);
        return Color.HSVToColor(hsv);
    }

    static int alpha(int colour, float a) {
        return (colour & 0x00FFFFFF) | (Math.round(a * 255) << 24);
    }

    static int px(Context c, float dp) {
        return Math.round(dp * c.getResources().getDisplayMetrics().density);
    }

    static float sp(Context c, float sp) {
        return TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, sp, c.getResources().getDisplayMetrics());
    }

    static GradientDrawable round(int colour, float radius) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(colour);
        g.setCornerRadius(radius);
        return g;
    }

    /** Touch ripple over a background. */
    static Drawable press(Drawable d) {
        return new RippleDrawable(ColorStateList.valueOf(0x33FFFFFF), d, d == null ? round(0xFFFFFFFF, 0) : null);
    }

    static TextView text(Context c, String s, float size, int colour, boolean bold) {
        TextView t = new TextView(c);
        t.setText(s);
        t.setTextSize(size);
        t.setTextColor(colour);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    /** The main button: the theme gradient. */
    static TextView hero(Context c, String s) {
        TextView t = pill(c, s, GOLD, BG);
        t.setBackground(press(glow(px(c, 26))));
        return t;
    }

    /** A rounded button made from text. */
    static TextView pill(Context c, String s, int bg, int fg) {
        TextView t = text(c, s, 15, fg, true);
        t.setGravity(Gravity.CENTER);
        t.setBackground(press(round(bg, px(c, 26))));
        t.setPadding(px(c, 16), px(c, 12), px(c, 16), px(c, 12));
        t.setMinHeight(px(c, 48));
        return t;
    }
}
