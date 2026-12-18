package app.yours3d.workspace;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.ColorMatrix;
import android.graphics.ColorMatrixColorFilter;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.text.TextPaint;
import android.text.TextUtils;
import android.util.AttributeSet;
import android.view.View;

/** One work app in the grid. Frozen: grey under a sheet of ice with a snowflake. Always on: a small gold bolt. */
final class AppTile extends View {
    private Apps.App app;
    private Bitmap icon;
    private final Paint pic = new Paint(Paint.FILTER_BITMAP_FLAG | Paint.ANTI_ALIAS_FLAG), ice = new Paint(Paint.ANTI_ALIAS_FLAG),
        line = new Paint(Paint.ANTI_ALIAS_FLAG), badge = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final TextPaint label = new TextPaint(Paint.ANTI_ALIAS_FLAG);
    private final RectF r = new RectF();
    private final Path bolt = new Path();

    AppTile(Context c) { this(c, null); }

    AppTile(Context c, AttributeSet a) {
        super(c, a);
        label.setTextAlign(Paint.Align.CENTER);
        label.setTextSize(Look.sp(c, 12));
        line.setStyle(Paint.Style.STROKE);
        line.setStrokeCap(Paint.Cap.ROUND);
        line.setColor(0xFFFFFFFF);
        setBackground(Look.press(null));
        setFocusable(true);
    }

    void set(Apps.App a) {
        app = a;
        int s = Look.px(getContext(), 52);
        icon = Bitmap.createBitmap(s, s, Bitmap.Config.ARGB_8888);
        if (a.icon != null) {
            Canvas k = new Canvas(icon);
            a.icon.setBounds(0, 0, s, s);
            a.icon.draw(k);
        }
        if (a.frozen) {
            ColorMatrix m = new ColorMatrix();
            m.setSaturation(0);
            pic.setColorFilter(new ColorMatrixColorFilter(m));
            pic.setAlpha(120);
        } else {
            pic.setColorFilter(null);
            pic.setAlpha(255);
        }
        setContentDescription(a.label + (a.frozen ? ", frozen" : a.always ? ", always on" : ""));
        invalidate();
    }

    @Override
    protected void onDraw(Canvas c) {
        if (app == null) return;
        Context x = getContext();
        float s = icon.getWidth(), left = (getWidth() - s) / 2f, top = Look.px(x, 10);
        c.drawBitmap(icon, left, top, pic);
        if (app.frozen) {
            r.set(left - Look.px(x, 4), top - Look.px(x, 4), left + s + Look.px(x, 4), top + s + Look.px(x, 4));
            ice.setColor(Look.ICE);
            ice.setAlpha(70);
            c.drawRoundRect(r, Look.px(x, 16), Look.px(x, 16), ice);
            ice.setStyle(Paint.Style.STROKE);
            ice.setStrokeWidth(Look.px(x, 1.5f));
            ice.setAlpha(170);
            c.drawRoundRect(r, Look.px(x, 16), Look.px(x, 16), ice);
            ice.setStyle(Paint.Style.FILL);
            // snowflake
            float cx = left + s / 2, cy = top + s / 2, f = s * 0.24f;
            line.setStrokeWidth(Look.px(x, 2.2f));
            for (int k = 0; k < 3; k++) {
                double b = Math.PI / 3 * k + Math.PI / 2;
                float dx = f * (float) Math.cos(b), dy = f * (float) Math.sin(b);
                c.drawLine(cx - dx, cy - dy, cx + dx, cy + dy, line);
            }
        } else if (app.always) {
            float bx = left + s - Look.px(x, 2), by = top + s - Look.px(x, 2), br = Look.px(x, 10);
            badge.setColor(Look.BG);
            c.drawCircle(bx, by, br + Look.px(x, 2.5f), badge);
            badge.setColor(Look.GOLD);
            c.drawCircle(bx, by, br, badge);
            float u = br / 10f;
            bolt.reset();
            bolt.moveTo(bx + 1.5f * u, by - 7 * u);
            bolt.lineTo(bx - 4.5f * u, by + 1 * u);
            bolt.lineTo(bx - 0.2f * u, by + 1 * u);
            bolt.lineTo(bx - 1.5f * u, by + 7 * u);
            bolt.lineTo(bx + 4.5f * u, by - 1 * u);
            bolt.lineTo(bx + 0.2f * u, by - 1 * u);
            bolt.close();
            badge.setColor(Look.BG);
            c.drawPath(bolt, badge);
        }
        label.setColor(app.frozen ? Look.ICE : Look.INK);
        CharSequence t = TextUtils.ellipsize(app.label, label, getWidth() - Look.px(x, 8), TextUtils.TruncateAt.END);
        c.drawText(t, 0, t.length(), getWidth() / 2f, top + s + Look.px(x, 22), label);
    }
}
