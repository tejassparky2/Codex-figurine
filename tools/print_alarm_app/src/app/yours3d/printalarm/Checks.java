package app.yours3d.printalarm;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.AlarmManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.PowerManager;
import android.provider.Settings;

import java.util.ArrayList;
import java.util.List;

/** What the phone must allow, in plain words, each with the settings page that fixes it. */
final class Checks {
    static final class Problem {
        final int title, why;
        final Intent fix;
        final String permission; // ask for this first, else open `fix`
        Problem(int title, int why, Intent fix, String permission) {
            this.title = title; this.why = why; this.fix = fix; this.permission = permission;
        }
    }

    private Checks() {}

    @SuppressLint("BatteryLife") // an alarm clock is the allowed case
    static List<Problem> problems(Context c) {
        List<Problem> l = new ArrayList<>();
        Uri me = Uri.fromParts("package", c.getPackageName(), null);
        NotificationManager notes = Notes.manager(c);
        NotificationChannel ring = notes.getNotificationChannel(Notes.RING);
        boolean on = notes.areNotificationsEnabled();
        if (!on || ring == null || ring.getImportance() < NotificationManager.IMPORTANCE_HIGH) {
            l.add(new Problem(R.string.p_notes, R.string.p_notes_why,
                    new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, c.getPackageName()),
                    Build.VERSION.SDK_INT >= 33 && !on ? Manifest.permission.POST_NOTIFICATIONS : null));
        }
        if (Build.VERSION.SDK_INT >= 34 && !notes.canUseFullScreenIntent()) {
            l.add(new Problem(R.string.p_full, R.string.p_full_why,
                    new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, me), null));
        }
        if (Build.VERSION.SDK_INT >= 31 && !c.getSystemService(AlarmManager.class).canScheduleExactAlarms()) {
            l.add(new Problem(R.string.p_exact, R.string.p_exact_why,
                    new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, me), null));
        }
        if (!c.getSystemService(PowerManager.class).isIgnoringBatteryOptimizations(c.getPackageName())) {
            l.add(new Problem(R.string.p_battery, R.string.p_battery_why,
                    new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, me), null));
        }
        if (notes.getCurrentInterruptionFilter() == NotificationManager.INTERRUPTION_FILTER_NONE) {
            l.add(new Problem(R.string.p_silent, R.string.p_silent_why, new Intent(Settings.ACTION_SOUND_SETTINGS), null));
        }
        return l;
    }
}
