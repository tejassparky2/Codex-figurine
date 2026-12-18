package app.yours3d.workspace;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.util.TypedValue;
import android.view.Gravity;
import android.widget.TextView;

/** Colours and small building blocks of the dark look: gold = open for work, ice = frozen. */
final class Look {
    private Look() { }

    static final int BG = 0xFF0E1013, CARD = 0xFF181B21, CARD2 = 0xFF242831, LINE = 0xFF2E333D;
    static final int INK = 0xFFF3F0E9, DIM = 0xFF9AA1AC, GOLD = 0xFFE8B33A, ICE = 0xFF8FD3FF, RED = 0xFFFF6B5E, GREEN = 0xFF5BD39A;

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
