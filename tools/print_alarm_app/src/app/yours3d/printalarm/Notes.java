package app.yours3d.printalarm;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;

import java.util.List;

/** Notifications: the ringing alarm (opens the full screen) and missed alarms. */
final class Notes {
    static final int RING_NOTE = 1;
    static final String RING = "ring";
    private static final String RING_QUIET = "ring_open"; // no pop-up over the ring screen itself
    private static final String MISSED = "missed";
    private static final String SOON = "soon";      // heads-up 5 minutes before a pause
    private static final int SOON_NOTE = 3;

    private Notes() {}

    static NotificationManager manager(Context c) {
        NotificationManager m = c.getSystemService(NotificationManager.class);
        NotificationChannel ring = new NotificationChannel(RING, c.getString(R.string.channel_ring), NotificationManager.IMPORTANCE_HIGH);
        ring.setSound(null, null); // RingService plays the sound on the alarm volume
        ring.enableVibration(false);
        ring.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        m.createNotificationChannel(ring);
        m.createNotificationChannel(new NotificationChannel(RING_QUIET, c.getString(R.string.channel_ring_open), NotificationManager.IMPORTANCE_LOW));
        m.createNotificationChannel(new NotificationChannel(MISSED, c.getString(R.string.channel_missed), NotificationManager.IMPORTANCE_DEFAULT));
        NotificationChannel soon = new NotificationChannel(SOON, c.getString(R.string.channel_soon), NotificationManager.IMPORTANCE_HIGH);
        soon.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        m.createNotificationChannel(soon);
        return m;
    }

    static Notification ringing(Context c, List<AlarmBook.Entry> ringing, boolean screenOpen) {
        manager(c);
        PendingIntent full = PendingIntent.getActivity(c, 1,
                new Intent(c, RingActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b = new Notification.Builder(c, screenOpen ? RING_QUIET : RING)
                .setSmallIcon(R.drawable.ic_note)
                .setContentTitle(c.getString(!ringing.isEmpty() && ringing.get(0).isEnd() ? R.string.print_finished : R.string.printer_pause))
                .setContentText(texts(ringing))
                .setStyle(new Notification.BigTextStyle().bigText(texts(ringing)))
                .setCategory(Notification.CATEGORY_ALARM)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setOngoing(true)
                .setContentIntent(full)
                .addAction(action(c, R.string.snooze, RingService.SNOOZE))
                .addAction(action(c, R.string.later, RingService.LATER))
                .addAction(action(c, R.string.stop, RingService.STOP));
        if (!screenOpen) b.setFullScreenIntent(full, true);
        return b.build();
    }

    private static Notification.Action action(Context c, int label, String what) {
        PendingIntent p = PendingIntent.getService(c, 0, new Intent(c, RingService.class).setAction(what), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Action.Builder(null, c.getString(label), p).build();
    }

    static String texts(List<AlarmBook.Entry> l) {
        StringBuilder b = new StringBuilder();
        for (AlarmBook.Entry e : l) b.append(b.length() == 0 ? "" : "\n").append(e.text);
        return b.toString();
    }

    /** "Pause in 5 min, 8:42 pm" with the pause's own text; gone when it rings (or after 6 minutes). */
    static void soon(Context c, AlarmBook.Entry e) {
        PendingIntent open = PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        long left = Math.max(60_000, e.next - System.currentTimeMillis());
        manager(c).notify(e.id, SOON_NOTE, new Notification.Builder(c, SOON)
                .setSmallIcon(R.drawable.ic_note)
                .setContentTitle(c.getString(R.string.pause_soon, When.span(left), When.clock(c, e.next)))
                .setContentText(e.text)
                .setStyle(new Notification.BigTextStyle().bigText(e.text))
                .setCategory(Notification.CATEGORY_REMINDER)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setContentIntent(open)
                .setAutoCancel(true)
                .setTimeoutAfter(left + 60_000)
                .build());
    }

    static void soonGone(Context c, String id) {
        c.getSystemService(NotificationManager.class).cancel(id, SOON_NOTE);
    }

    static void missed(Context c, AlarmBook.Entry e) {
        PendingIntent open = PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        manager(c).notify(e.id, 2, new Notification.Builder(c, MISSED)
                .setSmallIcon(R.drawable.ic_note)
                .setContentTitle(c.getString(R.string.missed, When.clock(c, e.at)))
                .setContentText(e.text)
                .setStyle(new Notification.BigTextStyle().bigText(e.text))
                .setContentIntent(open)
                .setAutoCancel(true)
                .build());
    }
}
