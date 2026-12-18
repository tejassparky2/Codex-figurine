package app.yours3d.workspace;

import android.app.Activity;
import android.app.admin.DeviceAdminInfo;
import android.app.admin.DevicePolicyManager;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ShortcutInfo;
import android.content.pm.ShortcutManager;
import android.graphics.drawable.Icon;
import android.os.Bundle;
import android.widget.Toast;

import java.util.Arrays;

/** Home-screen shortcuts: a pinned work app (wake it if frozen, then open it), and the long-press menu of this app's
 *  icon (Freeze all, Wake all, Lock work). No screen of its own. Not open to other apps: only the home screen starts
 *  it, on this app's behalf. */
public final class Go extends Activity {
    static final String OPEN = "app.yours3d.workspace.OPEN", FREEZE = "app.yours3d.workspace.FREEZE",
        WAKE = "app.yours3d.workspace.WAKE", LOCK = "app.yours3d.workspace.LOCK", PKG = "pkg";

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Intent i = getIntent();
        String act = i == null ? null : i.getAction();
        String msg = null;
        ShortcutManager sm = getSystemService(ShortcutManager.class);
        if (sm != null && act != null) {
            sm.reportShortcutUsed(OPEN.equals(act) ? "open:" + i.getStringExtra(PKG)
                : FREEZE.equals(act) ? "freeze" : WAKE.equals(act) ? "wake" : "lock");
        }
        if (Policy.isWorkSide(this) && act != null) {
            if (OPEN.equals(act)) {
                String pkg = i.getStringExtra(PKG);
                msg = pkg != null && Apps.onWork(this).contains(pkg) ? Apps.open(this, pkg) : "That app is not on the work side any more";
            } else if (FREEZE.equals(act)) {
                msg = Freeze.all(this, true);
            } else if (WAKE.equals(act)) {
                msg = Freeze.all(this, false);
            } else if (LOCK.equals(act)) {
                msg = lock(this);
            }
        }
        if (msg != null) Toast.makeText(getApplicationContext(), msg, Toast.LENGTH_LONG).show();
        finish();
    }

    /** Lock the work side now. Without a separate work lock Android would lock the whole phone, so ask for one. */
    static String lock(Activity a) {
        DevicePolicyManager dpm = a.getSystemService(DevicePolicyManager.class);
        try {
            // a work side made by v1.2 or older keeps that version's admin rights, which had no lock
            if (!dpm.hasGrantedPolicy(Policy.admin(a), DeviceAdminInfo.USES_POLICY_FORCE_LOCK)) {
                return "This work side was made by an older Yours3D Work, which could not lock. "
                    + "A work side made with 1.3 or later can.";
            }
            if (dpm.isUsingUnifiedPassword(Policy.admin(a))) {
                a.startActivity(new Intent(DevicePolicyManager.ACTION_SET_NEW_PASSWORD));
                return "First set a separate work lock, then Lock work locks only the work side";
            }
            dpm.lockNow();
            return "Work side locked";
        } catch (RuntimeException e) {
            return "Android would not lock it: " + e.getMessage();
        }
    }

    /** The long-press menu of this app's icon. Off the main thread. */
    static void menu(Context c) {
        ShortcutManager sm = c.getSystemService(ShortcutManager.class);
        if (sm == null) return;
        try {
            sm.setDynamicShortcuts(Arrays.asList(
                item(c, "freeze", "Freeze all", R.drawable.ic_ice, FREEZE),
                item(c, "wake", "Wake all", R.drawable.ic_sun, WAKE),
                item(c, "lock", "Lock work", R.drawable.ic_lock, LOCK)));
        } catch (RuntimeException ignored) { /* the home screen may not take shortcuts */ }
    }

    private static ShortcutInfo item(Context c, String id, String label, int icon, String act) {
        return new ShortcutInfo.Builder(c, id).setShortLabel(label).setIcon(Icon.createWithResource(c, icon))
            .setIntent(new Intent(act).setClass(c, Go.class)).build();
    }
}
