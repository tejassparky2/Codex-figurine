package app.yours3d.printalarm;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.PowerManager;

/** Android calls this at the alarm time. */
public class AlarmReceiver extends BroadcastReceiver {
    static final String SOON_SCHEME = "printalarmsoon";

    @Override
    public void onReceive(Context c, Intent intent) {
        if (intent.getData() == null) return;
        if (SOON_SCHEME.equals(intent.getData().getScheme())) {     // 5 minutes before: a notification, no sound loop
            AlarmBook.Entry s = Alarms.soonDue(c, intent.getData().getSchemeSpecificPart());
            if (s != null) Notes.soon(c, s);
            return;
        }
        // keeps the phone awake until the sound has started
        c.getSystemService(PowerManager.class)
                .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "printalarm:start").acquire(25_000);
        String id = intent.getData().getSchemeSpecificPart();
        AlarmBook.Entry due = Alarms.book(c).get(id);
        if (due != null && !id.endsWith(AlarmBook.END) && Feed.last(c, AlarmBook.group(id)) != null) {
            // v3.20: before EVERY ring, also when it comes back: he may have swapped without touching the phone.
            // v3.8: a pause of a followed print: ask the printer first (at most ~10 s); if it is not there yet the
            // feed moves this alarm later and fired() below says "not yet". No answer: it rings as set.
            PendingResult result = goAsync();
            Context app = c.getApplicationContext();
            new Thread(() -> {
                try {
                    Feed.checkBeforeRing(app);
                    ring(app, id);
                } finally {
                    result.finish();
                }
            }, "ring").start();
            return;
        }
        ring(c, id);
    }

    private static void ring(Context c, String id) {
        AlarmBook.Entry e = Alarms.fired(c, id);
        if (e == null) return;
        Feed.rang(c, e.id); // the live feed leaves it alone from now on
        try {
            c.startForegroundService(new Intent(c, RingService.class).setAction(RingService.RING).putExtra("id", e.id));
        } catch (RuntimeException refused) {
            Diary.add(c, "Android refused the alarm sound: " + e.text);
            Notes.missed(c, e); // Android refused the sound: at least show it
        }
    }
}
