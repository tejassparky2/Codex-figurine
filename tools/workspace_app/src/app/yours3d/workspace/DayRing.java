package app.yours3d.workspace;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.util.AttributeSet;
import android.view.View;
import android.view.animation.DecelerateInterpolator;

import java.util.Calendar;
import java.util.Locale;

/** The day as a 24-hour ring, midnight at the top: today's work hours in gold, the frozen hours dusted with ice
 *  flakes, a dot for now. In the middle: OPEN or FROZEN, and when that changes. It winds in once when shown and then
 *  only redraws once a minute while on screen. */
final class DayRing extends View {
    private final Paint track = new Paint(Paint.ANTI_ALIAS_FLAG), arc = new Paint(Paint.ANTI_ALIAS_FLAG),
        flake = new Paint(Paint.ANTI_ALIAS_FLAG), dot = new Paint(Paint.ANTI_ALIAS_FLAG), text = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF box = new RectF();
    private float grow = 1f;
    private final Runnable minute = this::minute;

    DayRing(Context c) { this(c, null); }

    DayRing(Context c, AttributeSet a) {
        super(c, a);
        track.setStyle(Paint.Style.STROKE);
        track.setColor(Look.CARD2);
        arc.setStyle(Paint.Style.STROKE);
        arc.setStrokeCap(Paint.Cap.ROUND);
        flake.setStyle(Paint.Style.STROKE);
        flake.setStrokeCap(Paint.Cap.ROUND);
        flake.setColor(Look.ICE);
        text.setTextAlign(Paint.Align.CENTER);
    }

    @Override
    protected void onMeasure(int w, int h) {
        int width = MeasureSpec.getSize(w);
        setMeasuredDimension(width, Math.min(width, Look.px(getContext(), 290)));
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        ValueAnimator va = ValueAnimator.ofFloat(0f, 1f).setDuration(900);
        va.setInterpolator(new DecelerateInterpolator(2f));
        va.addUpdateListener(x -> { grow = (float) x.getAnimatedValue(); invalidate(); });
        va.start();
        minute();
    }

    @Override
    protected void onDetachedFromWindow() {
        removeCallbacks(minute);
        super.onDetachedFromWindow();
    }

    private void minute() {
        invalidate();
        removeCallbacks(minute);
        postDelayed(minute, 60_000 - System.currentTimeMillis() % 60_000 + 200);
    }

    private static float angle(int minutes) {
        return minutes / 1440f * 360f - 90f;
    }

