package app.yours3d.workspace;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.app.admin.DevicePolicyManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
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
        if (frozen) {
            Set<String> w = woken(c);
            if (w.removeAll(pkgs)) prefs(c).edit().putStringSet("woken", w).apply();
        }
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

    /** Work days: bit (Calendar day of week - 1), Sunday = bit 0. All seven by default. */
    static int days(Context c) { return prefs(c).getInt("days", 0x7F); }
    static boolean workDay(Context c, int dayOfWeek) { return (days(c) >> (dayOfWeek - 1) & 1) != 0; }

    /** Open for work now? Always yes without work hours. Hours crossing midnight belong to the day they start. */
    static boolean inside(Context c, Calendar t) {
        if (!hoursOn(c)) return true;
        int m = t.get(Calendar.HOUR_OF_DAY) * 60 + t.get(Calendar.MINUTE), s = start(c), e = end(c);
        int day = t.get(Calendar.DAY_OF_WEEK);
        boolean in;
        if (s == e) in = true;                                   // the whole day
        else if (s < e) in = m >= s && m < e;
        else if (m >= s) in = true;                              // e.g. 21:00 to 04:00 crosses midnight
        else if (m < e) { in = true; day = day == Calendar.SUNDAY ? Calendar.SATURDAY : day - 1; }
        else in = false;
        return in && workDay(c, day);
    }

    /** When open turns to frozen or back, within the next 8 days; -1 if it never does. */
    static long nextChange(Context c, long now) {
        if (!hoursOn(c)) return -1;
        Calendar t = Calendar.getInstance();
        t.setTimeInMillis(now);
        boolean in = inside(c, t);
        List<Long> at = new ArrayList<>();
        for (int d = 0; d <= 8; d++) {
            for (int m : new int[] {start(c), end(c)}) {
                Calendar k = Calendar.getInstance();
                k.setTimeInMillis(now);
                k.add(Calendar.DAY_OF_MONTH, d);
                k.set(Calendar.HOUR_OF_DAY, m / 60);
                k.set(Calendar.MINUTE, m % 60);
                k.set(Calendar.SECOND, 0);
                k.set(Calendar.MILLISECOND, 0);
                if (k.getTimeInMillis() > now) at.add(k.getTimeInMillis());
            }
        }
        Collections.sort(at);
        for (long a : at) {
            Calendar k = Calendar.getInstance();
            k.setTimeInMillis(a + 1000);
            if (inside(c, k) != in) return a;
        }
        return -1;
    }

    // ------------------------------------------------------------ woken with one tap, frozen again later

    static boolean refreezeOn(Context c) { return prefs(c).getBoolean("refreeze", true); }
    static Set<String> woken(Context c) { return new HashSet<>(prefs(c).getStringSet("woken", new HashSet<String>())); }
    static void clearWoken(Context c) { prefs(c).edit().remove("woken").apply(); }
    static void woke(Context c, String pkg) {
        Set<String> w = woken(c);
        w.add(pkg);
        prefs(c).edit().putStringSet("woken", w).apply();
    }
    static void stayAwake(Context c, String pkg) {
        Set<String> w = woken(c);
        if (w.remove(pkg)) prefs(c).edit().putStringSet("woken", w).apply();
    }

    /** Freeze all (except ALWAYS ON) or wake all. Returns the message for him. */
    static String all(Context c, boolean frozen) {
        Set<String> s = Apps.onWork(c);
        if (frozen) { s.removeAll(always(c)); s.remove(PRINT_ALARM); } // v1.10: Freeze all never silences the pause alarms
        else s.retainAll(frozen(c));
        Set<String> refused = set(c, s, frozen);
        if (!frozen) clearWoken(c);
        return (frozen ? "Froze " : "Woke ") + (s.size() - refused.size()) + " apps"
            + (refused.isEmpty() ? "" : "; Android keeps " + refused.size() + " running");
    }

    /** Bring the apps in line with the clock, then wake again at the next start or end. */
    static void tick(Context c, Set<String> workApps) {
        if (!Policy.isWorkSide(c)) return;
        migrate(c, workApps);
        SharedPreferences p = prefs(c);
        Set<String> byClock = new HashSet<>(p.getStringSet("byClock", new HashSet<String>()));
        if (!inside(c, Calendar.getInstance())) {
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
        if (Intent.ACTION_MY_PACKAGE_REPLACED.equals(act) && Policy.isWorkSide(c)) {
            Policy.apply(c);       // after an update: everything opened again, new settings (name) applied
            Go.menu(c);
        }
        tick(c, Apps.onWork(c));
    }
}
