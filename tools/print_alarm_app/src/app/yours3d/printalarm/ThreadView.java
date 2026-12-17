package app.yours3d.printalarm;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.util.AttributeSet;
import android.view.View;

/** One strand of filament down the list: the old colour ends in a cut, the new one starts. */
public class ThreadView extends View {
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path cut = new Path(), line = new Path();
    private Swap swap = Swap.NONE;
    private boolean end;

    public ThreadView(Context c, AttributeSet a) { super(c, a); }

    /** end: the print is finished, no new strand starts. */
    void swap(Swap s, boolean end) { swap = s; this.end = end; invalidate(); }

    @Override
    protected void onDraw(Canvas c) {
        float dp = getResources().getDisplayMetrics().density, x = getWidth() / 2f, mid = getHeight() / 2f, half = 5.5f * dp, gap = 2.5f * dp;
        int from = swap.strand(), to = swap.hasColours() ? swap.toColour : from;
        piece(c, from, x, -half, mid, half, gap, true);
        if (!end) piece(c, to, x, mid, getHeight() + half, half, gap, false);
    }

    private void piece(Canvas c, int rgb, float x, float top, float bottom, float half, float gap, boolean upper) {
        float a = half * 0.6f; // cut slantwise, as one cuts filament
        cut.rewind();
        if (upper) { cut.moveTo(x - half, top); cut.lineTo(x + half, top); cut.lineTo(x + half, bottom - gap - a); cut.lineTo(x - half, bottom - gap + a); }
        else { cut.moveTo(x + half, top + gap - a); cut.lineTo(x + half, bottom); cut.lineTo(x - half, bottom); cut.lineTo(x - half, top + gap + a); }
        cut.close();
        line.rewind();
        line.moveTo(x, top - half);
        line.lineTo(x, bottom + half);
        c.save();
        c.clipPath(cut);
        Spool.strand(c, p, line, rgb, half * 2);
        c.restore();
    }
}
