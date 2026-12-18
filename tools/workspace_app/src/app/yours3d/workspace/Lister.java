package app.yours3d.workspace;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;
import android.os.Build;
import android.os.Bundle;

import java.io.ByteArrayOutputStream;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Runs on the PERSONAL side, started by this same app on the work side (through a cross-profile intent filter that
 *  the work side sets up). Android hides apps installed only on the personal side (WhatsApp, Instagram... from the
 *  Play Store) from the work side, so the work side asks here: names, labels and small icons go back as the result.
 *  Answers only this app itself; shows nothing. On the work side this screen is switched off, so the request always
 *  crosses over. */
public final class Lister extends Activity {
    /** Asked with ACTION_SEND of this private type: the work side already forwards SEND to the personal side. */
    static final String TYPE = "application/x-yours3d-applist";

    static final String ACTION = "app.yours3d.workspace.LIST_PERSONAL_APPS";

    /** Private action + private type: only Yours3D Work on the personal side answers it (no picker). */
    static Intent ask() {
        return new Intent(ACTION).setType(TYPE).addCategory(Intent.CATEGORY_DEFAULT);
    }
    static final int REQ = 3;
    static final String PKGS = "pkgs", LABELS = "labels", SYSTEM = "system", ICONS = "icons", FILES = "files", WHY = "why";
    // a real phone has ~150 apps: icons small (WEBP) and the whole answer under ~400 KB (Android's limit is 1 MB)
    private static final int ICON_PX = 64, ICON_BUDGET = 280_000, ANSWER_MAX = 400_000;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        // only Yours3D Work may ask: directly, or through Android's work -> personal bridge, which on some phones
        // (Samsung) shows up as Android itself; another personal app shows its own name and is refused
        String who = getCallingPackage();
        if (!getPackageName().equals(who) && !"android".equals(who)) {
            setResult(RESULT_CANCELED, new Intent().putExtra(WHY, "it was asked by " + who));
            finish();
            return;
        }
        new Thread(this::collect).start();      // icons load off the main thread; the screen is see-through meanwhile
    }

    @SuppressWarnings("deprecation")    // overridePendingTransition: the newer call is Android 14+ only
    private void collect() {
        Intent r;
        try { r = answer(); }
        catch (RuntimeException e) { r = null; fail(e.toString()); }
        if (r == null) return;
        final Intent ok = r;
        runOnUiThread(() -> {
            setResult(RESULT_OK, ok);
            finish();
            overridePendingTransition(0, 0);
        });
    }

    @SuppressWarnings("deprecation")
    private void fail(String why) {
        runOnUiThread(() -> {
            setResult(RESULT_CANCELED, new Intent().putExtra(WHY, why));
            finish();
            overridePendingTransition(0, 0);
        });
    }

    private Intent answer() {
        PackageManager pm = getPackageManager();
        List<ResolveInfo> ris = pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0);
        ArrayList<String> pkgs = new ArrayList<>(), labels = new ArrayList<>();
        boolean[] sys = new boolean[ris.size()];
        Bundle icons = new Bundle(), files = new Bundle();
        Set<String> seen = new HashSet<>();
        int used = 0;
        for (ResolveInfo ri : ris) {
            ApplicationInfo ai = ri.activityInfo.applicationInfo;
            if (ai.packageName.equals(getPackageName()) || !seen.add(ai.packageName)) continue;
            sys[pkgs.size()] = (ai.flags & ApplicationInfo.FLAG_SYSTEM) != 0;
            pkgs.add(ai.packageName);
            labels.add(String.valueOf(ri.loadLabel(pm)));
            // where its install files are: the work side copies a Play Store app from them (Android lets only a
            // phone-wide owner clone it in one step); the files are readable by every app, like any APK
            ArrayList<String> f = new ArrayList<>();
            if (ai.sourceDir != null) f.add(ai.sourceDir);
            if (ai.splitSourceDirs != null) java.util.Collections.addAll(f, ai.splitSourceDirs);
            files.putStringArray(ai.packageName, f.toArray(new String[0]));
            if (used < ICON_BUDGET) {
                byte[] png = png(ri.loadIcon(pm));
                if (png != null) {
                    icons.putByteArray(ai.packageName, png);
                    used += png.length;
                }
            }
        }
        boolean[] s = new boolean[pkgs.size()];
        System.arraycopy(sys, 0, s, 0, s.length);
        Intent r = new Intent().putStringArrayListExtra(PKGS, pkgs).putStringArrayListExtra(LABELS, labels)
            .putExtra(SYSTEM, s).putExtra(FILES, files);
        if (size(r) + used < ANSWER_MAX) r.putExtra(ICONS, icons);      // too big: names only, plain icons
        return r;
    }

    private static int size(Intent i) {
        android.os.Parcel p = android.os.Parcel.obtain();
        try { i.writeToParcel(p, 0); return p.dataSize(); }
        finally { p.recycle(); }
    }

    private static byte[] png(Drawable d) {
        if (d == null) return null;
        try {
            Bitmap bm = Bitmap.createBitmap(ICON_PX, ICON_PX, Bitmap.Config.ARGB_8888);
            d.setBounds(0, 0, ICON_PX, ICON_PX);
            d.draw(new Canvas(bm));
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            if (Build.VERSION.SDK_INT >= 30) bm.compress(Bitmap.CompressFormat.WEBP_LOSSY, 80, out);
            else bm.compress(Bitmap.CompressFormat.PNG, 100, out);
            bm.recycle();
            return out.toByteArray();
        } catch (RuntimeException e) {
            return null;
        }
    }
}
