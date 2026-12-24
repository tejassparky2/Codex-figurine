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
        final int title;
        final String why;
        final Intent fix;
        final String permission; // ask for this first, else open `fix`
        Problem(int title, String why, Intent fix, String permission) {
            this.title = title; this.why = why; this.fix = fix; this.permission = permission;
        }
    }

    private static final String ZEN = "android.settings.ZEN_MODE_SETTINGS"; // Do not disturb; not named in Android's own list
    private static final String MUTED_FROM = "muted_from", MUTED_LAST = "muted_last";

    private Checks() {}

    /**
     * v3.17: Do not disturb is on now and lets no alarm sound through. Total silence, or "priority only" without
     * alarms (a sleep mode can be set like that): the old check only knew the first one.
     */
    static boolean muted(Context c) {
        NotificationManager n = c.getSystemService(NotificationManager.class);
        int f = n.getCurrentInterruptionFilter();
        if (f == NotificationManager.INTERRUPTION_FILTER_NONE) return true;
        if (f != NotificationManager.INTERRUPTION_FILTER_PRIORITY || Build.VERSION.SDK_INT < 30) return false;
        try {
            NotificationManager.Policy p = n.getConsolidatedNotificationPolicy();
            return p != null && (p.priorityCategories & NotificationManager.Policy.PRIORITY_CATEGORY_ALARMS) == 0;
        } catch (RuntimeException phoneDoesNotSay) {
            return false;
        }
    }

    /** Looks and remembers (it is off again when he opens the app in the morning). True = blocked now. */
    static boolean noteMuted(Context c) {
        boolean m = muted(c);
        long now = System.currentTimeMillis(), from = mutedSince(c);
        if (m) Alarms.prefs(c).edit().putLong(MUTED_FROM, from > 0 ? from : now).putLong(MUTED_LAST, now).commit();
        else if (from > 0) Alarms.prefs(c).edit().putLong(MUTED_FROM, 0).commit();
        return m;
    }

    static long mutedSince(Context c) { return Alarms.prefs(c).getLong(MUTED_FROM, 0); }

    /** Last time it was seen blocking, within the last day, else 0. */
    private static long mutedLast(Context c) {
        long t = Alarms.prefs(c).getLong(MUTED_LAST, 0);
        return System.currentTimeMillis() - t < 24 * 3_600_000L ? t : 0;
    }

    /** He opened the page that fixes it: start fresh. */
    static void seen(Context c, Problem p) {
        if (p.title == R.string.p_silent) Alarms.prefs(c).edit().putLong(MUTED_LAST, 0).putLong(MUTED_FROM, 0).commit();
        if (p.title == R.string.p_held) Feed.heldSeen(c);
    }

    @SuppressLint("BatteryLife") // an alarm clock is the allowed case
    static List<Problem> problems(Context c) {
        List<Problem> l = new ArrayList<>();
        Uri me = Uri.fromParts("package", c.getPackageName(), null);
        NotificationManager notes = Notes.manager(c);
        NotificationChannel ring = notes.getNotificationChannel(Notes.RING);
        boolean on = notes.areNotificationsEnabled();
        if (!on || ring == null || ring.getImportance() < NotificationManager.IMPORTANCE_HIGH) {
            l.add(new Problem(R.string.p_notes, c.getString(R.string.p_notes_why),
                    new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, c.getPackageName()),
                    Build.VERSION.SDK_INT >= 33 && !on ? Manifest.permission.POST_NOTIFICATIONS : null));
        }
        if (Build.VERSION.SDK_INT >= 34 && !notes.canUseFullScreenIntent()) {
            l.add(new Problem(R.string.p_full, c.getString(R.string.p_full_why),
                    new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, me), null));
        }
        if (Build.VERSION.SDK_INT >= 31 && !c.getSystemService(AlarmManager.class).canScheduleExactAlarms()) {
            l.add(new Problem(R.string.p_exact, c.getString(R.string.p_exact_why),
                    new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, me), null));
        }
        if (!c.getSystemService(PowerManager.class).isIgnoringBatteryOptimizations(c.getPackageName())) {
            l.add(new Problem(R.string.p_battery, c.getString(R.string.p_battery_why),
                    new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, me), null));
        }
        noteMuted(c);
        long muted = mutedLast(c);
        if (muted > 0) {
            l.add(new Problem(R.string.p_silent, muted(c) ? c.getString(R.string.p_silent_why)
                    : c.getString(R.string.p_silent_was, When.day(c, muted) + " " + When.clock(c, muted)), new Intent(ZEN), null));
        }
        long[] held = Feed.held(c);
        if (held != null) {
            l.add(new Problem(R.string.p_held, c.getString(R.string.p_held_why, When.clock(c, held[0]), When.clock(c, held[1])),
                    new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, me), null));
        }
        if (otherCopy(c)) {
            l.add(new Problem(R.string.p_two, c.getString(R.string.p_two_why), new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, me), null));
        }
        return l;
    }

    /**
     * v3.15 (review 2026-12-19): Print alarm is installed on the other side too (personal and work). Both copies
     * follow the website, so both would ring and both would send Stop.
     */
    static boolean otherCopy(Context c) {
        try {
            android.os.UserHandle mine = android.os.Process.myUserHandle();
            android.content.pm.LauncherApps apps = c.getSystemService(android.content.pm.LauncherApps.class);
            for (android.os.UserHandle u : c.getSystemService(android.os.UserManager.class).getUserProfiles()) {
                if (!u.equals(mine) && apps.isPackageEnabled(c.getPackageName(), u)) return true;
            }
        } catch (RuntimeException notAllowed) { /* this phone does not say */ }
        return false;
    }
}
