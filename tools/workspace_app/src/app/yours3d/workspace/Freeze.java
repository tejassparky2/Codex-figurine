package app.yours3d.workspace;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.app.admin.DevicePolicyManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

import java.util.Calendar;
import java.util.HashSet;
import java.util.Set;

/** Freeze = the app is hidden on the work side (Island/Shelter "freeze"): it cannot run at all, so no alarms, jobs,
 *  syncs or pushes wake it; its icon goes away until it is unfrozen here; data and accounts are kept.
 *  v1.1 froze by "suspending" (grey icon). Measured on the pretend phone 2026-12-18: a suspended work app still woke at its
 *  alarm and ran (only its screen and notification were blocked), so it saved no battery. Apps v1.1 suspended are
 *  moved to the hidden freeze by migrate().
 *  Work hours = every work app frozen outside the hours, except the "always on" ones (the print alarm, so pause
 *  alarms still ring at night); Shelter's auto-freeze, but on a clock. Only the apps the clock froze are unfrozen
 *  in the morning: an app he froze by hand stays frozen. */
public final class Freeze extends BroadcastReceiver {
    static final String PRINT_ALARM = "app.yours3d.printalarm";

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("work", Context.MODE_PRIVATE);
    }

    static Set<String> frozen(Context c) {
        return new HashSet<>(prefs(c).getStringSet("frozen", new HashSet<String>()));
    }

    static boolean isFrozen(Context c, String pkg) {
        return frozen(c).contains(pkg);
    }

    /** Returns the apps Android refused to freeze (apps it protects). */
    static Set<String> set(Context c, Set<String> pkgs, boolean frozen) {
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        Set<String> refused = new HashSet<>(), all = frozen(c);
        for (String p : pkgs) {
            boolean ok;
            try { ok = dpm.setApplicationHidden(Policy.admin(c), p, frozen) || dpm.isApplicationHidden(Policy.admin(c), p) == frozen; }
            catch (RuntimeException e) { ok = false; }
            if (!ok) refused.add(p);
            else if (frozen) all.add(p);
            else all.remove(p);
        }
        prefs(c).edit().putStringSet("frozen", all).apply();
        return refused;
    }

    /** Taken off the work side: no longer counted as frozen. */
    static void forget(Context c, String pkg) {
        Set<String> all = frozen(c);
        if (all.remove(pkg)) prefs(c).edit().putStringSet("frozen", all).apply();
    }

    /** Once, after the update from v1.1: its grey (suspended) apps become hidden-frozen. */
    static void migrate(Context c, Set<String> workApps) {
        if (prefs(c).getBoolean("migrated12", false) || workApps == null || !Policy.isWorkSide(c)) return;
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        Set<String> was = new HashSet<>();
        for (String p : workApps) {
            try { if (dpm.isPackageSuspended(Policy.admin(c), p)) was.add(p); } catch (Exception ignored) { /* not ours */ }
        }
        if (!was.isEmpty()) {
            try { dpm.setPackagesSuspended(Policy.admin(c), was.toArray(new String[0]), false); } catch (RuntimeException ignored) { /* stays grey */ }
            set(c, was, true);
        }
        prefs(c).edit().putBoolean("migrated12", true).apply();
    }

    static Set<String> always(Context c) {
        Set<String> d = new HashSet<>();
        d.add(PRINT_ALARM);
        return new HashSet<>(prefs(c).getStringSet("always", d));
    }

    static void setAlways(Context c, String pkg, boolean on) {
        Set<String> s = always(c);
        if (on) s.add(pkg); else s.remove(pkg);
        prefs(c).edit().putStringSet("always", s).apply();
    }

    // ------------------------------------------------------------ work hours

    static boolean hoursOn(Context c) { return prefs(c).getBoolean("hours", false); }
    static int start(Context c) { return prefs(c).getInt("start", 9 * 60); }     // minutes after midnight
    static int end(Context c) { return prefs(c).getInt("end", 23 * 60); }

    static boolean insideHours(Context c, Calendar now) {
        int m = now.get(Calendar.HOUR_OF_DAY) * 60 + now.get(Calendar.MINUTE), s = start(c), e = end(c);
        return s <= e ? (m >= s && m < e) : (m >= s || m < e);    // e.g. 21:00 to 04:00 crosses midnight
    }

    /** Bring the apps in line with the clock, then wake again at the next start or end. */
    static void tick(Context c, Set<String> workApps) {
        if (!Policy.isWorkSide(c)) return;
        migrate(c, workApps);
        SharedPreferences p = prefs(c);
        Set<String> byClock = new HashSet<>(p.getStringSet("byClock", new HashSet<String>()));
        if (hoursOn(c) && !insideHours(c, Calendar.getInstance())) {
            if (workApps != null) {
                Set<String> todo = new HashSet<>();
                for (String a : workApps) if (!always(c).contains(a) && !isFrozen(c, a)) todo.add(a);
                todo.removeAll(set(c, todo, true));
                byClock.addAll(todo);
            }
        } else {
            byClock.retainAll(frozen(c));   // ones he unfroze or took off by hand in the night
            set(c, byClock, false);
            byClock.clear();
        }
        p.edit().putStringSet("byClock", byClock).apply();
        schedule(c);
    }

    static void schedule(Context c) {
        AlarmManager am = c.getSystemService(AlarmManager.class);
        PendingIntent pi = PendingIntent.getBroadcast(c, 0, new Intent(c, Freeze.class),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        am.cancel(pi);
        if (!hoursOn(c)) return;
        long next = Long.MAX_VALUE;
        for (int m : new int[] {start(c), end(c)}) {
            Calendar t = Calendar.getInstance();
            t.set(Calendar.HOUR_OF_DAY, m / 60);
            t.set(Calendar.MINUTE, m % 60);
            t.set(Calendar.SECOND, 5);
            t.set(Calendar.MILLISECOND, 0);
            if (t.getTimeInMillis() <= System.currentTimeMillis()) t.add(Calendar.DAY_OF_MONTH, 1);
            next = Math.min(next, t.getTimeInMillis());
        }
        // a window, not an exact alarm: needs no permission; a minute or two late is fine for this. Two wake-ups a day.
        am.setWindow(AlarmManager.RTC_WAKEUP, next, 2 * 60 * 1000L, pi);
    }

    /** The clock alarm; the work side starting (phone restart, or the work side switched back on); the clock or time
     *  zone changed; this app updated. Each runs once and ends: nothing stays running. */
    @Override
    public void onReceive(Context c, Intent i) {
        String act = i.getAction();
        if (act != null && !Intent.ACTION_BOOT_COMPLETED.equals(act) && !Intent.ACTION_TIME_CHANGED.equals(act)
                && !Intent.ACTION_TIMEZONE_CHANGED.equals(act) && !Intent.ACTION_MY_PACKAGE_REPLACED.equals(act)) return;
        tick(c, Apps.onWork(c));
    }
}
