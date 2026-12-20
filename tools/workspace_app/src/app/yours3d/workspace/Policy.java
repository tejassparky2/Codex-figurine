package app.yours3d.workspace;

import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.UserManager;
import android.provider.MediaStore;

import java.util.ArrayList;
import java.util.List;

/** Everything the work side allows. Island and Shelter left some of these locked ("contact your admin");
 *  here the admin is this app, so it opens them: copy and paste, share and open files both ways, install
 *  any APK, add accounts, work caller names on personal calls. */
final class Policy {
    private Policy() { }

    static final String NAME = "Yours3D work";

    /** Restrictions this app clears. Strings, not fields: some fields are newer than Android 9. */
    static final String[][] OPEN = {
        {"no_cross_profile_copy_paste", "Copy and paste between work and personal"},
        {"no_sharing_into_profile", "Share from personal apps into work apps"},
        {"no_install_unknown_sources", "Install APK files on the work side"},
        {"no_install_unknown_sources_globally", "Install APK files (all sources)"},
        {"no_modify_accounts", "Add and remove accounts"},
        {"no_bluetooth_sharing", "Bluetooth file sharing"},
        {"no_config_credentials", "Saved passwords and certificates"},
        {"no_share_location", "Location for work apps"},
        {"no_config_location", "Location settings"},
    };

    static ComponentName admin(Context c) {
        return new ComponentName(c, Admin.class);
    }

    static boolean isWorkSide(Context c) {
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        return dpm != null && dpm.isProfileOwnerApp(c.getPackageName());
    }

