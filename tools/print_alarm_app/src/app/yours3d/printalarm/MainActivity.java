package app.yours3d.printalarm;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.TextView;
import android.widget.Toast;

import java.util.List;

/** The app screen: alarms that are set, a test button, and what the phone still has to allow. */
public class MainActivity extends Activity {
    private static final long TEST_MS = 10_000;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean asked; // the permission question was shown once; after that open the settings page
    private String shown = "";

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        setContentView(R.layout.main);
        findViewById(R.id.test).setOnClickListener(v -> test());
        asked = saved != null && saved.getBoolean("asked");
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putBoolean("asked", asked);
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
        showChecks();
        tick();
    }

    @Override
    protected void onPause() {
        super.onPause();
        handler.removeCallbacksAndMessages(null);
    }

    private void tick() {
        showAlarms();
        handler.postDelayed(this::tick, 1_000);
    }

    private void test() {
        try {
            Alarms.set(this, Alarms.TEST_ID, System.currentTimeMillis() + TEST_MS, getString(R.string.test_text));
            Toast.makeText(this, R.string.test_hint, Toast.LENGTH_LONG).show();
        } catch (SecurityException notAllowed) {
            Toast.makeText(this, R.string.p_exact_why, Toast.LENGTH_LONG).show();
        }
        showAlarms();
    }

    private void showAlarms() {
        List<AlarmBook.Entry> l = Alarms.all(this);
        ViewGroup box = findViewById(R.id.alarms);
        StringBuilder rows = new StringBuilder();
        for (AlarmBook.Entry e : l) rows.append(e.id).append(' ').append(e.at).append(' ').append(e.text).append('\n');
        if (!rows.toString().equals(shown)) { // rebuild only on a real change, never under his finger
            shown = rows.toString();
            box.removeAllViews();
            for (AlarmBook.Entry e : l) box.addView(row(e, box));
        }
        findViewById(R.id.empty).setVisibility(l.isEmpty() ? View.VISIBLE : View.GONE);
        long now = System.currentTimeMillis();
        for (int i = 0; i < l.size(); i++) {
            ((TextView) box.getChildAt(i).findViewById(R.id.when)).setText(line(l.get(i), now));
        }
    }

    private View row(AlarmBook.Entry e, ViewGroup box) {
        View row = getLayoutInflater().inflate(R.layout.row_alarm, box, false);
        ((TextView) row.findViewById(R.id.time)).setText(When.clock(this, e.at));
        ((TextView) row.findViewById(R.id.text)).setText(e.text);
        View delete = row.findViewById(R.id.delete);
        delete.setContentDescription(getString(R.string.delete_this, When.clock(this, e.at)));
        delete.setOnClickListener(v -> { Alarms.remove(this, e.id); showAlarms(); });
        return row;
    }

    private String line(AlarmBook.Entry e, long now) {
        if (RingService.ringingIds().contains(e.id)) return getString(R.string.ringing_now);
        if (e.next != e.at && e.next > 0) return getString(R.string.rings_again, When.clock(this, e.next));
        return When.day(this, e.at) + ", " + When.left(e.at, now);
    }

    private void showChecks() {
        List<Checks.Problem> problems = Checks.problems(this);
        ViewGroup box = findViewById(R.id.checks);
        box.removeAllViews();
        ((TextView) findViewById(R.id.checks_title)).setText(problems.isEmpty() ? R.string.checks_ok : R.string.checks_bad);
        for (Checks.Problem p : problems) {
            View row = getLayoutInflater().inflate(R.layout.row_check, box, false);
            ((TextView) row.findViewById(R.id.title)).setText(p.title);
            ((TextView) row.findViewById(R.id.why)).setText(p.why);
            Button fix = row.findViewById(R.id.fix);
            fix.setContentDescription(getString(R.string.allow) + ": " + getString(p.title));
            fix.setOnClickListener(v -> fix(p));
            box.addView(row);
        }
    }

    private void fix(Checks.Problem p) {
        if (p.permission != null && !asked) {
            asked = true;
            requestPermissions(new String[] {p.permission}, 1); // onResume() runs after the answer
            return;
        }
        try {
            startActivity(p.fix);
        } catch (ActivityNotFoundException | SecurityException e) {
            startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", getPackageName(), null)));
        }
    }
}
