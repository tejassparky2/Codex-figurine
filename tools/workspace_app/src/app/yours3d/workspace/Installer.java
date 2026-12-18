package app.yours3d.workspace;

import android.app.Activity;
import android.app.PendingIntent;
import android.app.admin.DevicePolicyManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentSender;
import android.content.pm.PackageInstaller;
import android.net.Uri;
import android.os.Build;
import android.os.UserManager;
import android.widget.Toast;

import java.io.InputStream;
import java.io.OutputStream;

/** Install an APK file into the work side, and really uninstall a work app (only the work copy: the personal one
 *  stays). Android asks him to confirm unless it lets the work side's owner do it quietly. Android sends the result
 *  back here (not open to other apps). */
public final class Installer extends BroadcastReceiver {
    static final String DONE = "app.yours3d.workspace.INSTALL_DONE", WHAT = "what";

    /** Copy the picked APK into an install session. Runs off the main thread. Returns an error, or null. */
    static String install(Context c, Uri apk) {
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        try {     // Android's own install lock on a new work side: open it first (same as Open everything again)
            dpm.clearUserRestriction(Policy.admin(c), UserManager.DISALLOW_INSTALL_UNKNOWN_SOURCES);
            if (Build.VERSION.SDK_INT >= 29) dpm.clearUserRestriction(Policy.admin(c), UserManager.DISALLOW_INSTALL_UNKNOWN_SOURCES_GLOBALLY);
        } catch (RuntimeException ignored) { /* the install says why if it still fails */ }
        PackageInstaller pi = c.getPackageManager().getPackageInstaller();
        PackageInstaller.SessionParams p = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        int id = -1;
        try (InputStream in = c.getContentResolver().openInputStream(apk)) {
            if (in == null) return "Could not read that file";
            id = pi.createSession(p);
            try (PackageInstaller.Session s = pi.openSession(id)) {
                try (OutputStream out = s.openWrite("base.apk", 0, -1)) {
                    byte[] buf = new byte[1 << 16];
                    for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
                    s.fsync(out);
                }
                s.commit(sender(c, "install", id));
            }
            return null;
        } catch (Exception e) {
            if (id >= 0) try { pi.abandonSession(id); } catch (RuntimeException ignored) { /* already gone */ }
            return "Could not install: " + e.getMessage();
        }
    }

    /** Install an app from its files on the personal side (base + split APKs), one session. Off the main thread. */
    static String installFiles(Context c, String[] paths) {
        PackageInstaller pi = c.getPackageManager().getPackageInstaller();
        PackageInstaller.SessionParams p = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        int id = -1;
        try {
            id = pi.createSession(p);
            try (PackageInstaller.Session s = pi.openSession(id)) {
                for (int k = 0; k < paths.length; k++) {
                    java.io.File f = new java.io.File(paths[k]);
                    if (!f.getName().endsWith(".apk")) throw new java.io.IOException("not an app file");
                    try (InputStream in = new java.io.FileInputStream(f);
                         OutputStream out = s.openWrite(k == 0 ? "base.apk" : "split" + k + ".apk", 0, f.length())) {
                        byte[] buf = new byte[1 << 16];
                        for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
                        s.fsync(out);
                    }
                }
                s.commit(sender(c, "install", id));
            }
            return null;
        } catch (Exception e) {
            if (id >= 0) try { pi.abandonSession(id); } catch (RuntimeException ignored) { /* already gone */ }
            return "could not copy it: " + e.getMessage();
        }
    }

    /** Remove a work app for good (its work data too). Only from the work side. */
    static String uninstall(Context c, String pkg) {
        try {
            c.getPackageManager().getPackageInstaller().uninstall(pkg, sender(c, "uninstall", pkg.hashCode()));
            Freeze.forget(c, pkg);
            Freeze.setAlways(c, pkg, false);
            return null;
        } catch (RuntimeException e) {
            return "Could not uninstall: " + e.getMessage();
        }
    }

    private static IntentSender sender(Context c, String what, int code) {
        Intent i = new Intent(DONE).setClass(c, Installer.class).putExtra(WHAT, what);
        // mutable: Android writes the result into it; the intent names this receiver, so nobody else gets it
        return PendingIntent.getBroadcast(c, code, i, PendingIntent.FLAG_MUTABLE | PendingIntent.FLAG_UPDATE_CURRENT).getIntentSender();
    }

    @Override
    public void onReceive(Context c, Intent i) {
        int st = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        boolean install = "install".equals(i.getStringExtra(WHAT));
        if (st == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Intent ask = ask(i);
            if (ask != null) {
                try { c.startActivity(ask.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }
                catch (RuntimeException e) { say(c, "Android did not show its question: " + e.getMessage()); }
            }
            return;
        }
        String pkg = i.getStringExtra(PackageInstaller.EXTRA_PACKAGE_NAME), msg = i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE);
        if (st == PackageInstaller.STATUS_SUCCESS) {
            if (install) Apps.allowWidgets(c);
            say(c, install ? "Installed on the work side" : "Uninstalled from the work side");
            if (install) Main.party(); else Main.refresh();
        } else if (install && msg != null && msg.contains("DOWNGRADE")) {
            say(c, "A newer version is already on this phone: use + Add apps");
        } else if (st != PackageInstaller.STATUS_FAILURE_ABORTED) {
            say(c, (install ? "Not installed" : "Not uninstalled") + (msg == null ? "" : ": " + msg) + (pkg == null ? "" : " (" + pkg + ")"));
        }
    }

    @SuppressWarnings("deprecation")   // the typed version is Android 13+
    private static Intent ask(Intent i) {
        return i.getParcelableExtra(Intent.EXTRA_INTENT);
    }

    private static void say(Context c, String s) {
        Toast.makeText(c.getApplicationContext(), s, Toast.LENGTH_LONG).show();
    }

    static final int PICK = 2;

    static void pick(Activity a) {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
            .putExtra(Intent.EXTRA_MIME_TYPES, new String[] {"application/vnd.android.package-archive", "application/octet-stream"});
        try { a.startActivityForResult(i, PICK); }
        catch (RuntimeException e) { say(a, "No file picker: " + e.getMessage()); }
    }
}
