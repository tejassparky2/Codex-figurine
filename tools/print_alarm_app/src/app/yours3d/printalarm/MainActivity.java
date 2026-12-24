package app.yours3d.printalarm;

import android.app.Activity;
import android.app.Dialog;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.widget.TextView;
import android.widget.Toast;

import java.util.List;

/** Home: the time to the next swap on a spool, its filament running down through all pauses, and the swaps that are done. */
public class MainActivity extends Activity {
    private static final long MIN = 60_000;
    private static final int HISTORY_SHOWN = 5;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private String shown;
    private Dialog sheet;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        setContentView(R.layout.main);
        Ui.edges(this, (View) findViewById(R.id.content).getParent(), findViewById(R.id.bottom));
        findViewById(R.id.settings).setOnClickListener(v -> startActivity(new Intent(this, SettingsActivity.class)));
        findViewById(R.id.problems).setOnClickListener(v -> startActivity(new Intent(this, SettingsActivity.class)));
        findViewById(R.id.add).setOnClickListener(v -> startActivity(new Intent(this, AddActivity.class)));
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (!RingService.ringing.isEmpty()) {
            startActivity(new Intent(this, RingActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        }
        try {
            Alarms.restore(this); // in case the phone had put the app to sleep
        } catch (SecurityException notAllowed) { /* the check below says what to switch on */ }
        String feed = Feed.status(this);                   // v3.6: following the website's prints
        Ui.show(findViewById(R.id.feed), feed != null);
        if (feed != null) feedLine(feed);
        if (Feed.known(this) && Feed.on(this)) {
            Context app = getApplicationContext();
            new Thread(() -> {
                Feed.check(app);
                Feed.schedule(app, 0);
                runOnUiThread(() -> { if (!isFinishing()) { shown = null; show(); String s = Feed.status(app); if (s != null) feedLine(s); } });
            }, "feed").start();
        }
        int n = Checks.problems(this).size();
        Ui.show(findViewById(R.id.problems), n > 0);
        ((TextView) findViewById(R.id.problems_text)).setText(getResources().getQuantityString(R.plurals.problems, n, n));
        shown = null;
        ((CoilView) findViewById(R.id.coil)).windUp();
        tick();
    }

    @Override
    protected void onPause() {
        super.onPause();
        handler.removeCallbacksAndMessages(null);
        if (sheet != null) sheet.dismiss();
    }

    /** v3.15: the website line, amber after 35 min without a good answer, red after an hour. */
    private void feedLine(String s) {
        TextView t = findViewById(R.id.feed);
        t.setText(s);
        int level = Feed.level(this);
        t.setTextColor(getColor(level == 2 ? R.color.danger : level == 1 ? R.color.warn : R.color.soft));
        // v3.17: "No swaps coming" was wrong when the app simply could not ask (24 Dec 2026)
        ((TextView) findViewById(R.id.empty_title)).setText(level > 0 ? R.string.empty_lost_title : R.string.empty_title);
        ((TextView) findViewById(R.id.empty_text)).setText(level > 0 ? R.string.empty_lost : R.string.empty);
        t.setTypeface(null, level > 0 ? android.graphics.Typeface.BOLD : android.graphics.Typeface.NORMAL);
    }

    private void tick() {
        show();
        if (System.currentTimeMillis() / 1000 % 30 == 0) { String s = Feed.status(this); if (s != null) feedLine(s); }
        handler.removeCallbacksAndMessages(null);
        handler.postDelayed(this::tick, 1_000);
    }

    private void show() {
        AlarmBook b = Alarms.book(this);
        List<AlarmBook.Entry> coming = b.coming(), waiting = b.waiting();
        long now = System.currentTimeMillis();
        String key = b.save() + Feed.planKey(this);
        if (!key.equals(shown)) { // rebuild only on a real change, never under his finger
            shown = key;
            build(b, coming, waiting);
        }
        ViewGroup waitBox = findViewById(R.id.waiting), later = findViewById(R.id.later);
        for (int i = 0; i < waiting.size(); i++) {
            AlarmBook.Entry w = waiting.get(i);
            int line = !w.later ? R.string.waiting_for : w.isEnd() ? R.string.off_later_for : R.string.later_for;
            Ui.text(waitBox.getChildAt(i), R.id.when, getString(line, When.about(now - w.at)));
        }
        for (int i = 0; i < coming.size(); i++) {
            AlarmBook.Entry e = coming.get(i);
            Ui.text(later.getChildAt(i), R.id.when, e.ringsAgain()
                    ? getString(R.string.rings_again) + " " + When.span(e.due() - now)
                    : getString(R.string.two_parts, e.swap.layer > 0 ? e.swap.place() : When.day(this, e.at), When.left(e.at, now)));
        }
        if (!coming.isEmpty()) hero(coming.get(0), now);
    }

    private void hero(AlarmBook.Entry e, long now) {
        View hero = findViewById(R.id.hero);
        boolean rings = RingService.ringingIds().contains(e.id);
        boolean again = !rings && e.ringsAgain(); // snoozed, or nobody answered
        long target = rings ? e.at : e.due();
        Ui.text(hero, R.id.hero_label, getString(rings ? R.string.ringing_now : again ? R.string.rings_again : e.isEnd() ? R.string.next_end : R.string.next_swap));
        Ui.text(hero, R.id.hero_left, rings ? When.clock(this, e.at) : When.span(target - now));
        Ui.text(hero, R.id.hero_at, rings ? "" : When.clock(this, target));
        ((CoilView) findViewById(R.id.coil)).show(e.swap.strand(),
                Math.max(0.02f, (target - now) / 3_600_000f));
    }

    private void build(AlarmBook b, List<AlarmBook.Entry> coming, List<AlarmBook.Entry> waiting) {
        Ui.show(findViewById(R.id.empty), coming.isEmpty() && waiting.isEmpty());

        ViewGroup box = findViewById(R.id.waiting);
        box.removeAllViews();
        for (AlarmBook.Entry e : waiting) {
            View row = getLayoutInflater().inflate(R.layout.row_waiting, box, false);
            ((SpoolView) row.findViewById(R.id.pair)).pair(e.swap);
            Ui.text(row, R.id.text, what(e.swap, e.text));
            row.setOnClickListener(v -> startActivity(new Intent(this, RingActivity.class)
                    .putExtra(RingActivity.WAITING_ID, e.id).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)));
            Ui.text(row, R.id.again, getString(e.isEnd() ? R.string.done_end : R.string.again));
            row.findViewById(R.id.again).setOnClickListener(v -> { RingActivity.again(this, e.id); show(); });
            box.addView(row);
        }

        View hero = findViewById(R.id.hero);
        Ui.show(hero, !coming.isEmpty() || waiting.isEmpty());
        if (coming.isEmpty()) { // an empty spool
            for (int id : new int[] {R.id.hero_label, R.id.hero_left, R.id.hero_at}) Ui.text(hero, id, "");
            ((CoilView) findViewById(R.id.coil)).show(Swap.UNKNOWN_COLOUR, 0);
            hero.setOnClickListener(null);
            hero.setClickable(false);
        } else {
            String next = coming.get(0).id;
            hero.setOnClickListener(v -> sheet(next));
        }

        plan(coming.isEmpty() ? null : coming.get(0));

        box = findViewById(R.id.later);
        box.removeAllViews();
        for (AlarmBook.Entry e : coming) {
            View row = getLayoutInflater().inflate(R.layout.row_alarm, box, false);
            ((ThreadView) row.findViewById(R.id.thread)).swap(e.swap, e.isEnd());
            Ui.text(row, R.id.time, (e.guess ? "~" : "") + When.clock(this, e.at)); // v3.18: ~ = moves with the pause before it
            Ui.text(row, R.id.text, what(e.swap, e.text));
            row.setOnClickListener(v -> sheet(e.id));
            box.addView(row);
        }

        box = findViewById(R.id.history);
        box.removeAllViews();
        List<AlarmBook.Done> done = b.history();
        Ui.show(findViewById(R.id.history_title), !done.isEmpty());
        for (AlarmBook.Done d : done.subList(0, Math.min(HISTORY_SHOWN, done.size()))) {
            View row = getLayoutInflater().inflate(R.layout.row_done, box, false);
            ((SpoolView) row.findViewById(R.id.pair)).pair(d.swap);
            Ui.text(row, R.id.text, what(d.swap, d.text));
            Ui.text(row, R.id.when, d.waited() == 0
                    ? getString(R.string.two_parts, When.day(this, d.at), When.clock(this, d.at))
                    : getString(R.string.done_line, When.day(this, d.at), When.clock(this, d.at), When.about(d.waited())));
            box.addView(row);
        }
    }

