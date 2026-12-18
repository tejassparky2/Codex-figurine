package app.yours3d.workspace;

import android.app.Activity;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.CrossProfileApps;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.os.Bundle;
import android.os.UserHandle;
import android.os.UserManager;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** One screen. Personal side: make the work side, or open it. Work side: what is open, and which apps it has. */
public final class Main extends Activity {
    private LinearLayout box;
    private float dp;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        ScrollView sv = new ScrollView(this);
        sv.setFitsSystemWindows(true);
        box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        int p = px(20);
        box.setPadding(p, p, p, p);
        sv.addView(box);
        setContentView(sv);
    }

    @Override
    protected void onResume() {
        super.onResume();
        show();
    }

    private void show() {
        box.removeAllViews();
        if (Policy.isWorkSide(this)) workSide(); else personalSide();
    }

    // ---------------------------------------------------------------- personal side

    private void personalSide() {
        title("Yours3D Work");
        CrossProfileApps cpa = getSystemService(CrossProfileApps.class);
        List<UserHandle> work = cpa == null ? Collections.<UserHandle>emptyList() : cpa.getTargetUserProfiles();
        if (!work.isEmpty()) {
            text("The work side is ready. Work apps have a briefcase badge, in the Work tab of the app list.\n\n"
                + "Pause all work apps (no notifications) with the \"Work apps\" switch in quick settings.");
            final UserHandle u = work.get(0);
            button("Open the work side", v -> cpa.startMainActivity(new ComponentName(this, Main.class), u));
            return;
        }
        DevicePolicyManager dpm = getSystemService(DevicePolicyManager.class);
        boolean allowed = dpm != null && dpm.isProvisioningAllowed(DevicePolicyManager.ACTION_PROVISION_MANAGED_PROFILE);
        text("Makes a separate work side on this phone for the shop: its own apps, accounts, files and notifications, "
            + "with nothing locked: copy and paste, share files and open files work both ways between work and personal.");
        if (allowed) {
            button("Create the work side", v -> create());
            return;
        }
        UserManager um = getSystemService(UserManager.class);
        int profiles = um == null ? 1 : um.getUserProfiles().size();
        text(profiles > 1
            ? "This phone already has a work side, made by another app (Island, Shelter, or a company). Android allows only one.\n\n"
              + "Remove it first: open Island or Shelter and use its remove button, or Settings > Accounts and backup > "
              + "Manage accounts > Work > Uninstall work profile. Apps and files on that side are deleted, so copy what you need first. "
              + "Then open this app again."
            : "Android says a work side cannot be made on this phone right now.");
    }

    private void create() {
        Intent i = new Intent(DevicePolicyManager.ACTION_PROVISION_MANAGED_PROFILE)
            .putExtra(DevicePolicyManager.EXTRA_PROVISIONING_DEVICE_ADMIN_COMPONENT_NAME, Policy.admin(this))
            .putExtra(DevicePolicyManager.EXTRA_PROVISIONING_SKIP_ENCRYPTION, true);
        try {
            startActivityForResult(i, 1);
        } catch (RuntimeException e) {
            toast("Android refused: " + e.getMessage());
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == 1) toast(res == RESULT_OK ? "Work side made" : "Work side not made");
    }

    // ---------------------------------------------------------------- work side

    private void workSide() {
        title("Yours3D Work: work side");
        List<String> st = Policy.status(this);
        boolean anyLocked = false;
        for (String s : st) anyLocked |= s.startsWith("LOCKED");
        text(anyLocked ? "Something is still locked:" : "Everything is open:");
        for (String s : st) small(s);
        button("Open everything again", v -> {
            List<String> f = Policy.apply(this);
            toast(f.isEmpty() ? "Done" : "Not allowed by the phone: " + f);
            show();
        });
        text("\nInstall new apps from the Play Store with the briefcase badge, or add an app this phone already has:");
        final LinearLayout list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        box.addView(list);
        small("Loading apps...");
        new Thread(() -> {
            final List<App> apps = apps();
            runOnUiThread(() -> fill(list, apps));
        }).start();
    }

    private static final class App {
        String pkg, label;
        Drawable icon;
        boolean onWork, system;
    }

    private List<App> apps() {
        PackageManager pm = getPackageManager();
        DevicePolicyManager dpm = getSystemService(DevicePolicyManager.class);
        Intent main = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        Map<String, App> by = new LinkedHashMap<>();
        for (ResolveInfo ri : pm.queryIntentActivities(main, PackageManager.MATCH_UNINSTALLED_PACKAGES | PackageManager.MATCH_DISABLED_COMPONENTS)) {
            ApplicationInfo ai = ri.activityInfo.applicationInfo;
            if (ai.packageName.equals(getPackageName()) || by.containsKey(ai.packageName)) continue;
            App a = new App();
            a.pkg = ai.packageName;
            a.label = String.valueOf(ai.loadLabel(pm));
            a.icon = ai.loadIcon(pm);
            a.system = (ai.flags & ApplicationInfo.FLAG_SYSTEM) != 0;
            boolean hidden = false;
            try { hidden = dpm.isApplicationHidden(Policy.admin(this), a.pkg); } catch (RuntimeException ignored) { /* unknown */ }
            a.onWork = (ai.flags & ApplicationInfo.FLAG_INSTALLED) != 0 && ai.enabled && !hidden;
            by.put(a.pkg, a);
        }
        List<App> out = new ArrayList<>(by.values());
        Collections.sort(out, (x, y) -> x.label.compareToIgnoreCase(y.label));
        return out;
    }

    private void fill(LinearLayout list, List<App> apps) {
        box.removeViewAt(box.getChildCount() - 1);      // "Loading apps..."
        list.removeAllViews();
        for (int pass = 0; pass < 2; pass++) {
            boolean onWork = pass == 0;
            TextView h = new TextView(this);
            h.setText(onWork ? "\nOn the work side" : "\nAdd to the work side");
            h.setTypeface(Typeface.DEFAULT_BOLD);
            h.setTextSize(16);
            list.addView(h);
            for (final App a : apps) {
                if (a.onWork != onWork) continue;
                LinearLayout row = new LinearLayout(this);
                row.setGravity(Gravity.CENTER_VERTICAL);
                row.setPadding(0, px(6), 0, px(6));
                ImageView iv = new ImageView(this);
                iv.setImageDrawable(a.icon);
                row.addView(iv, new LinearLayout.LayoutParams(px(36), px(36)));
                TextView t = new TextView(this);
                t.setText(a.label);
                t.setTextSize(15);
                t.setPadding(px(12), 0, px(8), 0);
                row.addView(t, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1));
                Button bt = new Button(this);
                bt.setText(onWork ? "Hide" : "Add");
                bt.setOnClickListener(v -> {
                    toast(change(a, !onWork));
                    show();
                });
                row.addView(bt);
                list.addView(row);
            }
        }
    }

    private String change(App a, boolean add) {
        DevicePolicyManager dpm = getSystemService(DevicePolicyManager.class);
        ComponentName ad = Policy.admin(this);
        try {
            if (!add) {
                dpm.setApplicationHidden(ad, a.pkg, true);
                return a.label + " hidden on the work side";
            }
            dpm.setApplicationHidden(ad, a.pkg, false);
            if (a.system) dpm.enableSystemApp(ad, a.pkg);
            else if (!dpm.installExistingPackage(ad, a.pkg)) return a.label + ": Android refused";
            return a.label + " added to the work side";
        } catch (RuntimeException e) {
            return a.label + ": " + e.getMessage();
        }
    }

    // ---------------------------------------------------------------- small helpers

    private int px(int v) {
        return Math.round(v * dp);
    }

    private void title(String s) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(24);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(0, 0, 0, px(12));
        box.addView(t);
    }

    private void text(String s) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(16);
        t.setPadding(0, px(6), 0, px(6));
        box.addView(t);
    }

    private void small(String s) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(14);
        box.addView(t);
    }

    private void button(String s, View.OnClickListener l) {
        Button bt = new Button(this);
        bt.setText(s);
        bt.setOnClickListener(l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, px(56));
        lp.topMargin = px(12);
        box.addView(bt, lp);
    }

    private void toast(String s) {
        Toast.makeText(this, s, Toast.LENGTH_LONG).show();
    }
}
