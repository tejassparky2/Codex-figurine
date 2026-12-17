package app.yours3d.printalarm;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.os.Bundle;
import android.util.AttributeSet;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;
import android.view.accessibility.AccessibilityNodeInfo;

/** Winds time on a spool: one turn is one hour, one click is one minute. */
public class DialView extends View {
    static final int MAX = 71 * 60 + 59;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path = new Path();
    private final int plate, edge, ink, soft, bg;
    private int rgb = Swap.UNKNOWN_COLOUR, minutes = 60;
    private float angle, exact;
    private boolean dragging;
    Runnable onChange;

    public DialView(Context c, AttributeSet a) {
        super(c, a);
        plate = c.getColor(R.color.plate);
        edge = c.getColor(R.color.plate_edge);
        ink = c.getColor(R.color.ink);
        soft = c.getColor(R.color.soft);
        bg = c.getColor(R.color.bg);
        setFocusable(true);
    }

    void colour(int rgb) { this.rgb = rgb; invalidate(); }

    int minutes() { return minutes; }

    void minutes(int m) {
        minutes = Math.max(0, Math.min(MAX, m));
        setContentDescription(minutes / 60 + " h " + minutes % 60 + " min");
        invalidate();
    }

    private float dp(float v) { return v * getResources().getDisplayMetrics().density; }

    private float outer() { return Math.min(getWidth(), getHeight()) / 2f - dp(30); }

    private float inner() { return outer() * 0.60f; }

    @Override
    protected void onDraw(Canvas c) {
        float x = getWidth() / 2f, y = getHeight() / 2f, out = outer(), in = inner(), turns = minutes / 60f;
        p.setShader(null);
        p.setStrokeCap(Paint.Cap.ROUND);
        for (int i = 0; i < 60; i++) { // minute marks; the ones already wound are strong
            boolean five = i % 5 == 0;
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(dp(five ? 2.5f : 1.5f));
            p.setColor(i <= minutes % 60 ? ink : edge);
            double a = Math.toRadians(i * 6 - 90);
            float s = (float) Math.sin(a), k = (float) Math.cos(a), r1 = out + dp(14), r2 = r1 + dp(five ? 9 : 5);
            c.drawLine(x + k * r1, y + s * r1, x + k * r2, y + s * r2, p);
        }
        p.setStyle(Paint.Style.FILL);
        p.setColor(plate);
        c.drawCircle(x, y, out + dp(6), p);
        p.setColor(bg);
        c.drawCircle(x, y, in - dp(6), p);
        if (minutes == 0) { knob(c, x, y - out + dp(5)); return; }

        // the filament: a real spiral, the newest turn outside
        float space = Math.min(dp(12), (out - in) / (float) Math.ceil(turns)), thick = space * 0.86f;
        path.rewind();
        int steps = Math.max(2, Math.round(turns * 60));
        for (int i = 0; i <= steps; i++) {
            float turn = turns * i / steps, r = out - dp(1) - thick / 2 - space * (turns - turn);
            double a = turn * 2 * Math.PI - Math.PI / 2;
            float px = x + (float) Math.cos(a) * r, py = y + (float) Math.sin(a) * r;
            if (i == 0) path.moveTo(px, py); else path.lineTo(px, py);
        }
        Spool.strand(c, p, path, rgb, thick);
        double a = turns * 2 * Math.PI - Math.PI / 2;
        float r = out - dp(1) - thick / 2;
        knob(c, x + (float) Math.cos(a) * r, y + (float) Math.sin(a) * r);
    }

    private void knob(Canvas c, float x, float y) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(bg);
        c.drawCircle(x, y, dp(dragging ? 20 : 17), p);
        p.setColor(ink);
        c.drawCircle(x, y, dp(dragging ? 16 : 13), p);
        p.setColor(0xFF000000 | rgb);
        c.drawCircle(x, y, dp(dragging ? 9 : 7), p);
    }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        float dx = e.getX() - getWidth() / 2f, dy = e.getY() - getHeight() / 2f, d = (float) Math.hypot(dx, dy);
        float now = (float) Math.toDegrees(Math.atan2(dy, dx)) + 90;
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                if (d < inner() - dp(10) || d > outer() + dp(30)) return false; // the middle scrolls the page
                getParent().requestDisallowInterceptTouchEvent(true);
                dragging = true;
                angle = now;
                exact = minutes;
                invalidate();
                return true;
            case MotionEvent.ACTION_MOVE:
                float by = now - angle;
                while (by > 180) by -= 360;
                while (by < -180) by += 360;
                angle = now;
                exact = Math.max(0, Math.min(MAX, exact + by / 6));
                if (Math.round(exact) != minutes) {
                    minutes(Math.round(exact));
                    performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
                    if (onChange != null) onChange.run();
                }
                return true;
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL:
                if (e.getActionMasked() == MotionEvent.ACTION_UP) performClick();
                dragging = false;
                invalidate();
                return true;
            default:
                return true;
        }
    }

    @Override
    public boolean performClick() { return super.performClick(); }

    @Override
    public void onInitializeAccessibilityNodeInfo(AccessibilityNodeInfo i) {
        super.onInitializeAccessibilityNodeInfo(i);
        i.setClassName("android.widget.SeekBar");
        i.addAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_SCROLL_FORWARD);
        i.addAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_SCROLL_BACKWARD);
    }

    @Override
    public boolean performAccessibilityAction(int action, Bundle args) {
        int by = action == AccessibilityNodeInfo.ACTION_SCROLL_FORWARD ? 5 : action == AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD ? -5 : 0;
        if (by == 0) return super.performAccessibilityAction(action, args);
        minutes(minutes + by);
        if (onChange != null) onChange.run();
        return true;
    }
}
