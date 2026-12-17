package app.yours3d.printalarm;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.SystemClock;
import android.view.View;
import android.widget.RemoteViews;

import java.util.List;

/** Home screen widget: the next swap with a running countdown. */
public class NextWidget extends AppWidgetProvider {
    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) { m.updateAppWidget(ids, views(c, Alarms.book(c))); }

    static void refresh(Context c, AlarmBook b) {
        try {
            AppWidgetManager m = c.getSystemService(AppWidgetManager.class);
            int[] ids = m.getAppWidgetIds(new ComponentName(c, NextWidget.class));
            if (ids.length > 0) m.updateAppWidget(ids, views(c, b));
        } catch (RuntimeException notReady) {
            // before the first unlock there is no widget; an alarm must never fail because of it
        }
    }

    private static RemoteViews views(Context c, AlarmBook b) {
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget);
        v.setOnClickPendingIntent(R.id.root,
                PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE));
        List<AlarmBook.Entry> waiting = b.waiting(), coming = b.coming();
        AlarmBook.Entry e = !waiting.isEmpty() ? waiting.get(0) : coming.isEmpty() ? null : coming.get(0);
        v.setViewVisibility(R.id.left, e == null ? View.GONE : View.VISIBLE);
        v.setViewVisibility(R.id.pair, e == null ? View.GONE : View.VISIBLE);
        v.setViewVisibility(R.id.what, e == null ? View.GONE : View.VISIBLE);
        if (e == null) {
            v.setTextViewText(R.id.label, c.getString(R.string.widget_none));
            return v;
        }
        long at = e.waiting ? e.at : e.due();
        v.setImageViewBitmap(R.id.pair, Spool.pairBitmap(c, Ui.dp(c, 72), Ui.dp(c, 46), e.swap));
        v.setTextViewText(R.id.label, e.waiting ? c.getString(R.string.widget_waiting)
                : c.getString(R.string.two_parts, When.weekday(at), When.clock(c, at)));
        v.setTextViewText(R.id.what, e.swap.hasColours() ? c.getString(R.string.from_to, e.swap.from, e.swap.to) : e.text);
        v.setChronometerCountDown(R.id.left, !e.waiting);
        v.setChronometer(R.id.left, SystemClock.elapsedRealtime() + at - System.currentTimeMillis(), null, true);
        return v;
    }
}
