package app.yours3d.workspace;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.os.SystemClock;
import android.text.TextPaint;
import android.text.TextUtils;
import android.view.MotionEvent;
import android.view.View;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.List;
import java.util.Locale;
import java.util.Random;

/** The top card: a greeting with his name, the date, a fun line and a little Yours3D cube that turns. Tap it: the cube
 *  spins, confetti flies and a new line comes. It moves only for a few seconds after opening or a tap (battery). */
final class Hero extends View {
    static final String[] LINES = {
        "Let's make something lovely today", "Small figures, big smiles", "Orders first, chai second",
        "Nozzles warm, ideas hot", "Every smile starts as a sketch", "Ship it with a bow on top",
        "Today's a good day to print", "Painted, packed, perfect", "One more happy customer coming up",
        "You've got this", "Make it, then make it pretty", "Tiny people, huge joy"};

    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), face = new Paint(Paint.ANTI_ALIAS_FLAG),
        edge = new Paint(Paint.ANTI_ALIAS_FLAG), bit = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final TextPaint big = new TextPaint(Paint.ANTI_ALIAS_FLAG), small = new TextPaint(Paint.ANTI_ALIAS_FLAG),
        fun = new TextPaint(Paint.ANTI_ALIAS_FLAG);
    private final RectF box = new RectF();
    private final Path clip = new Path(), quad = new Path();
    private final Random rnd = new Random();
    private final List<float[]> bits = new ArrayList<>();      // x, y, vx, vy, turn, spin, colour, size, life
    private String name = "", sub = "", line;
    private long until, last;
    private float angle = 0.6f, speed = 0.7f;
    private LinearGradient bg;
    private int bgKey;
    private final float[][] v = new float[8][2];
    private final float[] depth = new float[8], fd = new float[6];
    private final Integer[] order = {0, 1, 2, 3, 4, 5};
    private final java.util.Comparator<Integer> back = (a, b) -> Float.compare(fd[a], fd[b]);

    Hero(Context c) {
        super(c);
        big.setTypeface(Typeface.create("sans-serif-black", Typeface.NORMAL));
        big.setTextSize(Look.sp(c, 26));
        small.setTextSize(Look.sp(c, 14));
        fun.setTextSize(Look.sp(c, 14));
        fun.setTypeface(Typeface.create("sans-serif-medium", Typeface.ITALIC));
        edge.setStyle(Paint.Style.STROKE);
        edge.setStrokeJoin(Paint.Join.ROUND);
        edge.setStrokeWidth(Look.px(c, 1.6f));
        line = LINES[rnd.nextInt(LINES.length)];
        setContentDescription("Greeting. Tap for confetti");
        setClickable(true);
        wake(2600);
    }

    void set(String n, String s) {
        name = n == null ? "" : n.trim();
        sub = s;
        invalidate();
    }

    /** Confetti from the cube, a faster spin and a new line. */
    void party() {
        float cx = getWidth() - Look.px(getContext(), 62), cy = getHeight() * 0.42f;
        int[] cols = {Look.GOLD, Look.GOLD2, 0xFFFFFFFF, Look.ICE, 0xFFFF6FB5, 0xFF5BE3B0};
        for (int i = 0; i < 46; i++) {
            double a = rnd.nextDouble() * Math.PI * 2;
            float v = Look.px(getContext(), 140 + rnd.nextInt(260));
            bits.add(new float[] {cx, cy, (float) Math.cos(a) * v, (float) Math.sin(a) * v - Look.px(getContext(), 160),
                rnd.nextFloat() * 6f, (rnd.nextFloat() - 0.5f) * 14f, cols[rnd.nextInt(cols.length)], Look.px(getContext(), 4 + rnd.nextInt(5)), 1.6f});
        }
        String old = line;
        while (line.equals(old)) line = LINES[rnd.nextInt(LINES.length)];
        speed = 7f;
        wake(2600);
    }

    private void wake(long ms) {
        until = SystemClock.uptimeMillis() + ms;
        last = 0;
        postInvalidateOnAnimation();
    }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (e.getAction() == MotionEvent.ACTION_UP) {
            party();
            performClick();
        }
        return true;
    }

    @Override
    public boolean performClick() {
        return super.performClick();
    }

    @Override
    protected void onMeasure(int w, int h) {
        setMeasuredDimension(MeasureSpec.getSize(w), Look.px(getContext(), 168));
    }

    private static String hello() {
        int h = Calendar.getInstance().get(Calendar.HOUR_OF_DAY);
        return h < 5 ? "Up late" : h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : h < 22 ? "Good evening" : "Up late";
    }

    @Override
    protected void onDraw(Canvas c) {
        Context x = getContext();
        float w = getWidth(), h = getHeight(), r = Look.px(x, 28);
        long now = SystemClock.uptimeMillis();
        float dt = last == 0 ? 0.016f : Math.min(0.05f, (now - last) / 1000f);
        last = now;
        angle += speed * dt;
        speed += (0.7f - speed) * Math.min(1f, dt * 1.4f);

        box.set(0, 0, w, h);
        clip.reset();
        clip.addRoundRect(box, r, r, Path.Direction.CW);
        c.save();
        c.clipPath(clip);
        if (bg == null || bgKey != (Look.GOLD ^ Look.GOLD2 * 31) + (int) w * 7 + (int) h) {
            bgKey = (Look.GOLD ^ Look.GOLD2 * 31) + (int) w * 7 + (int) h;
            bg = new LinearGradient(0, 0, w, h, Look.GOLD, Look.GOLD2, Shader.TileMode.CLAMP);
        }
        fill.setColor(0xFFFFFFFF);      // full strength: the bubbles below leave the paint see-through
        fill.setShader(bg);
        c.drawRect(box, fill);
        fill.setShader(null);
        // soft floating bubbles
        float t = now / 1000f;
        fill.setColor(0x22FFFFFF);
        c.drawCircle(w * 0.18f + 14 * (float) Math.sin(t * 0.7), h * 1.02f, h * 0.55f, fill);
        fill.setColor(0x18FFFFFF);
        c.drawCircle(w * 0.86f, h * 0.05f + 10 * (float) Math.cos(t * 0.6), h * 0.5f, fill);
        fill.setColor(0x14000000);
        c.drawCircle(w * 0.62f + 12 * (float) Math.cos(t * 0.5), h * 1.1f, h * 0.35f, fill);

        cube(c, w - Look.px(x, 62), h * 0.44f, Look.px(x, 34));

        float left = Look.px(x, 22), maxw = w - left - Look.px(x, 120);
        big.setColor(0xFF14161A);
        String hi = hello() + (name.isEmpty() ? "" : ",");
        c.drawText(hi, left, Look.px(x, 50), big);
        if (!name.isEmpty()) {
            CharSequence n = TextUtils.ellipsize(name, big, maxw, TextUtils.TruncateAt.END);
            c.drawText(n, 0, n.length(), left, Look.px(x, 84), big);
        }
        float y = name.isEmpty() ? Look.px(x, 80) : Look.px(x, 112);
        small.setColor(0xCC14161A);
        CharSequence s = TextUtils.ellipsize(sub, small, maxw, TextUtils.TruncateAt.END);
        c.drawText(s, 0, s.length(), left, y, small);
        fun.setColor(0xFF14161A);
        CharSequence f = TextUtils.ellipsize("\u201C" + line + "\u201D", fun, w - left * 2, TextUtils.TruncateAt.END);
        c.drawText(f, 0, f.length(), left, h - Look.px(x, 20), fun);

        // confetti
        for (int i = bits.size() - 1; i >= 0; i--) {
            float[] b = bits.get(i);
            b[0] += b[2] * dt; b[1] += b[3] * dt; b[3] += Look.px(x, 520) * dt; b[2] *= 0.985f; b[4] += b[5] * dt; b[8] -= dt;
            if (b[8] <= 0 || b[1] > h + 20) { bits.remove(i); continue; }
            bit.setColor((int) b[6]);
            bit.setAlpha((int) (255 * Math.min(1f, b[8] * 2)));
            c.save();
            c.translate(b[0], b[1]);
            c.rotate((float) Math.toDegrees(b[4]));
            c.drawRect(-b[7], -b[7] * 0.45f, b[7], b[7] * 0.45f, bit);
            c.restore();
        }
        c.restore();
        if (now < until || !bits.isEmpty()) postInvalidateOnAnimation();
    }

    private static final int[][] faces = {{0, 1, 3, 2}, {4, 6, 7, 5}, {0, 4, 5, 1}, {2, 3, 7, 6}, {0, 2, 6, 4}, {1, 5, 7, 3}};
    private static final int[] shade = {0xFFF3EDE2, 0xFFF3EDE2, 0xFFFFFFFF, 0xFFD8CFBF, 0xFFE4DCCD, 0xFFE4DCCD};

    /** A turning cube seen from a little above: three faces in white, light and the theme colour. */
    private void cube(Canvas c, float cx, float cy, float s) {
        double ca = Math.cos(angle), sa = Math.sin(angle), tilt = 0.52, ct = Math.cos(tilt), st = Math.sin(tilt);
        for (int i = 0; i < 8; i++) {
            double px = (i & 1) == 0 ? -1 : 1, py = (i & 2) == 0 ? -1 : 1, pz = (i & 4) == 0 ? -1 : 1;
            double rx = px * ca + pz * sa, rz = -px * sa + pz * ca;
            double ry = py * ct - rz * st, rz2 = py * st + rz * ct;
            v[i][0] = cx + (float) rx * s;
            v[i][1] = cy + (float) ry * s;
            depth[i] = (float) rz2;
        }
        // draw back to front
        for (int k = 0; k < 6; k++) { fd[k] = 0; for (int j : faces[k]) fd[k] += depth[j]; }
        java.util.Arrays.sort(order, back);
        for (int k : order) {
            int[] q = faces[k];
            float cross = (v[q[1]][0] - v[q[0]][0]) * (v[q[2]][1] - v[q[0]][1]) - (v[q[1]][1] - v[q[0]][1]) * (v[q[2]][0] - v[q[0]][0]);
            if (cross >= 0) continue;
            quad.reset();
            quad.moveTo(v[q[0]][0], v[q[0]][1]);
            for (int j = 1; j < 4; j++) quad.lineTo(v[q[j]][0], v[q[j]][1]);
            quad.close();
            face.setColor(shade[k]);
            c.drawPath(quad, face);
            edge.setColor(0x6614161A);
            c.drawPath(quad, edge);
        }
    }
}