    /**
     * v3.13 (owner 2026-12-19): under the big countdown, which piece on which printer and how far it is
     * ("Couple bust: Bride · U1 · layer 12 / 734 · 2%"), then the rest of its plan from the website, "~" where
     * the time is still a guess ("~1:37 PM  Purple to Red · layer 539", "~3:10 PM  finished").
     */
    private void plan(AlarmBook.Entry next) {
        TextView info = findViewById(R.id.hero_info);
        ViewGroup then = findViewById(R.id.then);
        then.removeAllViews();
        FeedPlan.Print p = next == null ? null : Feed.plan(this, next.group());
        Ui.show(info, p != null);
        Ui.show(then, false);
        if (p == null) return;
        String where = p.printer;
        if (p.layer > 0) {
            int pct = FeedPlan.percent(p);
            String layer = pct >= 0 ? getString(R.string.info_layers, p.layer, p.layers, pct) : getString(R.string.info_layer, p.layer);
            where = where.isEmpty() ? layer : getString(R.string.info_join, where, layer);
        }
        info.setText(where.isEmpty() ? p.name : getString(R.string.info_join, p.name, where));
        List<String> lines = new java.util.ArrayList<>();
        AlarmBook set = Alarms.book(this); // v3.18: what has its own alarm is in the list above
        for (FeedPlan.Pause a : p.pauses) {
            if (a.continued || set.get(p.id + "/" + a.n) != null || a.at < next.at - 60_000) continue;
            String t = (a.sure ? "" : "~") + When.clock(this, a.at);
            lines.add(a.layer > 0 ? getString(R.string.then_pause_layer, t, a.out, a.in, a.layer) : getString(R.string.then_pause, t, a.out, a.in));
        }
        if (p.finishAt > 0 && set.get(p.id + AlarmBook.END) == null) lines.add(getString(R.string.then_end, (p.finishSure ? "" : "~") + When.clock(this, p.finishAt)));
        if (lines.isEmpty()) return;
        Ui.show(then, true);
        TextView title = new TextView(this, null, 0, R.style.Strong);
        title.setText(R.string.then_title);
        then.addView(title);
        for (String l : lines) {
            TextView row = new TextView(this, null, 0, R.style.Soft);
            row.setText(l);
            row.setPadding(0, (int) (4 * getResources().getDisplayMetrics().density), 0, 0);
            then.addView(row);
        }
    }

