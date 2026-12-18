package app.yours3d.workspace;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.TimePickerDialog;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.CrossProfileApps;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.UserHandle;
import android.os.UserManager;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/** One screen. Personal side: make the work side, or open it. Work side: what is open, lock, freeze, work hours, apps. */
public final class Main extends Activity {
    private LinearLayout box, list;
    private List<Apps.App> apps = Collections.emptyList();
    private String query = "";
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
            button(box, "Open the work side", v -> cpa.startMainActivity(new ComponentName(this, Main.class), u));
            return;
        }
        DevicePolicyManager dpm = getSystemService(DevicePolicyManager.class);
        boolean allowed = dpm != null && dpm.isProvisioningAllowed(DevicePolicyManager.ACTION_PROVISION_MANAGED_PROFILE);
        text("Makes a separate work side on this phone for the shop: its own apps, accounts, files and notifications, "
            + "with nothing locked: copy and paste, share files and open files work both ways between work and personal.");
        if (allowed) {
            button(box, "Create the work side", v -> create());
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

        // 1. what is open
        List<String> st = Policy.status(this);
        boolean anyLocked = false;
        for (String s : st) anyLocked |= s.startsWith("LOCKED");
        heading(anyLocked ? "Something is still locked" : "Everything is open");
        for (String s : st) small(s);
        button(box, "Open everything again", v -> {
            List<String> f = Policy.apply(this);
            Apps.allowWidgets(this);
            toast(f.isEmpty() ? "Done" : "Not allowed by the phone: " + f);
            show();
        });

        // 2. lock and freeze
        heading("Lock and freeze");
        small("A separate PIN or fingerprint for the work side, apart from the phone's own lock.");
        button(box, "Set a separate work lock", v -> {
            try { startActivity(new Intent(DevicePolicyManager.ACTION_SET_NEW_PASSWORD)); }
            catch (RuntimeException e) { toast("Not on this phone: " + e.getMessage()); }
        });
        small("Frozen apps cannot run at all, so they use no battery: no alarms, syncs or messages wake them. Their icon goes "
            + "away until you unfreeze them here; data and accounts are kept.");
        LinearLayout two = new LinearLayout(this);
        box.addView(two);
        button(two, "Freeze all", v -> freezeAll(true));
        button(two, "Unfreeze all", v -> freezeAll(false));

        // 3. work hours
        heading("Work hours");
        small("Outside these hours every work app is frozen, except the ones marked ALWAYS ON (the print alarm is "
            + "always on, so pause alarms still ring at night).");
        Switch sw = new Switch(this);
        sw.setText("Freeze work apps outside work hours");
        sw.setTextSize(15);
        sw.setChecked(Freeze.hoursOn(this));
        sw.setOnCheckedChangeListener((x, on) -> {
            Freeze.prefs(this).edit().putBoolean("hours", on).apply();
            Freeze.tick(this, Apps.onWork(this));
            show();
        });
        box.addView(sw);
        LinearLayout hrs = new LinearLayout(this);
        box.addView(hrs);
        button(hrs, "Start " + hhmm(Freeze.start(this)), v -> pick("start", Freeze.start(this)));
        button(hrs, "End " + hhmm(Freeze.end(this)), v -> pick("end", Freeze.end(this)));

        // 4. apps
        heading("Apps");
        small("Tap an app on the work side to freeze it, keep it always on, or take it off. "
            + "New apps: the Play Store with the briefcase badge.");
        EditText search = new EditText(this);
        search.setHint("Search apps");
        search.setSingleLine(true);
        search.setText(query);
        search.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) { }
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) { }
            @Override public void afterTextChanged(Editable s) {
                query = s.toString().trim().toLowerCase(Locale.ROOT);
                fill();
            }
        });
        box.addView(search);
        list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        box.addView(list);
        small(list, "Loading apps...");
        new Thread(() -> {
            final List<Apps.App> a = Apps.all(this);
            runOnUiThread(() -> { apps = a; fill(); });
        }).start();
        // only reschedules / unfreezes; freezing happens at the clock or the switch. Off the main thread with the list.
        new Thread(() -> Freeze.tick(this, null)).start();
    }

    private void freezeAll(boolean frozen) {
        Set<String> s = Apps.onWork(this);
        if (frozen) s.removeAll(Freeze.always(this));
        else s.retainAll(Freeze.frozen(this));
        Set<String> refused = Freeze.set(this, s, frozen);
        toast((frozen ? "Frozen " : "Unfrozen ") + (s.size() - refused.size()) + " apps"
            + (refused.isEmpty() ? "" : "; Android keeps " + refused.size() + " running"));
        show();
    }

    private void pick(final String key, int now) {
        new TimePickerDialog(this, (tp, h, m) -> {
            Freeze.prefs(this).edit().putInt(key, h * 60 + m).apply();
            Freeze.tick(this, Apps.onWork(this));
            show();
        }, now / 60, now % 60, true).show();
    }

    private void fill() {
        if (list == null) return;
        list.removeAllViews();
        for (int pass = 0; pass < 2; pass++) {
            boolean onWork = pass == 0;
            TextView h = new TextView(this);
            h.setText(onWork ? "\nOn the work side" : "\nAdd to the work side");
            h.setTypeface(Typeface.DEFAULT_BOLD);
            h.setTextSize(16);
            list.addView(h);
            for (final Apps.App a : apps) {
                if (a.onWork != onWork) continue;
                if (!query.isEmpty() && !a.label.toLowerCase(Locale.ROOT).contains(query)) continue;
                LinearLayout row = new LinearLayout(this);
                row.setGravity(Gravity.CENTER_VERTICAL);
                row.setPadding(0, px(6), 0, px(6));
                ImageView iv = new ImageView(this);
                iv.setImageDrawable(a.icon);
                if (a.frozen) iv.setAlpha(0.35f);
                row.addView(iv, new LinearLayout.LayoutParams(px(36), px(36)));
                TextView t = new TextView(this);
                String tag = a.frozen ? "   FROZEN" : a.always ? "   ALWAYS ON" : "";
                t.setText(a.label + tag);
                t.setTextSize(15);
                t.setPadding(px(12), 0, px(8), 0);
                row.addView(t, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1));
                if (onWork) {
                    row.setOnClickListener(v -> menu(a));
                } else {
                    Button bt = new Button(this);
                    bt.setText("Add");
                    bt.setOnClickListener(v -> { toast(Apps.add(this, a)); show(); });
                    row.addView(bt);
                }
                list.addView(row);
            }
        }
    }

    private void menu(final Apps.App a) {
        String[] items = {
            a.frozen ? "Unfreeze" : Freeze.PRINT_ALARM.equals(a.pkg) ? "Freeze (its pause alarms are deleted)" : "Freeze",
            a.always ? "Not always on" : "Always on (never frozen by work hours)",
            "Take off the work side",
        };
        new AlertDialog.Builder(this).setTitle(a.label).setItems(items, (d, which) -> {
            Set<String> one = new HashSet<>(Collections.singleton(a.pkg));
            if (which == 0) {
                toast(Freeze.set(this, one, !a.frozen).isEmpty() ? a.label + (a.frozen ? " unfrozen" : " frozen")
                    : "Android keeps " + a.label + " running");
            } else if (which == 1) {
                Freeze.setAlways(this, a.pkg, !a.always);
                if (!a.always && a.frozen) Freeze.set(this, one, false);
            } else {
                toast(Apps.hide(this, a));
            }
            show();
        }).show();
    }

    // ---------------------------------------------------------------- small helpers

    private static String hhmm(int m) {
        return String.format(Locale.ROOT, "%02d:%02d", m / 60, m % 60);
    }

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

    private void heading(String s) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(18);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(0, px(18), 0, px(4));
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
        small(box, s);
    }

    private void small(LinearLayout in, String s) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(14);
        in.addView(t);
    }

    private void button(LinearLayout in, String s, View.OnClickListener l) {
        Button bt = new Button(this);
        bt.setText(s);
        bt.setOnClickListener(l);
        boolean row = in != box;
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(row ? 0 : LinearLayout.LayoutParams.MATCH_PARENT, px(56), row ? 1 : 0);
        lp.topMargin = px(8);
        in.addView(bt, lp);
    }

    private void toast(String s) {
        Toast.makeText(this, s, Toast.LENGTH_LONG).show();
    }
}
