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
                .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "printalarm:start").acquire(15_000);
        AlarmBook.Entry e = Alarms.fired(c, intent.getData().getSchemeSpecificPart());
        if (e == null) return;
        Feed.rang(c, e.id); // the live feed leaves it alone from now on
        try {
            c.startForegroundService(new Intent(c, RingService.class).setAction(RingService.RING).putExtra("id", e.id));
        } catch (RuntimeException refused) {
            Notes.missed(c, e); // Android refused the sound: at least show it
        }
    }
}