    private String what(Swap s, String text) {
        if (!s.hasColours()) return text;
        return (s.job.isEmpty() ? "" : s.job + (s.job.contains(":") ? " · " : ": ")) + getString(R.string.from_to, s.from, s.to);
    }

    /** Details of one alarm: move it (and the later pauses of that print), or delete it. */
    private void sheet(String id) {
        AlarmBook.Entry e = Alarms.book(this).get(id);
        if (e == null || RingService.ringingIds().contains(id)) return;
        if (sheet != null) sheet.dismiss();
        sheet = new Dialog(this, R.style.App_Sheet);
        sheet.requestWindowFeature(Window.FEATURE_NO_TITLE);
        sheet.setContentView(R.layout.sheet);
        Window w = sheet.getWindow();
        w.setGravity(Gravity.BOTTOM);
        w.setLayout(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.WRAP_CONTENT);
        ((SpoolView) sheet.findViewById(R.id.pair)).pair(e.swap);
        fillSheet(e);
        int[] buttons = {R.id.minus5, R.id.plus5, R.id.plus15};
        long[] by = {-5 * MIN, 5 * MIN, 15 * MIN};
        for (int i = 0; i < buttons.length; i++) {
            long step = by[i];
            sheet.findViewById(buttons[i]).setOnClickListener(v -> {
                if (!Alarms.shift(this, id, step)) Toast.makeText(this, R.string.not_past, Toast.LENGTH_SHORT).show();
                else Feed.byHand(this, AlarmBook.group(id), true); // v3.6: the website's feed keeps his move
                AlarmBook.Entry moved = Alarms.book(this).get(id);
                if (moved != null) fillSheet(moved);
                show();
            });
        }
        sheet.findViewById(R.id.delete).setOnClickListener(v -> { Feed.deleted(this, id); Alarms.remove(this, id); sheet.dismiss(); show(); });
        sheet.findViewById(R.id.edit).setOnClickListener(v -> {
            startActivity(new Intent(this, AddActivity.class).putExtra(AddActivity.EDIT, id));
            sheet.dismiss();
        });
        sheet.findViewById(R.id.close).setOnClickListener(v -> sheet.dismiss());
        sheet.show();
    }

    private void fillSheet(AlarmBook.Entry e) {
        ((TextView) sheet.findViewById(R.id.time)).setText(When.clock(this, e.at));
        ((TextView) sheet.findViewById(R.id.when)).setText(
                e.ringsAgain() ? getString(R.string.rings_again) + " " + When.span(e.due() - System.currentTimeMillis())
                : getString(R.string.two_parts, When.day(this, e.at), When.left(e.at, System.currentTimeMillis())));
        ((TextView) sheet.findViewById(R.id.text)).setText(e.text);
        Ui.show(sheet.findViewById(R.id.move_note), Alarms.book(this).hasLater(e));
    }
}
