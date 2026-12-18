package app.yours3d.printalarm;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;

import java.util.List;

/** Opened by a tap on the website. Sets or removes alarms, says so, and goes back to the browser. */
public class LinkActivity extends Activity {
    private static final long SHOW_MS = 4_000;
    private final Handler handler = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        setContentView(R.layout.link);
        getWindow().setGravity(Gravity.BOTTOM);
        getWindow().setLayout(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.WRAP_CONTENT);
        findViewById(R.id.ok).setOnClickListener(v -> finishAndRemoveTask());
        findViewById(R.id.fix).setOnClickListener(v -> {
            startActivity(new Intent(this, SettingsActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            finishAndRemoveTask();
        });
        if (saved == null) handle(getIntent());
        else finishAndRemoveTask(); // do not set it twice when Android rebuilds the screen
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        handle(intent);
    }

    private void handle(Intent intent) {
        try {
            long now = System.currentTimeMillis();
            LinkParser.Link link = LinkParser.parse(intent.getDataString(), now);
            if (link.kind == LinkParser.Kind.CANCEL) {
                List<AlarmBook.Entry> gone = Alarms.cancel(this, link.id);
                if (gone.isEmpty()) say(null, getString(R.string.nothing_to_remove), "", false, true);
                else say(null, getResources().getQuantityString(R.plurals.alarms_removed, gone.size(), gone.size()), list(gone), false, true);
                return;
            }
            if (!Alarms.hasRoom(this, link.alarms)) throw new LinkParser.BadLink(getString(R.string.too_many));
            if (link.report != null) Reports.remember(this, link.print(), link.report); // v3.3: his taps go back to the website
            if (link.live != null) Feed.remember(this, link.report.site, link.live);    // v3.6: alarms follow the printer by themselves
            Feed.byHand(this, link.print(), false);                                     // the website's values are back
            AlarmBook.Entry first = link.alarms.get(0);
            String title, body;
            if (link.kind == LinkParser.Kind.PLAN) {
                Alarms.plan(this, link.id, link.alarms);
                title = getResources().getQuantityString(R.plurals.alarms_set, link.alarms.size(), link.alarms.size());
                body = list(link.alarms);
            } else {
                AlarmBook.Entry old = Alarms.set(this, first);
                boolean moved = old != null && old.at != first.at;
                title = getString(moved ? R.string.alarm_moved : R.string.alarm_set, When.clock(this, first.at));
                body = first.text + "\n" + When.day(this, first.at) + ", " + When.left(first.at, now)
                        + (moved ? "\n" + getString(R.string.was, When.clock(this, old.at)) : "");
            }
            boolean ready = Checks.problems(this).isEmpty();
            say(first.swap, title, ready ? body : body + "\n\n" + getString(R.string.not_ready), !ready, ready);
        } catch (LinkParser.BadLink bad) {
            say(null, getString(R.string.not_set), bad.getMessage(), false, false);
        } catch (SecurityException notAllowed) { // Android 12: "Alarms & reminders" switched off
            say(null, getString(R.string.not_set), getString(R.string.p_exact_why), true, false);
        }
    }

    private String list(List<AlarmBook.Entry> l) {
        StringBuilder b = new StringBuilder();
        for (AlarmBook.Entry e : l) {
            b.append(b.length() == 0 ? "" : "\n").append(When.clock(this, e.at)).append("   ")
                    .append(e.swap.hasColours() ? getString(R.string.from_to, e.swap.from, e.swap.to) : e.text);
        }
        return b.toString();
    }

    private void say(Swap swap, String title, String body, boolean offerFix, boolean closeSoon) {
        handler.removeCallbacksAndMessages(null);
        View root = findViewById(R.id.root);
        SpoolView pair = findViewById(R.id.pair);
        Ui.show(pair, swap != null && swap.hasColours());
        if (swap != null) pair.pair(swap);
        Ui.text(root, R.id.title, title);
        Ui.text(root, R.id.body, body);
        Ui.show(findViewById(R.id.fix), offerFix);
        if (closeSoon) handler.postDelayed(this::finishAndRemoveTask, SHOW_MS);
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        super.onDestroy();
    }
}
