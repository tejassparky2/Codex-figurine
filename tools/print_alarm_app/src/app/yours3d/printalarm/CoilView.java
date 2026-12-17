package app.yours3d.printalarm;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PathMeasure;
import android.util.AttributeSet;
import android.view.View;

/**
 * The time to the next swap as filament on a spool, one turn for each hour. The strand leaves the spool on the left
 * and runs down into the list. It winds up once when he opens the app, then stands still (battery).
 */
public class CoilView extends View {
    private static final long WIND_MS = 900;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private static final int PIECES = 48;
    private final Path coil = new Path(), tail = new Path(), piece = new Path();
    private final PathMeasure tailLine = new PathMeasure();
    private final int plate, edge, bg;
    private final float dp;
    private int rgb = Swap.UNKNOWN_COLOUR;
    private float hours;
    private long opened;

    public CoilView(Context c, AttributeSet a) {
        super(c, a);
        plate = c.getColor(R.color.plate);
        edge = c.getColor(R.color.plate_edge);
        bg = c.getColor(R.color.bg);
        dp = getResources().getDisplayMetrics().density;
    }

    void show(int rgb, float hours) { this.rgb = rgb; this.hours = hours; invalidate(); }

    void windUp() { opened = 0; invalidate(); }

    @Override
    protected void onDraw(Canvas c) {
        long now = getDrawingTime();
        if (opened == 0) opened = now;
        float t = ValueAnimator.areAnimatorsEnabled() ? Math.min(1, (now - opened) / (float) WIND_MS) : 1;
        float turns = hours * (1 - (1 - t) * (1 - t) * (1 - t));

        float out = getResources().getDimension(R.dimen.coil) / 2, in = out * 0.66f, x = getWidth() / 2f, y = out + 4 * dp;
        p.setStyle(Paint.Style.FILL);
        p.setColor(plate);
        c.drawCircle(x, y, out, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(1.5f * dp);
        p.setColor(edge);
        c.drawCircle(x, y, out - dp, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(bg);
        c.drawCircle(x, y, in - 7 * dp, p);
        if (hours > 0) {
            float space = Math.min(12 * dp, (out - 8 * dp - in) / Math.max(1, turns)), thick = space * 0.86f, r = out - 8 * dp - thick / 2;
            coil.rewind();
            int steps = Math.max(8, Math.round(turns * 60));
            for (int i = 0; i <= steps; i++) { // from the inside out; the end is at nine o'clock and points down
                float left = turns * (steps - i) / steps;
                double a = Math.PI + left * 2 * Math.PI;
                float px = x + (float) Math.cos(a) * (r - space * left), py = y + (float) Math.sin(a) * (r - space * left);
                if (i == 0) coil.moveTo(px, py); else coil.lineTo(px, py);
            }
            float ex = 36 * dp, h = getHeight(); // down to the list, as wide as the strand there
            tail.rewind();
            tail.moveTo(x - r, y);
            tail.cubicTo(x - r, y + out * 0.75f, ex, y + out * 0.45f, ex, h - 12 * dp);
            tail.lineTo(ex, h + 8 * dp);
            for (int light = 0; light < 2; light++) {
                // many hours make thin turns: the strand gets wider on its way down, so there is no lump where it leaves
                tailLine.setPath(tail, false);
                for (int i = 0; i < PIECES; i++) {
                    float s = i / (float) PIECES, wide = thick + (11 * dp - thick) * Math.min(1, s * 1.6f);
                    piece.rewind();
                    tailLine.getSegment(tailLine.getLength() * s, tailLine.getLength() * (i + 1) / PIECES, piece, true);
                    Spool.strand(c, p, piece, rgb, wide, light == 1);
                }
                Spool.strand(c, p, coil, rgb, thick, light == 1);
            }
        }
        if (t < 1) postInvalidateOnAnimation();
    }
}
