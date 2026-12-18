package app.yours3d.workspace;

import android.app.Activity;
import android.app.Dialog;
import android.app.TimePickerDialog;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.CrossProfileApps;
import android.content.pm.ShortcutInfo;
import android.content.pm.ShortcutManager;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.Icon;
import android.os.Bundle;
import android.os.UserHandle;
import android.os.UserManager;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/** One screen. Personal side: make the work side, or open it. Work side: the day ring, quick actions, the work apps
 *  (tap = open, a frozen one wakes first; hold = its menu), add apps, work hours and days, sharing, lock. */
public final class Main extends Activity {
    private static final String[] DAY = {"S", "M", "T", "W", "T", "F", "S"};

    private LinearLayout box, grid, addList, top;
    private Hero hero;
    private boolean fresh;
    private TextView addHead;
    private DayRing ring;
    private List<Apps.App> apps = Collections.emptyList();
    private String query = "";
    private boolean showHidden;     // v1.9: the phone's own apps Android copies in, folded away

    /**
     * v1.9 (owner 2026-12-19): Android copies these phone apps into every work profile; they are not work tools,
     * so the grid leaves them out. Search finds them, "Show hidden" lists them, and hold an app to hide or show it.
     */
    static final java.util.Set<String> NOT_WORK = new java.util.HashSet<>(java.util.Arrays.asList(
        "com.google.android.projection.gearhead",       // Android Auto
        "com.samsung.android.forest",                   // Digital Wellbeing (Samsung)
        "com.google.android.apps.wellbeing",            // Digital Wellbeing (Google)
        "com.sec.android.app.samsungapps",              // Galaxy Store
        "com.google.android.googlequicksearchbox"));    // Google

    private boolean hidden(String pkg) {
        android.content.SharedPreferences p = Look.prefs(this);
        if (p.getStringSet("hide", Collections.<String>emptySet()).contains(pkg)) return true;
        return NOT_WORK.contains(pkg) && !p.getStringSet("unhide", Collections.<String>emptySet()).contains(pkg);
    }

