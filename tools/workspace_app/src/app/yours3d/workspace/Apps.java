package app.yours3d.workspace;

import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.drawable.Drawable;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** The phone's apps as the work side sees them: on the work side, or only on the personal side (can be added). */
final class Apps {
    private Apps() { }

    static final class App {
        String pkg, label;
        Drawable icon;
        boolean onWork, system, frozen, always;
        /** Install files on the personal side (from Lister), for a Play Store app the work side does not have. */
        String[] apks;
    }

    private static List<ResolveInfo> launchers(Context c) {
        Intent main = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        return c.getPackageManager().queryIntentActivities(main,
            PackageManager.MATCH_UNINSTALLED_PACKAGES | PackageManager.MATCH_DISABLED_COMPONENTS);
    }

    /** Frozen apps are hidden but still on the work side. */
    private static boolean onWork(Context c, DevicePolicyManager dpm, ApplicationInfo ai, Set<String> frozen) {
        if ((ai.flags & ApplicationInfo.FLAG_INSTALLED) != 0 && ai.enabled && frozen.contains(ai.packageName)) return true;
        boolean hidden = false;
        try { hidden = dpm.isApplicationHidden(Policy.admin(c), ai.packageName); } catch (RuntimeException ignored) { /* unknown */ }
        return (ai.flags & ApplicationInfo.FLAG_INSTALLED) != 0 && ai.enabled && !hidden;
    }

    /** Package names of the apps on the work side (frozen ones included). */
    static Set<String> onWork(Context c) {
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        Set<String> out = new HashSet<>(), frozen = Freeze.frozen(c);
        for (ResolveInfo ri : launchers(c)) {
            ApplicationInfo ai = ri.activityInfo.applicationInfo;
            if (!ai.packageName.equals(c.getPackageName()) && onWork(c, dpm, ai, frozen)) out.add(ai.packageName);
        }
        return out;
    }

    static List<App> all(Context c) {
        PackageManager pm = c.getPackageManager();
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        Set<String> always = Freeze.always(c), frozen = Freeze.frozen(c);
        boolean hours = Freeze.hoursOn(c);
        Map<String, App> by = new LinkedHashMap<>();
        for (ResolveInfo ri : launchers(c)) {
            ApplicationInfo ai = ri.activityInfo.applicationInfo;
            if (ai.packageName.equals(c.getPackageName()) || by.containsKey(ai.packageName)) continue;
            App a = new App();
            a.pkg = ai.packageName;
            a.label = String.valueOf(ai.loadLabel(pm));
            a.icon = ai.loadIcon(pm);
            a.system = (ai.flags & ApplicationInfo.FLAG_SYSTEM) != 0;
            a.onWork = onWork(c, dpm, ai, frozen);
            a.frozen = a.onWork && frozen.contains(a.pkg);
            a.always = hours && always.contains(a.pkg);   // the mark only matters while work hours are on
            by.put(a.pkg, a);
        }
        List<App> out = new ArrayList<>(by.values());
        Collections.sort(out, (x, y) -> x.label.compareToIgnoreCase(y.label));
        return out;
    }

    /** Add to the work side (Island/Shelter "clone"): the same installed app, its own data and accounts. */
    static String add(Context c, App a) {
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        ComponentName ad = Policy.admin(c);
        try {     // only for an app already here but taken off / frozen; Android errors for one not here at all
            dpm.setApplicationHidden(ad, a.pkg, false);
        } catch (RuntimeException e) { android.util.Log.i("Yours3DWork", "unhide " + a.pkg + ": " + e.getMessage()); }
        try {
            if (a.system) dpm.enableSystemApp(ad, a.pkg);
            else {
                // a Play Store app: only a phone-wide owner may clone it in one step, so install it from the
                // personal copy's own files (as Shelter does); Android may ask him to confirm
                boolean done = false;
                try { done = dpm.installExistingPackage(ad, a.pkg); } catch (SecurityException e) { /* not for a work side */ }
                if (!done) {
                    if (a.apks == null || a.apks.length == 0) return a.label + ": open + Add apps again, then Add";
                    String err = Installer.installFiles(c, a.apks);
                    return err == null ? "Adding " + a.label + "…" : a.label + ": " + err;
                }
            }
            try { dpm.addCrossProfileWidgetProvider(ad, a.pkg); } catch (RuntimeException ignored) { /* no widgets */ }
            return a.label + " added to the work side";
        } catch (RuntimeException e) {
            android.util.Log.w("Yours3DWork", "add " + a.pkg, e);
            return a.label + ": " + e.getMessage();
        }
    }

    /** Open a work app; a frozen one is woken first (and frozen again later if "Freeze again after use" is on).
     *  Returns a message when it could not, else null. */
    static String open(Context c, String pkg) {
        if (Freeze.isFrozen(c, pkg)) {
            if (!Freeze.set(c, Collections.singleton(pkg), false).isEmpty()) return "Android would not wake it";
            if (Freeze.refreezeOn(c) && !Freeze.always(c).contains(pkg)) {
                Freeze.woke(c, pkg);
                Refreeze.plan(c);
            }
        }
        Intent i = c.getPackageManager().getLaunchIntentForPackage(pkg);
        if (i == null) return "It has no screen to open";
        SharedPreferences u = c.getSharedPreferences("use", Context.MODE_PRIVATE);
        u.edit().putInt(pkg, u.getInt(pkg, 0) + 1).apply();     // for "Most used"
        try {
            c.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            return null;
        } catch (RuntimeException e) {
            return "Could not open it: " + e.getMessage();
        }
    }

    /** Take off the work side (its data stays, Add brings it back). */
    static String hide(Context c, App a) {
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        try {
            dpm.setApplicationHidden(Policy.admin(c), a.pkg, true);
            Freeze.forget(c, a.pkg);
            return a.label + " taken off the work side";
        } catch (RuntimeException e) {
            return a.label + ": " + e.getMessage();
        }
    }

    /** Widgets of every work app may sit on the personal home screen. */
    static void allowWidgets(Context c) {
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        for (String p : onWork(c)) {
            try { dpm.addCrossProfileWidgetProvider(Policy.admin(c), p); } catch (RuntimeException ignored) { /* no widgets */ }
        }
    }
}
