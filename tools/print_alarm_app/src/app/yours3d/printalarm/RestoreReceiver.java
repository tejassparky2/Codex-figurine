package app.yours3d.printalarm;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Android forgets alarms on a restart and on an app update: set them again. */
public class RestoreReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        String a = intent.getAction();
        if (!Intent.ACTION_LOCKED_BOOT_COMPLETED.equals(a) && !Intent.ACTION_BOOT_COMPLETED.equals(a)
                && !Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) return;
        Feed.schedule(c, 30_000); // v3.6: follow the website's prints again
        try {
            Alarms.restore(c);
        } catch (SecurityException notAllowed) {
            // Android 12 with "Alarms & reminders" switched off: the app screen says so
        }
    }
}
