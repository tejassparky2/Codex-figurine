package app.yours3d.printalarm;

import android.content.Context;
import android.graphics.Canvas;
import android.util.AttributeSet;
import android.view.View;

/** One spool (countdown, ring screen, colour choice) or the pair old + new. */
public class SpoolView extends View {
    private final Spool spool;
    private Swap pair;
    private int colour = Swap.UNKNOWN_COLOUR;
    private float fill = 1;

    public SpoolView(Context c, AttributeSet a) {
        super(c, a);
        spool = new Spool(c);
    }

    void one(int colour, float fill) {
        this.pair = null; this.colour = colour; this.fill = fill;
        invalidate();
    }

    void pair(Swap s) { pair = s; invalidate(); }

    @Override
    protected void onDraw(Canvas c) {
        float w = getWidth(), h = getHeight();
        if (pair != null) { spool.pair(c, w, h, pair); return; }
        spool.draw(c, w / 2, h / 2, Math.min(w, h) / 2, colour, fill, 0);
    }
}
