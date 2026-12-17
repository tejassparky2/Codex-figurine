package app.yours3d.printalarm;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ActivityNotFoundException;
import android.content.ComponentName;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import java.util.List;

/** Sound, voice, test, widget, and what the phone still has to allow. */
public class SettingsActivity extends Activity {
    private static final long TEST_MS = 10_000, LISTEN_MS = 3_000;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean asked; // the permission question was shown once; after that open the settings page
    private MediaPlayer player;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        setContentView(R.layout.settings);
        Ui.edges(this, (View) findViewById(R.id.content).getParent().getParent(), findViewById(R.id.end));
        asked = saved != null && saved.getBoolean("asked");
        findViewById(R.id.back).setOnClickListener(v -> finish());
        findViewById(R.id.test).setOnClickListener(v -> test());
        AppWidgetManager w = getSystemService(AppWidgetManager.class);
        View add = findViewById(R.id.widget);
        Ui.show(add, w != null && w.isRequestPinAppWidgetSupported());
        add.setOnClickListener(v -> w.requestPinAppWidget(new ComponentName(this, NextWidget.class), null, null));
        Switch voice = findViewById(R.id.voice);
        voice.setChecked(Ui.voice(this));
        voice.setOnCheckedChangeListener((v, on) -> Ui.save(this, Ui.sound(this), on));
        ViewGroup sounds = findViewById(R.id.sounds);
        for (int i = 0; i < Ui.SOUNDS.length; i++) {
            int n = i;
            TextView t = (TextView) sounds.getChildAt(i);
            t.setText(Ui.SOUND_NAMES[i]);
            t.setOnClickListener(v -> { Ui.save(this, n, Ui.voice(this)); showSounds(n); listen(n); });
        }
        showSounds(Ui.sound(this));
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putBoolean("asked", asked);
    }

    @Override
    protected void onResume() { super.onResume(); showChecks(); }

    @Override
    protected void onPause() { super.onPause(); quiet(); }

    private void showSounds(int chosen) {
        ViewGroup sounds = findViewById(R.id.sounds);
        for (int i = 0; i < sounds.getChildCount(); i++) sounds.getChildAt(i).setSelected(i == chosen);
    }

    private void listen(int n) {
        quiet();
        AudioAttributes a = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build();
        player = MediaPlayer.create(this, Ui.SOUNDS[n], a, 0);
        if (player == null) return;
        player.setLooping(true);
        player.start();
        handler.postDelayed(this::quiet, LISTEN_MS);
    }

    private void quiet() {
        handler.removeCallbacksAndMessages(null);
        if (player != null) { player.release(); player = null; }
    }

    private void test() {
        quiet();
        String text = getString(R.string.test_text);
        try {
            long now = System.currentTimeMillis();
            Alarms.set(this, new AlarmBook.Entry(Alarms.TEST_ID, now + TEST_MS, text, Swap.fromText(text), now));
            Toast.makeText(this, R.string.test_hint, Toast.LENGTH_LONG).show();
        } catch (SecurityException notAllowed) {
            Toast.makeText(this, R.string.p_exact_why, Toast.LENGTH_LONG).show();
        }
    }

    private void showChecks() {
        List<Checks.Problem> problems = Checks.problems(this);
        ViewGroup box = findViewById(R.id.checks);
        box.removeAllViews();
        ((TextView) findViewById(R.id.checks_title)).setText(problems.isEmpty() ? R.string.checks_ok : R.string.checks_bad);
        for (Checks.Problem p : problems) {
            View row = getLayoutInflater().inflate(R.layout.row_check, box, false);
            Ui.text(row, R.id.title, getString(p.title));
            Ui.text(row, R.id.why, getString(p.why));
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
