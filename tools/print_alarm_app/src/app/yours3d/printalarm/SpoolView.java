package app.yours3d.printalarm;

import android.content.Context;
import android.graphics.Canvas;
import android.util.AttributeSet;
import android.view.View;

/** One spool (countdown, ring screen, colour choice) or the pair old + new. */
public class SpoolView extends View {
    private static final float TURN_PER_SECOND = 24;
    private final Spool spool;
    private Swap pair;
    private int colour = Swap.UNKNOWN_COLOUR;
    private float fill = 1, turn;
    private boolean turning;
    private long last;

    public SpoolView(Context c, AttributeSet a) {
        super(c, a);
        spool = new Spool(c);
    }

    void one(int colour, float fill) {
        this.pair = null; this.colour = colour; this.fill = fill;
        invalidate();
    }

    void pair(Swap s) { pair = s; invalidate(); }

    void turning(boolean on) { turning = on; last = 0; invalidate(); }

    @Override
    protected void onDraw(Canvas c) {
        float w = getWidth(), h = getHeight();
        if (pair != null) { spool.pair(c, w, h, pair); return; }
        spool.draw(c, w / 2, h / 2, Math.min(w, h) / 2, colour, fill, turn);
        // stands still when he switched animations off on the phone
        if (turning && android.animation.ValueAnimator.areAnimatorsEnabled()) {
            long now = getDrawingTime();
            if (last > 0) turn = (turn + (now - last) * TURN_PER_SECOND / 1000) % 360;
            last = now;
            postInvalidateOnAnimation();
        }
    }
}
