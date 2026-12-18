package app.yours3d.printalarm;

import android.animation.ValueAnimator;
import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;
import android.text.SpannableString;
import android.text.style.RelativeSizeSpan;
import android.view.View;
import android.view.WindowManager;
import android.widget.Chronometer;
import android.widget.TextView;
import android.widget.Toast;

/**
 * The full screen over the lock screen, in the two filament colours: take out this, put in that.
 * First it rings (Stop, Later, Snooze). Stop = swapped and printing again (owner 2026-12-18), so the screen closes.
 * After Later (or when nobody answered) it counts how long the printer waits (Printing again, or Done for a finish). Stop, Later, Printing again and Done go to the website too (v3.3).
 */
public class RingActivity extends Activity {
    static final String WAITING_ID = "waiting";
    private static final int DARK_INK = 0xFF111111, LIGHT_INK = 0xFFFFFFFF;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable change = this::show;
    private String waitingId;
    private ValueAnimator demo;
    private String shownId; // v3.15: the alarm on the screen; Stop / Later / Snooze answer only this one

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        setContentView(R.layout.ring);
        Ui.edges(this, findViewById(R.id.out_panel), findViewById(R.id.controls));
        waitingId = saved != null ? saved.getString(WAITING_ID) : getIntent().getStringExtra(WAITING_ID);
        findViewById(R.id.stop).setOnClickListener(v -> stop(false));
        findViewById(R.id.ring_later).setOnClickListener(v -> stop(true));
        findViewById(R.id.snooze).setOnClickListener(v -> { waitingId = null; RingService.snooze(this, shownId); if (RingService.ringing.isEmpty()) finishAndRemoveTask(); else show(); });
        findViewById(R.id.again).setOnClickListener(v -> { again(this, waitingId); finishAndRemoveTask(); });
        findViewById(R.id.close).setOnClickListener(v -> finishAndRemoveTask());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        waitingId = intent.getStringExtra(WAITING_ID);
        show();
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putString(WAITING_ID, waitingId);
    }

    @Override
    protected void onStart() {
        super.onStart();
        RingService.screenOpen(true); // before onChange: it calls back
        RingService.onChange = change;
        show();
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (RingService.onChange == change) RingService.onChange = null;
        handler.removeCallbacksAndMessages(null);
        demo(false);
        // not when he switched the screen off: the pop-up would switch it on again at once
        if (getSystemService(PowerManager.class).isInteractive()) RingService.screenOpen(false);
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        RingService.screenOpen(false);
    }

    /** Stop: swapped, the print runs again. Later: he is out and does it when he is back. */
    private void stop(boolean later) {
        waitingId = RingService.first(shownId);
        if (later) {
            RingService.later(this, waitingId);
        } else {
            long waited = RingService.stop(this, waitingId);
            if (waited == Alarms.EARLY) Toast.makeText(this, R.string.stop_early, Toast.LENGTH_LONG).show();
            else if (waited >= 60_000) Toast.makeText(this, getString(R.string.later_moved, When.about(waited)), Toast.LENGTH_LONG).show();
        }
        show();
    }

    /** "Printing again": also used by the card on the home screen. */
    static void again(Activity a, String id) {
        AlarmBook b = Alarms.book(a);
        AlarmBook.Entry e = b.get(id);
        boolean later = e != null && b.hasLater(e);
        long waited = Alarms.resumed(a, id);
        if (later && waited > 0) Toast.makeText(a, a.getString(R.string.later_moved, When.about(waited)), Toast.LENGTH_LONG).show();
    }

    private void show() {
        handler.removeCallbacksAndMessages(null);
        if (isFinishing()) return;
        boolean rings = !RingService.ringing.isEmpty();
        AlarmBook.Entry e = rings ? RingService.ringing.get(0) : waitingId == null ? null : Alarms.book(this).get(waitingId);
        if (e == null || (!rings && !e.waiting)) { finishAndRemoveTask(); return; }
        shownId = rings ? e.id : null;
        paint(e);

        View root = findViewById(R.id.root);
        long now = System.currentTimeMillis(), late = (now - e.at) / 60_000;
        FeedPlan.Print plan = Feed.plan(this, e.group()); // v3.15: which printer, so two at once are never mixed up
        String printer = plan == null || plan.printer.isEmpty() ? "" : plan.printer + "  ·  ";
        Ui.text(root, R.id.top_line, printer + When.clock(this, now) + (e.swap.job.isEmpty() ? "" : "  ·  " + e.swap.job));
        Ui.text(root, R.id.since, late < 1 ? getString(e.isEnd() ? R.string.end_now : R.string.pause_now) : getString(e.isEnd() ? R.string.end_was : R.string.pause_was, When.clock(this, e.at), late));
        int more = RingService.ringing.size() - 1;
        Ui.text(root, R.id.more, more > 0 ? getString(R.string.more_alarms, more) : "");

        Ui.show(findViewById(R.id.ring_buttons), rings);
        Ui.show(findViewById(R.id.wait_buttons), !rings);
        if (!rings) {
            Ui.text(root, R.id.wait_label, getString(!e.later ? R.string.printer_waits : e.isEnd() ? R.string.off_later : R.string.swap_later));
            Ui.text(root, R.id.again, getString(e.isEnd() ? R.string.done_end : R.string.again));
            Chronometer c = findViewById(R.id.waited);
            c.setBase(SystemClock.elapsedRealtime() - Math.max(0, now - e.at));
            c.start();
        }
        demo(rings);
        handler.postDelayed(change, 1_000);
    }

    /** Shows the job while it rings: the old spool rolls out, the new one rolls in. */
    private void demo(boolean on) {
        if (!on || !ValueAnimator.areAnimatorsEnabled()) {
            if (demo != null) demo.cancel();
            demo = null;
            place(0, 0);
            return;
        }
        if (demo != null) return;
        demo = ValueAnimator.ofFloat(0, 1);
        demo.setDuration(5_000);
        demo.setRepeatCount(ValueAnimator.INFINITE);
        demo.setInterpolator(null);
        demo.addUpdateListener(a -> {
            float t = (float) a.getAnimatedValue();
            place(ease((t - 0.10f) / 0.22f) - ease((t - 0.86f) / 0.14f), 1 - ease((t - 0.34f) / 0.24f) + ease((t - 0.86f) / 0.14f));
        });
        demo.start();
    }

    private static float ease(float t) { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); }

    /** 0 = in its place, 1 = rolled off the screen. */
    private void place(float out, float in) {
        float way = Ui.dp(this, 170);
        for (int id : new int[] {R.id.out_spool, R.id.in_spool}) {
            float off = id == R.id.out_spool ? out : in;
            View v = findViewById(id);
            v.setTranslationX(off * way);
            v.setRotation(off * 78); // it rolls: way / radius
        }
    }

    private void paint(AlarmBook.Entry e) {
        Swap s = e.swap;
        boolean two = s.hasColours();
        Ui.show(findViewById(R.id.in_panel), two);
        Ui.show(findViewById(R.id.out_spool), two);
        Ui.text(findViewById(R.id.root), R.id.place, two ? s.place() : "");

        int out = two ? s.fromColour : getColor(e.isEnd() ? R.color.ring_end : R.color.ring_plain) & 0xFFFFFF;
        findViewById(R.id.out_panel).setBackgroundColor(0xFF000000 | out);
        for (int id : new int[] {R.id.top_line, R.id.since, R.id.more, R.id.out_name}) {
            ((TextView) findViewById(id)).setTextColor(Swap.isLight(out) ? DARK_INK : LIGHT_INK);
        }
        View name = findViewById(R.id.out_name); // no spool beside it: use the whole width
        name.setPaddingRelative(0, 0, two ? Ui.dp(this, 134) : 0, name.getPaddingBottom());
        ((TextView) name).setText(two ? named(R.string.take_out, s.from) : e.text);
        View decor = getWindow().getDecorView(); // dark or light clock in the status bar
        int flags = decor.getSystemUiVisibility(), light = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
        decor.setSystemUiVisibility(Swap.isLight(out) ? flags | light : flags & ~light);
        if (!two) return;

        findViewById(R.id.in_panel).setBackgroundColor(0xFF000000 | s.toColour);
        TextView in = findViewById(R.id.in_name);
        in.setTextColor(Swap.isLight(s.toColour) ? DARK_INK : LIGHT_INK);
        in.setText(named(R.string.put_in, s.to));
        ((SpoolView) findViewById(R.id.out_spool)).one(s.fromColour, 0.3f);
        ((SpoolView) findViewById(R.id.in_spool)).one(s.toColour, 1);
    }

    /** A small "Take out" line over the big colour name. One text, so both shrink together when the name is long. */
    private CharSequence named(int label, String name) {
        String l = getString(label);
        SpannableString t = new SpannableString(l + "\n" + name);
        t.setSpan(new RelativeSizeSpan(0.45f), 0, l.length(), 0);
        return t;
    }
}
