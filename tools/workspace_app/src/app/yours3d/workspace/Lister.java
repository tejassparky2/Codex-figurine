package app.yours3d.workspace;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;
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

    static Intent ask() {
        return new Intent(Intent.ACTION_SEND).setType(TYPE).addCategory(Intent.CATEGORY_DEFAULT);
    }
    static final int REQ = 3;
    static final String PKGS = "pkgs", LABELS = "labels", SYSTEM = "system", ICONS = "icons", FILES = "files";
    private static final int ICON_PX = 72, ICON_BUDGET = 600_000;   // stay well under Android's 1 MB hand-over limit

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        if (!getPackageName().equals(getCallingPackage())) {      // only Yours3D Work may ask
            setResult(RESULT_CANCELED);
            finish();
            return;
        }
        new Thread(this::collect).start();      // icons load off the main thread; the screen is see-through meanwhile
    }

    @SuppressWarnings("deprecation")    // overridePendingTransition: the newer call is Android 14+ only
    private void collect() {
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
        final Intent r = new Intent().putStringArrayListExtra(PKGS, pkgs).putStringArrayListExtra(LABELS, labels)
            .putExtra(SYSTEM, s).putExtra(ICONS, icons).putExtra(FILES, files);
        runOnUiThread(() -> {
            setResult(RESULT_OK, r);
            finish();
            overridePendingTransition(0, 0);
        });
    }

    private static byte[] png(Drawable d) {
        if (d == null) return null;
        try {
            Bitmap bm = Bitmap.createBitmap(ICON_PX, ICON_PX, Bitmap.Config.ARGB_8888);
            d.setBounds(0, 0, ICON_PX, ICON_PX);
            d.draw(new Canvas(bm));
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            bm.compress(Bitmap.CompressFormat.PNG, 100, out);
            bm.recycle();
            return out.toByteArray();
        } catch (RuntimeException e) {
            return null;
        }
    }
}
