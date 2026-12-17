package app.yours3d.printalarm;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Shader;

/** Draws a filament spool from the front: the plastic side plate, the wound filament, the hub. */
final class Spool {
    private static final float CORE = 0.36f, FULL = 0.90f;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final int plate, plateEdge, hole;

    Spool(Context c) {
        plate = c.getColor(R.color.plate);
        plateEdge = c.getColor(R.color.plate_edge);
        hole = c.getColor(R.color.plate_hole);
    }

    /** fill: 1 = full spool, 0 = empty. turn: degrees. */
    void draw(Canvas c, float x, float y, float r, int rgb, float fill, float turn) {
        int colour = 0xFF000000 | rgb;
        p.setShader(null);
        p.setStyle(Paint.Style.FILL);
        p.setColor(plate);
        c.drawCircle(x, y, r, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(Math.max(1, r * 0.02f));
        p.setColor(plateEdge);
        c.drawCircle(x, y, r - p.getStrokeWidth() / 2, p);

        c.save();
        c.rotate(turn, x, y);
        // windows in the plate: they show up as the spool empties
        p.setStyle(Paint.Style.FILL);
        p.setColor(hole);
        for (int i = 0; i < 6; i++) {
            c.save();
            c.rotate(i * 60, x, y);
            c.drawRoundRect(x - r * 0.17f, y - r * 0.80f, x + r * 0.17f, y - r * 0.47f, r * 0.09f, r * 0.09f, p);
            c.restore();
        }
        float w = r * (CORE + (FULL - CORE) * Math.max(0, Math.min(1, fill)));
        if (fill > 0.005f) {
            p.setColor(colour);
            c.drawCircle(x, y, w, p);
            // the single turns of filament
            p.setStyle(Paint.Style.STROKE);
            float step = Math.max(r * 0.045f, 2.2f);
            p.setStrokeWidth(step * 0.34f);
            p.setColor(Swap.isLight(rgb) ? 0x24000000 : 0x2EFFFFFF);
            for (float q = w - step * 0.6f; q > r * CORE; q -= step) c.drawCircle(x, y, q, p);
            // light from the upper left (no SweepGradient: it leaves a dotted line where it starts)
            p.setStyle(Paint.Style.FILL);
            int light = Swap.isLight(rgb) ? 0x59FFFFFF : 0x33FFFFFF, dark = Swap.isLight(rgb) ? 0x1F000000 : 0x40000000;
            c.save();
            c.rotate(-turn, x, y); // the light stays where it is
            p.setShader(new LinearGradient(x - w * 0.7f, y - w * 0.7f, x + w * 0.7f, y + w * 0.7f,
                    new int[] {light, 0x00FFFFFF, 0x00000000, dark}, new float[] {0, 0.45f, 0.55f, 1}, Shader.TileMode.CLAMP));
            c.drawCircle(x, y, w, p);
            p.setShader(null);
            c.restore();
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(Math.max(1, r * 0.012f));
            p.setColor(Swap.isLight(rgb) ? 0x30000000 : 0x40FFFFFF);
            c.drawCircle(x, y, w, p);
        }
        p.setStyle(Paint.Style.FILL);
        p.setColor(plate);
        c.drawCircle(x, y, r * CORE, p);
        // three holes, so that one sees it turn
        p.setColor(hole);
        for (int i = 0; i < 3; i++) {
            c.rotate(120, x, y);
            c.drawCircle(x, y - r * 0.255f, r * 0.04f, p);
        }
        c.restore();

        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(Math.max(1, r * 0.02f));
        p.setColor(plateEdge);
        c.drawCircle(x, y, r * CORE, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(hole);
        c.drawCircle(x, y, r * 0.15f, p);
    }

    /** One strand of filament along a line. */
    static void strand(Canvas c, Paint p, Path line, int rgb, float thick) {
        strand(c, p, line, rgb, thick, false);
        strand(c, p, line, rgb, thick, true);
    }

    /** Its edge or its light: pieces that join are drawn edge, edge, light, light, so no seam shows. */
    static void strand(Canvas c, Paint p, Path line, int rgb, float thick, boolean light) {
        int base = lift(rgb);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeJoin(Paint.Join.ROUND);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setStrokeWidth(Math.max(1, light ? thick * 0.45f : thick));
        p.setColor(0xFF000000 | (light ? mix(base, 0xFFFFFF, Swap.isLight(rgb) ? 0.35f : 0.12f) : mix(base, 0, 0.18f)));
        c.drawPath(line, p);
    }

    /** Black filament is never quite black under a lamp. */
    static int lift(int rgb) {
        int max = Math.max(rgb >> 16 & 255, Math.max(rgb >> 8 & 255, rgb & 255));
        return max >= 70 ? rgb & 0xFFFFFF : mix(rgb, 0xFFFFFF, 0.12f * (1 - max / 70f) + 0.02f);
    }

    static int mix(int a, int b, float t) {
        int r = Math.round((a >> 16 & 255) * (1 - t) + (b >> 16 & 255) * t);
        int g = Math.round((a >> 8 & 255) * (1 - t) + (b >> 8 & 255) * t);
        return r << 16 | g << 8 | Math.round((a & 255) * (1 - t) + (b & 255) * t);
    }

    /** Two spools: the old one behind, the new one in front. */
    void pair(Canvas c, float w, float h, Swap s) {
        float r = Math.min(h / 2, w / 3.1f);
        if (!s.hasColours()) {
            draw(c, w / 2, h / 2, r, Swap.UNKNOWN_COLOUR, 1, 0);
            return;
        }
        draw(c, r, h / 2, r, s.fromColour, 1, 20);
        draw(c, w - r, h / 2, r, s.toColour, 1, 0);
    }

    static Bitmap pairBitmap(Context c, int w, int h, Swap s) {
        Bitmap b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        b.eraseColor(Color.TRANSPARENT);
        new Spool(c).pair(new Canvas(b), w, h, s);
        return b;
    }
}
