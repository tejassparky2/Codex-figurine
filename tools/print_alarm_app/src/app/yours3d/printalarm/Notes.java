package app.yours3d.printalarm;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.media.AudioAttributes;
import android.net.Uri;

import java.util.List;

/** Notifications: the ringing alarm (opens the full screen) and missed alarms. */
final class Notes {
    static final int RING_NOTE = 1;
    static final String RING = "ring";
    private static final String RING_QUIET = "ring_open"; // no pop-up over the ring screen itself
    private static final String MISSED = "missed_loud"; // v3.15: HIGH (the old "missed" was DEFAULT and could not be raised)
    private static final String SOON = "soon";      // heads-up 5 minutes before a pause
    private static final int SOON_NOTE = 3;
    private static final String LOST = "lost";      // v3.17: the website is not reached: sounds once at alarm volume
    private static final int LOST_NOTE = 4, READY_NOTE = 5;
    private static final String READY = "ready";    // v3.18: the alarms of a new print are set: quiet

    private Notes() {}

    static NotificationManager manager(Context c) {
        NotificationManager m = c.getSystemService(NotificationManager.class);
        NotificationChannel ring = new NotificationChannel(RING, c.getString(R.string.channel_ring), NotificationManager.IMPORTANCE_HIGH);
        ring.setSound(null, null); // RingService plays the sound on the alarm volume
        ring.enableVibration(false);
        ring.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        m.createNotificationChannel(ring);
        m.createNotificationChannel(new NotificationChannel(RING_QUIET, c.getString(R.string.channel_ring_open), NotificationManager.IMPORTANCE_LOW));
        m.deleteNotificationChannel("missed");
        NotificationChannel missed = new NotificationChannel(MISSED, c.getString(R.string.channel_missed), NotificationManager.IMPORTANCE_HIGH);
        missed.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        m.createNotificationChannel(missed);
        NotificationChannel soon = new NotificationChannel(SOON, c.getString(R.string.channel_soon), NotificationManager.IMPORTANCE_HIGH);
        soon.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        m.createNotificationChannel(soon);
        NotificationChannel lost = new NotificationChannel(LOST, c.getString(R.string.channel_lost), NotificationManager.IMPORTANCE_HIGH);
        lost.setSound(Uri.parse("android.resource://" + c.getPackageName() + "/" + R.raw.beacon), new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_ALARM).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
        lost.enableVibration(true);
        lost.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        m.createNotificationChannel(lost);
        m.createNotificationChannel(new NotificationChannel(READY, c.getString(R.string.channel_ready), NotificationManager.IMPORTANCE_LOW));
        return m;
    }

    static Notification ringing(Context c, List<AlarmBook.Entry> ringing, boolean screenOpen) {
        manager(c);
        PendingIntent full = PendingIntent.getActivity(c, 1,
                new Intent(c, RingActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE);
        String first = ringing.isEmpty() ? null : ringing.get(0).id; // v3.15: the buttons answer this one only
        Notification.Builder b = new Notification.Builder(c, screenOpen ? RING_QUIET : RING)
                .setSmallIcon(R.drawable.ic_note)
                .setContentTitle(c.getString(!ringing.isEmpty() && ringing.get(0).isEnd() ? R.string.print_finished : R.string.printer_pause))
                .setContentText(texts(ringing))
                .setStyle(new Notification.BigTextStyle().bigText(texts(ringing)))
                .setCategory(Notification.CATEGORY_ALARM)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setOngoing(true)
                .setContentIntent(full)
                .addAction(action(c, R.string.snooze, RingService.SNOOZE, first))
                .addAction(action(c, R.string.later, RingService.LATER, first))
                .addAction(action(c, R.string.stop, RingService.STOP, first));
        if (!screenOpen) b.setFullScreenIntent(full, true);
        return b.build();
    }

    private static Notification.Action action(Context c, int label, String what, String id) {
        PendingIntent p = PendingIntent.getService(c, 0, new Intent(c, RingService.class).setAction(what).putExtra("id", id),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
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

    /** v3.17: pauses may be missed: the website is not reached. */
    static void lost(Context c, String text, boolean loud) {
        PendingIntent open = PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        manager(c).notify(LOST_NOTE, new Notification.Builder(c, loud ? LOST : MISSED)
                .setSmallIcon(R.drawable.ic_note)
                .setContentTitle(c.getString(R.string.lost_title))
                .setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text))
                .setCategory(Notification.CATEGORY_ALARM)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setContentIntent(open)
                .setAutoCancel(true)
                .build());
    }

    /** v3.18: a new print's alarms are on the phone: from now on they ring with no internet too. No sound. */
    static void ready(Context c, String name, int alarms) {
        PendingIntent open = PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        manager(c).notify(READY_NOTE, new Notification.Builder(c, READY)
                .setSmallIcon(R.drawable.ic_note)
                .setContentTitle(c.getResources().getQuantityString(R.plurals.ready_title, alarms, alarms))
                .setContentText(c.getString(R.string.ready_text, name))
                .setStyle(new Notification.BigTextStyle().bigText(c.getString(R.string.ready_text, name)))
                .setContentIntent(open)
                .setAutoCancel(true)
                .build());
    }

    static void lostLoud(Context c, String text) {
        lost(c, text, true);
        new android.os.Handler(android.os.Looper.getMainLooper()).post(() -> Through.once(c)); // v3.18: also through Do not disturb
    }

    static void lostGone(Context c) { c.getSystemService(NotificationManager.class).cancel(LOST_NOTE); }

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
