package app.yours3d.printalarm;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.widget.TextView;

/** Opened by a tap on the website. Sets or removes the alarm, says so, and goes back to the browser. */
public class LinkActivity extends Activity {
    private static final long SHOW_MS = 4_000;
    private final Handler handler = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        setContentView(R.layout.link);
        findViewById(R.id.ok).setOnClickListener(v -> finishAndRemoveTask());
        findViewById(R.id.fix).setOnClickListener(v -> {
            startActivity(new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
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
            if (link.cancel) {
                AlarmBook.Entry old = Alarms.remove(this, link.id);
                if (old == null) say(getString(R.string.nothing_to_remove), "", false, true);
                else say(getString(R.string.alarm_removed), When.clock(this, old.at) + ": " + old.text, false, true);
                return;
            }
            if (Alarms.isFull(this, link.id)) throw new LinkParser.BadLink(getString(R.string.too_many));
            AlarmBook.Entry old = Alarms.set(this, link.id, link.at, link.text);
            boolean moved = old != null && old.at != link.at;
            String title = getString(moved ? R.string.alarm_moved : R.string.alarm_set, When.clock(this, link.at));
            String body = link.text + "\n" + When.day(this, link.at) + ", " + When.left(link.at, now)
                    + (moved ? "\n" + getString(R.string.was, When.clock(this, old.at)) : "");
            boolean ready = Checks.problems(this).isEmpty();
            say(title, ready ? body : body + "\n\n" + getString(R.string.not_ready), !ready, ready);
        } catch (LinkParser.BadLink bad) {
            say(getString(R.string.not_set), bad.getMessage(), false, false);
        } catch (SecurityException notAllowed) { // Android 12: "Alarms & reminders" switched off
            say(getString(R.string.not_set), getString(R.string.p_exact_why), true, false);
        }
    }

    private void say(String title, String body, boolean offerFix, boolean closeSoon) {
        handler.removeCallbacksAndMessages(null);
        ((TextView) findViewById(R.id.title)).setText(title);
        ((TextView) findViewById(R.id.body)).setText(body);
        findViewById(R.id.fix).setVisibility(offerFix ? View.VISIBLE : View.GONE);
        if (closeSoon) handler.postDelayed(this::finishAndRemoveTask, SHOW_MS);
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        super.onDestroy();
    }
}