    @Override
    protected void onDraw(Canvas c) {
        Context x = getContext();
        float cx = getWidth() / 2f, cy = getHeight() / 2f, th = Look.px(x, 16), r = Math.min(cx, cy) - th - Look.px(x, 4);
        box.set(cx - r, cy - r, cx + r, cy + r);
        track.setStrokeWidth(th);
        c.drawCircle(cx, cy, r, track);

        Calendar now = Calendar.getInstance();
        long ms = now.getTimeInMillis();
        int nowMin = now.get(Calendar.HOUR_OF_DAY) * 60 + now.get(Calendar.MINUTE);
        boolean on = Freeze.hoursOn(x), in = Freeze.inside(x, now);
        int s = Freeze.start(x), e = Freeze.end(x), sweep = s == e ? 1440 : (e - s + 1440) % 1440;
        boolean workToday = Freeze.workDay(x, now.get(Calendar.DAY_OF_WEEK));

        // gold: today's work hours (all day when there are no work hours)
        arc.setStrokeWidth(th);
        arc.setColor(Look.GOLD);
        if (!on) {
            arc.setAlpha(150);
            c.drawArc(box, -90, 360 * grow, false, arc);
        } else if (workToday) {
            arc.setAlpha(255);
            c.drawArc(box, angle(s), Math.max(0.5f, sweep * 360f / 1440f * grow), false, arc);
        }
        // ice flakes on every frozen hour
        flake.setStrokeWidth(Look.px(x, 1.4f));
        float f = th * 0.32f;
        for (int h = 0; h < 24; h++) {
            int m = h * 60 + 30;
            boolean gold = !on || (workToday && (m - s + 1440) % 1440 < sweep);
            if (gold) continue;
            double a = Math.toRadians(angle(m));
            float fx = cx + r * (float) Math.cos(a), fy = cy + r * (float) Math.sin(a);
            flake.setAlpha((int) (200 * grow));
            for (int k = 0; k < 3; k++) {
                double b = Math.PI / 3 * k;
                float dx = f * (float) Math.cos(b), dy = f * (float) Math.sin(b);
                c.drawLine(fx - dx, fy - dy, fx + dx, fy + dy, flake);
            }
        }
        // hours 0 6 12 18
        text.setColor(Look.DIM);
        text.setTypeface(Typeface.DEFAULT);
        text.setTextSize(Look.sp(x, 11));
        float lr = r - th - Look.px(x, 10);
        for (int h = 0; h < 24; h += 6) {
            double a = Math.toRadians(angle(h * 60));
            c.drawText(String.valueOf(h), cx + lr * (float) Math.cos(a), cy + lr * (float) Math.sin(a) + text.getTextSize() / 3, text);
        }
        // now
        double a = Math.toRadians(angle(Math.round(nowMin * grow)));
        float nx = cx + r * (float) Math.cos(a), ny = cy + r * (float) Math.sin(a);
        dot.setStyle(Paint.Style.FILL);
        dot.setColor(in ? Look.GOLD : Look.ICE);
        c.drawCircle(nx, ny, th * 0.78f, dot);
        dot.setStyle(Paint.Style.STROKE);
        dot.setStrokeWidth(Look.px(x, 3));
        dot.setColor(Look.BG);
        c.drawCircle(nx, ny, th * 0.78f, dot);

        // the middle
        long next = Freeze.nextChange(x, ms);
        String big = in ? "OPEN" : "FROZEN";
        String line2 = !on ? "no work hours set" : next < 0 ? (in ? "all day" : "every day is off")
            : (in ? "freezes " : "wakes ") + when(next, now);
        String line3 = on && next > 0 ? "in " + duration(next - ms) : "";
        text.setColor(in ? Look.GOLD : Look.ICE);
        text.setTypeface(Typeface.create("sans-serif-black", Typeface.NORMAL));
        text.setTextSize(Look.sp(x, 34));
        c.drawText(big, cx, cy - Look.px(x, 2), text);
        text.setTypeface(Typeface.DEFAULT);
        text.setColor(Look.INK);
        text.setTextSize(Look.sp(x, 15));
        c.drawText(line2, cx, cy + Look.px(x, 26), text);
        text.setColor(Look.DIM);
        text.setTextSize(Look.sp(x, 13));
        c.drawText(line3, cx, cy + Look.px(x, 48), text);
        setContentDescription(big + ", " + line2 + " " + line3);
    }

    static String when(long t, Calendar now) {
        Calendar k = Calendar.getInstance();
        k.setTimeInMillis(t);
        String hm = String.format(Locale.ROOT, "%02d:%02d", k.get(Calendar.HOUR_OF_DAY), k.get(Calendar.MINUTE));
        int days = k.get(Calendar.DAY_OF_YEAR) - now.get(Calendar.DAY_OF_YEAR);
        if (days < 0) days += now.getActualMaximum(Calendar.DAY_OF_YEAR);
        if (days == 0) return "at " + hm;
        if (days == 1) return "tomorrow " + hm;
        return k.getDisplayName(Calendar.DAY_OF_WEEK, Calendar.SHORT, Locale.ENGLISH) + " " + hm;
    }

    static String duration(long ms) {
        long m = Math.max(1, (ms + 59_999) / 60_000);
        return m < 60 ? m + " min" : m / 60 + " h " + m % 60 + " min";
    }
}