    private void setHidden(String pkg, boolean hide) {
        android.content.SharedPreferences p = Look.prefs(this);
        java.util.Set<String> h = new java.util.HashSet<>(p.getStringSet("hide", Collections.<String>emptySet()));
        java.util.Set<String> u = new java.util.HashSet<>(p.getStringSet("unhide", Collections.<String>emptySet()));
        if (hide) { u.remove(pkg); if (!NOT_WORK.contains(pkg)) h.add(pkg); }
        else { h.remove(pkg); if (NOT_WORK.contains(pkg)) u.add(pkg); }
        p.edit().putStringSet("hide", h).putStringSet("unhide", u).apply();
        fill();
    }
    private boolean addOpen, shareOpen, freezeOpen;
    /** Apps of the personal side, as the personal side itself listed them (null = not asked yet). */
    private static List<Apps.App> personal;
    /** What the personal side answered, shown in the add card (so a phone that refuses says why). */
    private static String personalNote = "Asking your personal side for its apps…";
    private TextView addNote;
    private static java.lang.ref.WeakReference<Main> live = new java.lang.ref.WeakReference<>(null);

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        ScrollView sv = new ScrollView(this);
        sv.setFitsSystemWindows(true);
        sv.setBackgroundColor(Look.BG);
        box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(px(18), px(14), px(18), px(32));
        sv.addView(box);
        setContentView(sv);
    }

    @Override
    protected void onResume() {
        super.onResume();
        live = new java.lang.ref.WeakReference<>(this);
        show();
    }

    @Override
    protected void onPause() {
        live.clear();
        super.onPause();
    }

    /** An install or uninstall finished: show the new list if the screen is open. */
    static void refresh() {
        Main m = live.get();
        if (m != null) m.runOnUiThread(m::show);
    }

    /** A new app arrived: confetti. */
    static void party() {
        Main m = live.get();
        if (m != null) m.runOnUiThread(() -> {
            m.show();
            if (m.hero != null) m.hero.post(m.hero::party);
        });
    }

    private void show() {
        Look.apply(this);
        box.removeAllViews();
        fresh = true;
        if (Policy.isWorkSide(this)) workSide(); else personalSide();
    }

    // ================================================================ personal side

    private void personalSide() {
        hero = new Hero(this);
        hero.set("", "Shop and personal, apart on one phone");
        box.addView(hero);
        CrossProfileApps cpa = getSystemService(CrossProfileApps.class);
        List<UserHandle> work = cpa == null ? Collections.<UserHandle>emptyList() : cpa.getTargetUserProfiles();
        LinearLayout k = card(box);
        if (!work.isEmpty()) {
            k.addView(Look.text(this, "Your work side is ready", 20, Look.GOLD, true));
            tick(k, "Work apps have a briefcase badge, in the Work tab of the app list");
            tick(k, "Copy, paste and share files both ways");
            tick(k, "Pause every work app with the \"Work apps\" switch in quick settings (Print alarm stops ringing too)");
            final UserHandle u = work.get(0);
            TextView go = Look.hero(this, "Open the work side");
            go.setOnClickListener(v -> cpa.startMainActivity(new ComponentName(this, Main.class), u));
            add(k, go, 16);
            return;
        }
        DevicePolicyManager dpm = getSystemService(DevicePolicyManager.class);
        boolean allowed = dpm != null && dpm.isProvisioningAllowed(DevicePolicyManager.ACTION_PROVISION_MANAGED_PROFILE);
        k.addView(Look.text(this, "A separate work side for the shop", 20, Look.GOLD, true));
        tick(k, "Its own apps, accounts, files and notifications");
        tick(k, "Nothing locked: copy, paste and share files both ways");
        tick(k, "Freeze work apps at night so they use no battery");
        if (allowed) {
            TextView go = Look.hero(this, "Create the work side");
            go.setOnClickListener(v -> create());
            add(k, go, 16);
            return;
        }
        UserManager um = getSystemService(UserManager.class);
        boolean other = um != null && um.getUserProfiles().size() > 1;
        LinearLayout w = card(box);
        w.addView(Look.text(this, other ? "Another app already made a work side" : "Android says no work side can be made now", 17, Look.RED, true));
        if (other) {
            TextView t = Look.text(this, "Android allows only one. Copy what you need from it first: its apps and files are deleted.\n\n"
                + "1. Open Island or Shelter and use its remove button, or Settings > Accounts and backup > Manage accounts > Work > "
                + "Uninstall work profile.\n2. Open this app again and tap Create the work side.", 15, Look.INK, false);
            add(w, t, 8);
        }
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
        if (req == Lister.REQ) {
            if (res == RESULT_OK && data != null) takePersonal(data);
            else {
                String why = data == null ? null : data.getStringExtra(Lister.WHY);
                personalNote = "Your personal side did not answer" + (why == null ? "" : " (" + why + ")")
                    + ". Showing only built-in apps. Play Store apps: open the work Play Store (briefcase) and install there.";
            }
            fill();
        }
        if (req == Installer.PICK && res == RESULT_OK && data != null && data.getData() != null) {
            final android.net.Uri apk = data.getData();
            toast("Installing...");
            new Thread(() -> {
                String err = Installer.install(this, apk);
                if (err != null) runOnUiThread(() -> toast(err));
            }).start();
        }
    }

    // ================================================================ work side

    private void workSide() {
        hero = new Hero(this);
        hero.set(Look.prefs(this).getString("name", ""), today(-1));
        box.addView(hero);

        // 1. most used, then the work apps
        top = new LinearLayout(this);
        top.setOrientation(LinearLayout.VERTICAL);
        box.addView(top);
        section("Work apps", "Tap to open. Hold for more: pin, uninstall, take off.");
        if (apps.size() > 12 || !query.isEmpty()) {
            EditText search = new EditText(this);
            search.setHint("Search apps");
            search.setHintTextColor(Look.DIM);
            search.setTextColor(Look.INK);
            search.setSingleLine(true);
            search.setText(query);
            search.setBackground(Look.round(Look.CARD, px(24)));
            search.setPadding(px(18), px(12), px(18), px(12));
            search.addTextChangedListener(new TextWatcher() {
                @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) { }
                @Override public void onTextChanged(CharSequence s, int a, int b, int c) { }
                @Override public void afterTextChanged(Editable s) {
                    query = s.toString().trim().toLowerCase(Locale.ROOT);
                    fill();
                }
            });
            add(box, search, 10);
        }
        grid = new LinearLayout(this);
        grid.setOrientation(LinearLayout.VERTICAL);
        add(box, grid, 6);
        grid.addView(Look.text(this, "Loading apps...", 14, Look.DIM, false));

        // 2. add or install
        LinearLayout two = row(box, 12);
        TextView addB = Look.hero(this, addOpen ? "Close the list" : "+ Add apps");
        addB.setOnClickListener(v -> {
            addOpen = !addOpen;
            if (addOpen) askPersonal();
            show();
        });
        weight(two, addB, 10);
        TextView apk = Look.pill(this, "Install APK file", Look.CARD2, Look.INK);
        apk.setOnClickListener(v -> Installer.pick(this));
        weight(two, apk, 0);
        LinearLayout ak = card(box);
        ak.setVisibility(addOpen ? View.VISIBLE : View.GONE);
        addHead = Look.text(this, "Your personal apps", 16, Look.INK, true);
        ak.addView(addHead);
        addNote = Look.text(this, personalNote, 12.5f, Look.GOLD, false);
        ak.addView(addNote);
        ak.addView(Look.text(this, "Add makes a separate work copy with its own login. Or install new ones from the "
            + "Play Store with the briefcase badge.", 13, Look.DIM, false));
        addList = new LinearLayout(this);
        addList.setOrientation(LinearLayout.VERTICAL);
        ak.addView(addList);

        // 3. lock
        LinearLayout lk = card(box);
        lk.addView(Look.text(this, "Lock", 16, Look.INK, true));
        lk.addView(Look.text(this, "A separate PIN or fingerprint for the work side; Lock work locks only the work side.", 14, Look.DIM, false));
        LinearLayout lr = row(lk, 12);
        TextView now = Look.pill(this, "Lock work now", Look.INK, Look.BG);
        now.setOnClickListener(v -> toast(Go.lock(this)));
        weight(lr, now, 10);
        TextView set = Look.pill(this, "Set work lock", Look.CARD2, Look.INK);
        set.setOnClickListener(v -> {
            try { startActivity(new Intent(DevicePolicyManager.ACTION_SET_NEW_PASSWORD)); }
            catch (RuntimeException e) { toast("Not on this phone: " + e.getMessage()); }
        });
        weight(lr, set, 0);

        // 4. sharing
        sharing();

        // 5. his own look
        personal();

        // 6. freezing, folded away
        freezing();

        add(box, Look.text(this, "Tip: hold a work app and pick Pin to home screen for a one-tap shortcut.", 13, Look.DIM, false), 18);

        new Thread(() -> {
            Go.menu(this);
            Freeze.tick(this, null);    // reschedules and wakes what the clock froze; freezing happens at the clock
            final List<Apps.App> a = Apps.all(this);
            runOnUiThread(() -> {
                boolean searchNeeded = (apps.isEmpty() && a.size() > 12);
                apps = a;
                if (searchNeeded) show(); else fill();
            });
        }).start();
    }

    private static String today(int n) {
        Calendar c = Calendar.getInstance();
        String d = c.getDisplayName(Calendar.DAY_OF_WEEK, Calendar.LONG, Locale.ENGLISH) + ", " + c.get(Calendar.DAY_OF_MONTH) + " "
            + c.getDisplayName(Calendar.MONTH, Calendar.SHORT, Locale.ENGLISH);
        return d;   // v1.9: no "14 work apps" (owner 2026-12-19)
    }

    /** "Make it yours": his name for the greeting, a colour theme, small or big icons. */
    private void personal() {
        LinearLayout k = card(box);
        k.addView(Look.text(this, "Make it yours", 16, Look.INK, true));
        k.addView(Look.text(this, "Your name for the greeting, your colours, your icon size.", 13, Look.DIM, false));
        EditText n = new EditText(this);
        n.setHint("Your name");
        n.setHintTextColor(Look.DIM);
        n.setTextColor(Look.INK);
        n.setSingleLine(true);
        n.setFilters(new android.text.InputFilter[] {new android.text.InputFilter.LengthFilter(24)});
        n.setText(Look.prefs(this).getString("name", ""));
        n.setBackground(Look.round(Look.CARD2, px(22)));
        n.setPadding(px(16), px(11), px(16), px(11));
        n.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) { }
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) { }
            @Override public void afterTextChanged(Editable s) {
                String v = s.toString().replaceAll("[\\p{Cntrl}]", "").trim();
                Look.prefs(Main.this).edit().putString("name", v).apply();
                if (hero != null) hero.set(v, today(workCount()));
            }
        });
        add(k, n, 12);

        LinearLayout sw = row(k, 14);
        int cur = Look.theme(this);
        for (int i = 0; i < Look.PAIR.length; i++) {
            final int th = i;
            TextView d = Look.text(this, i == cur ? "\u2713" : "", 18, 0xFF14161A, true);
            d.setGravity(Gravity.CENTER);
            GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TL_BR, Look.PAIR[i]);
            g.setShape(GradientDrawable.OVAL);
            if (i == cur) g.setStroke(px(3), Look.INK);
            d.setBackground(g);
            d.setContentDescription(Look.THEME[i] + " colours" + (i == cur ? ", chosen" : ""));
            d.setOnClickListener(v -> {
                Look.prefs(this).edit().putInt("theme", th).apply();
                show();
                if (hero != null) hero.post(hero::party);
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, px(44), 1);
            lp.rightMargin = i < Look.PAIR.length - 1 ? px(8) : 0;
            sw.addView(d, lp);
        }
        add(k, Look.text(this, Look.THEME[cur], 12, Look.GOLD, true), 6);

        boolean big = Look.prefs(this).getBoolean("big", false);
        LinearLayout sz = row(k, 12);
        TextView sm = Look.pill(this, "Small icons", big ? Look.CARD2 : Look.GOLD, big ? Look.INK : Look.BG);
        TextView bg = Look.pill(this, "Big icons", big ? Look.GOLD : Look.CARD2, big ? Look.BG : Look.INK);
        sm.setOnClickListener(v -> { Look.prefs(this).edit().putBoolean("big", false).apply(); show(); });
        bg.setOnClickListener(v -> { Look.prefs(this).edit().putBoolean("big", true).apply(); show(); });
        weight(sz, sm, 8);
        weight(sz, bg, 0);
    }

    private int workCount() {
        int n = 0;
        for (Apps.App a : apps) if (a.onWork) n++;
        return n;
    }

    /** Freeze all / wake all, the day ring, work hours and days, freeze again: one closed section at the bottom. */
    private void freezing() {
        LinearLayout k = card(box);
        boolean on = Freeze.hoursOn(this);
        TextView h = Look.text(this, (freezeOpen ? "\u25BE  " : "\u25B8  ") + "Freeze and work hours", 16, Look.INK, true);
        h.setBackground(Look.press(null));
        h.setMinHeight(px(40));
        h.setGravity(Gravity.CENTER_VERTICAL);
        h.setOnClickListener(v -> { freezeOpen = !freezeOpen; show(); });
        k.addView(h);
        int frozen = Freeze.frozen(this).size();
        k.addView(Look.text(this, (on ? "Work hours on: " + hhmm(Freeze.start(this)) + " to " + hhmm(Freeze.end(this)) : "Work hours off")
            + (frozen > 0 ? " \u00B7 " + frozen + " frozen" : ""), 13, Look.DIM, false));
        if (!freezeOpen) return;
        k.addView(Look.text(this, "A frozen app cannot run, so it uses no battery; its icon goes away until you open it here.", 14, Look.DIM, false));
        ring = new DayRing(this);
        add(k, ring, 8);
        LinearLayout acts = row(k, 8);
        TextView fa = Look.pill(this, "Freeze all", Look.ICE, Look.BG);
        fa.setOnClickListener(v -> { toast(Freeze.all(this, true)); show(); });
        weight(acts, fa, 10);
        TextView wa = Look.pill(this, "Wake all", Look.CARD2, Look.INK);
        wa.setOnClickListener(v -> { toast(Freeze.all(this, false)); show(); });
        weight(acts, wa, 0);
        hours(k);
    }

    private void hours(LinearLayout k) {
        View sep = new View(this);
        sep.setBackgroundColor(Look.LINE);
        LinearLayout.LayoutParams sl = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, px(1));
        sl.topMargin = px(16);
        sl.bottomMargin = px(10);
        k.addView(sep, sl);
        LinearLayout top = row(k, 0);
        top.setGravity(Gravity.CENTER_VERTICAL);
        TextView t = Look.text(this, "Work hours", 16, Look.INK, true);
        top.addView(t, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        Switch sw = new Switch(this);
        sw.setChecked(Freeze.hoursOn(this));
        sw.setContentDescription("Freeze work apps outside work hours");
        sw.setOnCheckedChangeListener((x, on) -> {
            Freeze.prefs(this).edit().putBoolean("hours", on).apply();
            retick();
        });
        top.addView(sw);
        k.addView(Look.text(this, "Outside these hours and on days off every work app is frozen, except ALWAYS ON ones "
            + "(the print alarm, so pause alarms still ring).", 14, Look.DIM, false));

        LinearLayout tm = row(k, 12);
        TextView s = Look.pill(this, "From " + hhmm(Freeze.start(this)), Look.CARD2, Look.GOLD);
        TextView e = Look.pill(this, "To " + hhmm(Freeze.end(this)), Look.CARD2, Look.GOLD);
        s.setOnClickListener(v -> pick("start", Freeze.start(this)));
        e.setOnClickListener(v -> pick("end", Freeze.end(this)));
        weight(tm, s, 8);
        weight(tm, e, 0);

        LinearLayout days = row(k, 12);
        for (int d = 1; d <= 7; d++) {
            final int day = d;
            boolean on = Freeze.workDay(this, d);
            TextView c = Look.text(this, DAY[d - 1], 14, on ? Look.BG : Look.DIM, true);
            c.setGravity(Gravity.CENTER);
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL);
            g.setColor(on ? Look.GOLD : Look.CARD2);
            c.setBackground(Look.press(g));
            Calendar dn = Calendar.getInstance();
            dn.set(Calendar.DAY_OF_WEEK, d);
            c.setContentDescription(dn.getDisplayName(Calendar.DAY_OF_WEEK, Calendar.LONG, Locale.ENGLISH) + (on ? ": work day" : ": day off"));
            c.setOnClickListener(v -> {
                Freeze.prefs(this).edit().putInt("days", Freeze.days(this) ^ (1 << (day - 1))).apply();
                retick();
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, px(40), 1);
            lp.rightMargin = d < 7 ? px(6) : 0;
            days.addView(c, lp);
        }
        k.addView(Look.text(this, "Gold days are work days.", 12, Look.DIM, false));

        View line = new View(this);
        line.setBackgroundColor(Look.LINE);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, px(1));
        lp.topMargin = px(14);
        lp.bottomMargin = px(10);
        k.addView(line, lp);
        LinearLayout rf = row(k, 0);
        rf.setGravity(Gravity.CENTER_VERTICAL);
        rf.addView(Look.text(this, "Freeze again after use", 16, Look.INK, true), new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        Switch rs = new Switch(this);
        rs.setChecked(Freeze.refreezeOn(this));
        rs.setContentDescription("Freeze again after use");
        rs.setOnCheckedChangeListener((x, on) -> {
            Freeze.prefs(this).edit().putBoolean("refreeze", on).apply();
            if (!on) { Freeze.clearWoken(this); Refreeze.unplan(this); }
        });
        rf.addView(rs);
        k.addView(Look.text(this, "A frozen app you open with one tap freezes again once the phone has slept a while.", 14, Look.DIM, false));
    }

    private void retick() {
        new Thread(() -> {
            Freeze.tick(this, Apps.onWork(this));
            runOnUiThread(this::show);
        }).start();
    }

    private void sharing() {
        LinearLayout k = card(box);
        List<String> st;
        try {
            st = Policy.status(this);
        } catch (RuntimeException e) {     // right after a restart Android can be slow to load the work side
            k.addView(Look.text(this, "Sharing between the two sides", 16, Look.INK, true));
            k.addView(Look.text(this, "Android is still starting the work side. Open this again in a minute.", 14, Look.DIM, false));
            return;
        }
        int locked = 0;
        for (String s : st) if (s.startsWith("LOCKED")) locked++;
        TextView h = Look.text(this, "Sharing between the two sides", 16, Look.INK, true);
        h.setBackground(Look.press(null));
        h.setMinHeight(px(40));
        h.setGravity(Gravity.CENTER_VERTICAL);
        h.setOnClickListener(v -> { shareOpen = !shareOpen; show(); });
        k.addView(h);
        k.addView(Look.text(this, locked == 0 ? "\u2713  Everything open (" + st.size() + ")" : "\u2715  " + locked + " still locked by the phone",
            14, locked == 0 ? Look.GREEN : Look.RED, true));
        if (shareOpen) {
            for (String s : st) {
                boolean l = s.startsWith("LOCKED");
                String name = s.replaceFirst("^(LOCKED|open)\\s+", "");
                add(k, Look.text(this, (l ? "\u2715  " : "\u2713  ") + name, 14, l ? Look.RED : Look.INK, false), 6);
            }
            TextView again = Look.pill(this, "Open everything again", Look.CARD2, Look.INK);
            again.setOnClickListener(v -> {
                List<String> f = Policy.apply(this);
                Apps.allowWidgets(this);
                toast(f.isEmpty() ? "Everything open" : "Not allowed by the phone: " + f);
                show();
            });
            add(k, again, 12);
        } else {
            k.addView(Look.text(this, "Tap to see each item", 12, Look.DIM, false));
        }
    }

    private void pick(final String key, int now) {
        new TimePickerDialog(this, (tp, h, m) -> {
            Freeze.prefs(this).edit().putInt(key, h * 60 + m).apply();
            retick();
        }, now / 60, now % 60, true).show();
    }

    // ---------------------------------------------------------------- the app grid

    private void fill() {
        if (grid == null) return;
        List<Apps.App> show = new ArrayList<>(), others = new ArrayList<>();
        java.util.Set<String> known = new java.util.HashSet<>();
        for (Apps.App a : apps) {
            known.add(a.pkg);
            if (!matches(a, query)) continue;
            if (a.onWork) show.add(a); else others.add(a);
        }
        if (personal != null) {     // the personal side's own list: its Play Store apps too
            for (Apps.App a : personal) {
                if (known.contains(a.pkg) && !notOnWork(a.pkg)) continue;
                if (!matches(a, query)) continue;
                boolean dup = false;
                for (Apps.App o : others) if (o.pkg.equals(a.pkg)) {
                    dup = true;
                    if (o.apks == null) o.apks = a.apks;
                    break;
                }
                if (!dup) others.add(a);
            }
            Collections.sort(others, (x, y) -> x.label.compareToIgnoreCase(y.label));
        }
        grid.removeAllViews();
        // v1.9: Print alarm pinned on top (what he checks most at night), the phone's own apps folded away
        Apps.App alarm = null;
        int hid = 0;
        for (java.util.Iterator<Apps.App> it = show.iterator(); it.hasNext(); ) {
            Apps.App a = it.next();
            if (query.isEmpty() && Freeze.PRINT_ALARM.equals(a.pkg)) { alarm = a; it.remove(); }
            else if (query.isEmpty() && hidden(a.pkg)) { hid++; if (!showHidden) it.remove(); }
        }
        mostUsed(show, alarm);
        if (show.isEmpty()) grid.addView(Look.text(this, query.isEmpty() ? "No work apps yet: tap + Add apps" : "No app called that", 14, Look.DIM, false));
        boolean big = Look.prefs(this).getBoolean("big", false);
        int cols = big ? 3 : 4;
        LinearLayout r = null;
        for (int i = 0; i < show.size(); i++) {
            if (i % cols == 0) {
                r = new LinearLayout(this);
                grid.addView(r);
            }
            final Apps.App a = show.get(i);
            AppTile t = new AppTile(this);
            t.set(a, big);
            t.setOnClickListener(v -> open(a));
            t.setOnLongClickListener(v -> { sheet(a); return true; });
            r.addView(t, new LinearLayout.LayoutParams(0, px(big ? 124 : 104), 1));
            if (fresh) {     // tiles pop in one after another
                t.setAlpha(0f);
                t.setScaleX(0.6f);
                t.setScaleY(0.6f);
                t.animate().alpha(1f).scaleX(1f).scaleY(1f).setStartDelay(30L * i).setDuration(320)
                    .setInterpolator(new android.view.animation.OvershootInterpolator(2f)).start();
            }
        }
        if (r != null) for (int i = show.size() % cols; i > 0 && i < cols; i++) r.addView(new View(this), new LinearLayout.LayoutParams(0, 1, 1));
        if (hid > 0) {
            TextView more = Look.text(this, showHidden ? "Fold away the hidden apps" : "Show " + hid + " hidden app" + (hid == 1 ? "" : "s"), 13, Look.DIM, false);
            more.setGravity(Gravity.CENTER);
            more.setPadding(0, px(10), 0, px(6));
            more.setOnClickListener(v -> { showHidden = !showHidden; fill(); });
            grid.addView(more);
        }
        fresh = false;

        addHead.setText("Your personal apps (" + others.size() + ")");
        if (addNote != null) addNote.setText(personalNote);
        addList.removeAllViews();
        if (!addOpen) return;
        for (final Apps.App a : others) {
            LinearLayout row = row(addList, 6);
            row.setGravity(Gravity.CENTER_VERTICAL);
            ImageView iv = new ImageView(this);
            iv.setImageDrawable(a.icon);
            row.addView(iv, new LinearLayout.LayoutParams(px(36), px(36)));
            TextView n = Look.text(this, a.label, 15, Look.INK, false);
            n.setPadding(px(12), 0, px(8), 0);
            row.addView(n, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
            TextView b = Look.pill(this, "+ Add", Look.GOLD, Look.BG);
            b.setMinHeight(px(38));
            b.setPadding(px(16), px(6), px(16), px(6));
            b.setOnClickListener(v -> {
                if (a.system || a.apks == null) { toast(Apps.add(this, a)); show(); return; }
                b.setEnabled(false);
                b.setText("Adding…");
                new Thread(() -> {      // copying a big app takes a few seconds
                    String m = Apps.add(getApplicationContext(), a);
                    runOnUiThread(() -> { toast(m); show(); });
                }).start();
            });
            row.addView(b);
        }
    }

    private boolean notOnWork(String pkg) {
        for (Apps.App a : apps) if (a.pkg.equals(pkg)) return !a.onWork;
        return true;
    }

    /** Print alarm pinned on top, then up to four big cards for the apps he opens most. */
    private void mostUsed(List<Apps.App> work, Apps.App alarm) {
        if (top == null) return;
        top.removeAllViews();
        if (!query.isEmpty()) return;
        if (alarm != null) pinned(alarm);
        final android.content.SharedPreferences u = getSharedPreferences("use", MODE_PRIVATE);
        List<Apps.App> m = new ArrayList<>();
        for (Apps.App a : work) if (u.getInt(a.pkg, 0) > 0 && !hidden(a.pkg)) m.add(a);
        if (m.isEmpty()) return;
        Collections.sort(m, (a, b) -> Integer.compare(u.getInt(b.pkg, 0), u.getInt(a.pkg, 0)));
        if (m.size() > 4) m = m.subList(0, 4);
        section("Most used", "Your favourites, one tap away");
        LinearLayout r = row(top, 12);
        for (int i = 0; i < 4; i++) {
            if (i >= m.size()) { r.addView(new View(this), new LinearLayout.LayoutParams(0, 1, 1)); continue; }
            final Apps.App a = m.get(i);
            int z = px(44);
            Bitmap b = Bitmap.createBitmap(z, z, Bitmap.Config.ARGB_8888);
            if (a.icon != null) { a.icon.setBounds(0, 0, z, z); a.icon.draw(new Canvas(b)); }
            int tint = Look.tintOf(b);
            LinearLayout k = new LinearLayout(this);
            k.setOrientation(LinearLayout.VERTICAL);
            k.setGravity(Gravity.CENTER_HORIZONTAL);
            GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[] {Look.alpha(tint, 0.42f), Look.alpha(tint, 0.10f)});
            g.setCornerRadius(px(22));
            k.setBackground(Look.press(g));
            k.setPadding(px(6), px(14), px(6), px(12));
            ImageView iv = new ImageView(this);
            iv.setImageBitmap(b);
            k.addView(iv, new LinearLayout.LayoutParams(z, z));
            TextView l = Look.text(this, a.label, 12.5f, Look.INK, true);
            l.setSingleLine(true);
            l.setEllipsize(android.text.TextUtils.TruncateAt.END);
            l.setGravity(Gravity.CENTER);
            l.setPadding(0, px(8), 0, 0);
            k.addView(l);
            k.setOnClickListener(v -> open(a));
            k.setOnLongClickListener(v -> { sheet(a); return true; });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
            lp.rightMargin = i < 3 ? px(8) : 0;
            r.addView(k, lp);
        }
    }

    /** Ask the personal side for its apps (it answers at once, nothing shows on screen). */
    private void askPersonal() {
        try {     // our own Lister is off on the work side, so the request can only cross over
            getPackageManager().setComponentEnabledSetting(new ComponentName(this, Lister.class),
                android.content.pm.PackageManager.COMPONENT_ENABLED_STATE_DISABLED, android.content.pm.PackageManager.DONT_KILL_APP);
            if (getPackageManager().queryIntentActivities(Lister.ask(), android.content.pm.PackageManager.MATCH_DEFAULT_ONLY).isEmpty())
                Policy.apply(this);     // the link to the personal side is missing: set it up first
            startActivityForResult(Lister.ask(), Lister.REQ);
        } catch (RuntimeException e) {
            // the share bridge is missing (sharing locked again): open it and try once more
            Policy.apply(this);
            try { startActivityForResult(Lister.ask(), Lister.REQ); }
            catch (RuntimeException e2) { toast("Could not reach the personal side: " + e2.getMessage()); }
        }
    }

    private void takePersonal(Intent d) {
        ArrayList<String> p = d.getStringArrayListExtra(Lister.PKGS), l = d.getStringArrayListExtra(Lister.LABELS);
        boolean[] s = d.getBooleanArrayExtra(Lister.SYSTEM);
        Bundle ic = d.getBundleExtra(Lister.ICONS), fl = d.getBundleExtra(Lister.FILES);
        if (p == null || l == null || s == null || p.size() != l.size() || s.length < p.size()) return;
        List<Apps.App> out = new ArrayList<>();
        for (int i = 0; i < p.size(); i++) {
            Apps.App a = new Apps.App();
            a.pkg = p.get(i);
            a.label = l.get(i);
            a.system = s[i];
            a.apks = fl == null ? null : fl.getStringArray(a.pkg);
            byte[] png = ic == null ? null : ic.getByteArray(a.pkg);
            Bitmap bm = png == null ? null : android.graphics.BitmapFactory.decodeByteArray(png, 0, png.length);
            a.icon = bm != null ? new android.graphics.drawable.BitmapDrawable(getResources(), bm)
                : getPackageManager().getDefaultActivityIcon();
            out.add(a);
        }
        personal = out;
        personalNote = out.size() + " apps from your personal side, Play Store ones too";
    }

    private static boolean matches(Apps.App a, String q) {
        return q.isEmpty() || a.label.toLowerCase(Locale.ROOT).contains(q) || a.pkg.toLowerCase(Locale.ROOT).contains(q);
    }

    /** v1.9: Print alarm as one wide card above Most used. */
    private void pinned(final Apps.App a) {
        LinearLayout k = new LinearLayout(this);
        k.setGravity(Gravity.CENTER_VERTICAL);
        k.setBackground(Look.press(Look.round(Look.CARD, px(22))));
        k.setPadding(px(16), px(12), px(16), px(12));
        ImageView iv = new ImageView(this);
        iv.setImageDrawable(a.icon);
        k.addView(iv, new LinearLayout.LayoutParams(px(44), px(44)));
        LinearLayout names = new LinearLayout(this);
        names.setOrientation(LinearLayout.VERTICAL);
        names.setPadding(px(14), 0, px(8), 0);
        names.addView(Look.text(this, a.label, 17, Look.INK, true));
        names.addView(Look.text(this, a.frozen ? "Frozen: tap to wake it" : "Next swap and finish", 13, a.frozen ? Look.ICE : Look.DIM, false));
        k.addView(names, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        k.addView(Look.text(this, "Open", 14, Look.GOLD, true));
        k.setOnClickListener(v -> open(a));
        k.setOnLongClickListener(v -> { sheet(a); return true; });
        add(top, k, 14);
    }

    private void open(Apps.App a) {
        String msg = Apps.open(this, a.pkg);
        if (msg != null) toast(a.label + ": " + msg);
    }

    /** The menu of one work app, from the bottom. */
    private void sheet(final Apps.App a) {
        final Dialog d = new Dialog(this);
        d.requestWindowFeature(Window.FEATURE_NO_TITLE);
        LinearLayout s = new LinearLayout(this);
        s.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Look.CARD);
        float r = px(26);
        bg.setCornerRadii(new float[] {r, r, r, r, 0, 0, 0, 0});
        s.setBackground(bg);
        s.setPadding(px(20), px(18), px(20), px(30));

        LinearLayout top = row(s, 0);
        top.setGravity(Gravity.CENTER_VERTICAL);
        ImageView iv = new ImageView(this);
        iv.setImageDrawable(a.icon);
        top.addView(iv, new LinearLayout.LayoutParams(px(48), px(48)));
        LinearLayout names = new LinearLayout(this);
        names.setOrientation(LinearLayout.VERTICAL);
        names.setPadding(px(14), 0, 0, 0);
        names.addView(Look.text(this, a.label, 19, Look.INK, true));
        names.addView(Look.text(this, a.frozen ? "Frozen: uses no battery" : a.always ? "Always on: never frozen by work hours" : "Awake",
            13, a.frozen ? Look.ICE : a.always ? Look.GOLD : Look.DIM, false));
        top.addView(names);

        item(s, d, a.frozen ? "Wake and open" : "Open", Look.INK, () -> open(a));
        item(s, d, "Pin to home screen", Look.INK, () -> pin(a));
        if (!Freeze.PRINT_ALARM.equals(a.pkg)) {
            final boolean h = hidden(a.pkg);
            item(s, d, h ? "Show in Work apps" : "Hide from Work apps (search still finds it)", Look.INK, () -> setHidden(a.pkg, !h));
        }
        // v1.10 (review 2026-12-19): anything that silences Print alarm asks first
        final boolean alarm = Freeze.PRINT_ALARM.equals(a.pkg);
        item(s, d, a.system ? "Uninstall (not possible: part of the phone)" : "Uninstall work copy (personal one stays)", a.system ? Look.DIM : Look.RED, () -> {
            if (a.system) return;
            sure(alarm, "uninstall it", () -> {
                String err = Installer.uninstall(this, a.pkg);    // Android asks once to confirm
                if (err != null) toast(err);
            });
        });
        item(s, d, "Take off the work side (keeps its data)", Look.INK, () -> sure(alarm, "take it off the work side", () -> toast(Apps.hide(this, a))));
        if (a.frozen) {
            item(s, d, "Wake and keep awake", Look.DIM, () -> {
                toast(Freeze.set(this, Collections.singleton(a.pkg), false).isEmpty() ? a.label + " is awake" : "Android would not wake it");
                Freeze.stayAwake(this, a.pkg);
            });
        } else {
            item(s, d, alarm ? "Freeze (its pause alarms are deleted)" : "Freeze", Look.DIM, () -> sure(alarm, "freeze it", () ->
                toast(Freeze.set(this, Collections.singleton(a.pkg), true).isEmpty() ? a.label + " frozen" : "Android keeps " + a.label + " running")));
        }
        if (Freeze.hoursOn(this) && !(alarm && a.always)) { // Print alarm stays always on
            item(s, d, a.always ? "Not always on" : "Always on (never frozen by work hours)", Look.DIM, () -> {
                Freeze.setAlways(this, a.pkg, !a.always);
                if (!a.always && a.frozen) Freeze.set(this, Collections.singleton(a.pkg), false);
            });
        }

        d.setContentView(s);
        Window w = d.getWindow();
        if (w != null) {
            w.setBackgroundDrawable(new ColorDrawable(0));
            w.setGravity(Gravity.BOTTOM);
            w.setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        }
        d.show();
    }

    /** v1.10: for Print alarm, ask first: frozen, taken off or uninstalled, its pause alarms stop. */
    private void sure(boolean alarm, String what, final Runnable r) {
        if (!alarm) { r.run(); return; }
        new android.app.AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle("Pause alarms will stop")
            .setMessage("If you " + what + ", Print alarm cannot ring for pauses or finished prints. Do it anyway?")
            .setPositiveButton("Yes, " + what, (x, y) -> r.run())
            .setNegativeButton("Keep it ringing", null)
            .show();
    }

    private void item(LinearLayout in, final Dialog d, String s, int colour, final Runnable r) {
        TextView t = Look.text(this, s, 16, colour, false);
        t.setMinHeight(px(52));
        t.setGravity(Gravity.CENTER_VERTICAL);
        t.setPadding(px(4), 0, px(4), 0);
        t.setBackground(Look.press(null));
        t.setOnClickListener(v -> { d.dismiss(); r.run(); show(); });
        add(in, t, 4);
    }

    private void pin(Apps.App a) {
        ShortcutManager sm = getSystemService(ShortcutManager.class);
        if (sm == null || !sm.isRequestPinShortcutSupported()) {
            toast("This home screen does not take pinned shortcuts");
            return;
        }
        int z = px(48);
        Bitmap b = Bitmap.createBitmap(z, z, Bitmap.Config.ARGB_8888);
        if (a.icon != null) {
            a.icon.setBounds(0, 0, z, z);
            a.icon.draw(new Canvas(b));
        }
        ShortcutInfo si = new ShortcutInfo.Builder(this, "open:" + a.pkg).setShortLabel(a.label).setIcon(Icon.createWithBitmap(b))
            .setIntent(new Intent(Go.OPEN).setClass(this, Go.class).putExtra(Go.PKG, a.pkg)).build();
        try {
            sm.requestPinShortcut(si, null);
        } catch (RuntimeException e) {
            toast("The home screen refused: " + e.getMessage());
        }
    }

    // ---------------------------------------------------------------- small helpers

    private static String hhmm(int m) {
        return String.format(Locale.ROOT, "%02d:%02d", m / 60, m % 60);
    }

    private int px(float v) {
        return Look.px(this, v);
    }

    private void section(String title, String sub) {
        LinearLayout in = (top != null && title.equals("Most used")) ? top : box;
        LinearLayout r = row(in, 22);
        r.setGravity(Gravity.CENTER_VERTICAL);
        View bar = new View(this);
        bar.setBackground(Look.glow(px(3)));
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(px(6), px(22));
        bl.rightMargin = px(10);
        r.addView(bar, bl);
        r.addView(Look.text(this, title, 20, Look.INK, true));
        TextView s = Look.text(this, sub, 13, Look.DIM, false);
        s.setPadding(px(16), 0, 0, 0);
        in.addView(s);
    }

    private LinearLayout card(LinearLayout in) {
        LinearLayout k = new LinearLayout(this);
        k.setOrientation(LinearLayout.VERTICAL);
        k.setBackground(Look.round(Look.CARD, px(24)));
        k.setPadding(px(18), px(16), px(18), px(18));
        add(in, k, 14);
        return k;
    }

    private LinearLayout row(LinearLayout in, int top) {
        LinearLayout r = new LinearLayout(this);
        r.setOrientation(LinearLayout.HORIZONTAL);
        add(in, r, top);
        return r;
    }

    private void add(LinearLayout in, View v, int top) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = px(top);
        in.addView(v, lp);
    }

    private void weight(LinearLayout in, View v, int right) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        lp.rightMargin = px(right);
        in.addView(v, lp);
    }

    private void tick(LinearLayout in, String s) {
        add(in, Look.text(this, "\u2713  " + s, 15, Look.INK, false), 8);
    }

    private void toast(String s) {
        Toast.makeText(this, s, Toast.LENGTH_LONG).show();
    }
}