    /** Apply everything. Safe to run again at any time (the "Fix sharing again" button). Returns what failed. */
    static List<String> apply(Context c) {
        List<String> failed = new ArrayList<>();
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        if (dpm == null || !dpm.isProfileOwnerApp(c.getPackageName())) {
            failed.add("This app is not the owner of a work side");
            return failed;
        }
        ComponentName a = admin(c);
        try { dpm.setOrganizationName(a, "Yours3D"); } catch (RuntimeException e) { failed.add("organisation: " + e.getMessage()); }
        try { dpm.setProfileName(a, NAME); } catch (RuntimeException e) { failed.add("name: " + e.getMessage()); }
        try { dpm.setProfileEnabled(a); } catch (RuntimeException e) { failed.add("enable: " + e.getMessage()); }
        for (String[] r : OPEN) {
            try { dpm.clearUserRestriction(a, r[0]); } catch (RuntimeException e) { failed.add(r[1] + ": " + e.getMessage()); }
        }
        try {
            dpm.setCrossProfileCallerIdDisabled(a, false);
            dpm.setCrossProfileContactsSearchDisabled(a, false);
            dpm.setBluetoothContactSharingDisabled(a, false);
            dpm.setPermittedCrossProfileNotificationListeners(a, null);
        } catch (RuntimeException e) { failed.add("contacts: " + e.getMessage()); }
        try {
            dpm.setCameraDisabled(a, false);
            dpm.setScreenCaptureDisabled(a, false);
        } catch (RuntimeException e) { failed.add("camera / screenshots: " + e.getMessage()); }
        if (Build.VERSION.SDK_INT >= 29) {
            try { dpm.setCrossProfileCalendarPackages(a, null); }      // null = every app: work events in the personal calendar
            catch (RuntimeException e) { failed.add("calendar: " + e.getMessage()); }
        }

        // which intents cross between the two sides, BOTH ways
        int both = DevicePolicyManager.FLAG_PARENT_CAN_ACCESS_MANAGED | DevicePolicyManager.FLAG_MANAGED_CAN_ACCESS_PARENT;
        try {
            dpm.clearCrossProfileIntentFilters(a);
            for (String act : new String[] {Intent.ACTION_SEND, Intent.ACTION_SEND_MULTIPLE, Intent.ACTION_VIEW,
                    Intent.ACTION_GET_CONTENT, Intent.ACTION_OPEN_DOCUMENT, Intent.ACTION_PICK, Intent.ACTION_EDIT}) {
                dpm.addCrossProfileIntentFilter(a, typed(act), both);
            }
            for (String act : new String[] {Intent.ACTION_GET_CONTENT, Intent.ACTION_OPEN_DOCUMENT, Intent.ACTION_PICK,
                    Intent.ACTION_OPEN_DOCUMENT_TREE, Intent.ACTION_CREATE_DOCUMENT, MediaStore.ACTION_IMAGE_CAPTURE,
                    MediaStore.ACTION_VIDEO_CAPTURE}) {
                IntentFilter f = new IntentFilter(act);
                f.addCategory(Intent.CATEGORY_DEFAULT);
                f.addCategory(Intent.CATEGORY_OPENABLE);
                dpm.addCrossProfileIntentFilter(a, f, both);
                IntentFilter g = new IntentFilter(act);
                g.addCategory(Intent.CATEGORY_DEFAULT);
                dpm.addCrossProfileIntentFilter(a, g, both);
            }
            // v1.11 (owner 2026-12-20, "Access blocked by your IT admin" picking work photos from a personal app,
            // "i don't want any kind of restrictions"): Android's photo picker (PICK_IMAGES, and GET_CONTENT for
            // images on Android 14+) switches sides only when its own intent may cross, with any type and OPENABLE
            for (String act : new String[] {MediaStore.ACTION_PICK_IMAGES, Intent.ACTION_GET_CONTENT, Intent.ACTION_OPEN_DOCUMENT,
                    Intent.ACTION_PICK}) {
                IntentFilter o = typed(act);
                o.addCategory(Intent.CATEGORY_OPENABLE);
                dpm.addCrossProfileIntentFilter(a, o, both);
            }
            dpm.addCrossProfileIntentFilter(a, typed(MediaStore.ACTION_PICK_IMAGES), both);
            IntentFilter pick = new IntentFilter(MediaStore.ACTION_PICK_IMAGES);
            pick.addCategory(Intent.CATEGORY_DEFAULT);
            dpm.addCrossProfileIntentFilter(a, pick, both);
        } catch (RuntimeException e) { failed.add("sharing: " + e.getMessage()); }

        // the work side asks the personal side for its app list (Android hides Play Store apps of the other side)
        // over its own private bridge (the share bridge reaches every "share anything" app: a picker on a real phone)
        try {
            IntentFilter l = new IntentFilter(Lister.ACTION);
            l.addCategory(Intent.CATEGORY_DEFAULT);
            l.addDataType(Lister.TYPE);
            // BOTH directions: Android 16 silently dropped this filter with FLAG_MANAGED_CAN_ACCESS_PARENT alone
            // (tested 2026-12-18 on the pretend phone; a two-way one is kept). Asked from the personal side it finds
            // nothing on the work side (Lister is off there), so the extra direction opens nothing.
            dpm.addCrossProfileIntentFilter(a, l, both);
        } catch (RuntimeException | IntentFilter.MalformedMimeTypeException e) {
            android.util.Log.w("Yours3DWork", "app list bridge", e);
            failed.add("app list: " + e.getMessage());
        }
        try {
            c.getPackageManager().setComponentEnabledSetting(new ComponentName(c, Lister.class),
                PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);   // work side: always cross over
        } catch (RuntimeException e) { failed.add("app list: " + e.getMessage()); }

        // the Play Store and the phone's own Files app on the work side
        for (String p : new String[] {"com.android.vending", "com.sec.android.app.myfiles", "com.google.android.documentsui"}) {
            try { dpm.enableSystemApp(a, p); } catch (RuntimeException ignored) { /* not on this phone */ }
        }
        return failed;
    }

    private static IntentFilter typed(String action) {
        IntentFilter f = new IntentFilter(action);
        f.addCategory(Intent.CATEGORY_DEFAULT);
        try {
            f.addDataType("*/*");
        } catch (IntentFilter.MalformedMimeTypeException e) {
            throw new IllegalStateException(e);
        }
        return f;
    }

    /** One line per item: still locked or open. */
    static List<String> status(Context c) {
        List<String> out = new ArrayList<>();
        DevicePolicyManager dpm = c.getSystemService(DevicePolicyManager.class);
        UserManager um = c.getSystemService(UserManager.class);
        Bundle rs = dpm == null ? new Bundle() : dpm.getUserRestrictions(admin(c));
        Bundle all = um == null ? new Bundle() : um.getUserRestrictions();
        for (String[] r : OPEN) {
            if ("no_install_unknown_sources_globally".equals(r[0]) && Build.VERSION.SDK_INT < 29) continue;
            boolean locked = rs.getBoolean(r[0]) || all.getBoolean(r[0]);
            out.add((locked ? "LOCKED  " : "open  ") + r[1]);
        }
        return out;
    }
}
