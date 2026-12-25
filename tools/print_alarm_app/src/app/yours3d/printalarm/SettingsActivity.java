package app.yours3d.printalarm;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ActivityNotFoundException;
import android.content.ComponentName;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.DocumentsContract;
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
    private static final long TEST_MS = 10_000, LISTEN_MS = 3_000, LISTEN_OWN_MS = 10_000;
    private static final int PICK_FILE = 1, PICK_RINGTONE = 2;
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
        Switch follow = findViewById(R.id.follow);   // v3.6: alarms follow the website's live print feed
        follow.setChecked(Feed.on(this));
        follow.setEnabled(Feed.known(this));
        follow.setOnCheckedChangeListener((v, on) -> { Feed.setOn(this, on); findViewById(R.id.slow).setEnabled(on && Feed.known(this)); });
        Switch slow = findViewById(R.id.slow);
        slow.setChecked(Feed.slow(this));
        slow.setEnabled(Feed.known(this) && Feed.on(this));
        slow.setOnCheckedChangeListener((v, on) -> Feed.setSlow(this, on));
        ((TextView) findViewById(R.id.follow_about)).setText(Feed.known(this) ? R.string.follow_about : R.string.follow_unknown);
        Switch voice = findViewById(R.id.voice);
        voice.setChecked(Ui.voice(this));
        voice.setOnCheckedChangeListener((v, on) -> Ui.save(this, Ui.sound(this), on));
        ViewGroup sounds = findViewById(R.id.sounds);
        for (int i = 0; i < Ui.SOUNDS.length; i++) {
            int n = i;
            TextView t = (TextView) sounds.getChildAt(i);
            t.setText(Ui.SOUND_NAMES[i]);
            t.setOnClickListener(v -> choose(n));
        }
        findViewById(R.id.own).setOnClickListener(v -> choose(Ui.OWN));
        findViewById(R.id.own_file).setOnClickListener(v -> pick(PICK_FILE, new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE).setType("audio/*")
                .putExtra(DocumentsContract.EXTRA_INITIAL_URI, // opens at "Audio", not at an empty "Recent"
                        DocumentsContract.buildRootUri("com.android.providers.media.documents", "audio_root"))));
        findViewById(R.id.own_ringtone).setOnClickListener(v -> pick(PICK_RINGTONE, new Intent(RingtoneManager.ACTION_RINGTONE_PICKER)
                .putExtra(RingtoneManager.EXTRA_RINGTONE_TYPE, RingtoneManager.TYPE_ALARM | RingtoneManager.TYPE_RINGTONE)
                .putExtra(RingtoneManager.EXTRA_RINGTONE_SHOW_DEFAULT, false)
                .putExtra(RingtoneManager.EXTRA_RINGTONE_SHOW_SILENT, false)));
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
        TextView own = findViewById(R.id.own);
        Ui.show(own, OwnSound.exists(this));
        own.setText(OwnSound.name(this));
        own.setSelected(chosen == Ui.OWN);
    }

    private void choose(int n) {
        Ui.save(this, n, Ui.voice(this));
        showSounds(n);
        listen(n);
    }

    private void pick(int what, Intent picker) {
        try {
            startActivityForResult(picker, what);
        } catch (ActivityNotFoundException | SecurityException none) {
            Toast.makeText(this, R.string.own_bad, Toast.LENGTH_LONG).show();
        }
    }

    @Override
    protected void onActivityResult(int what, int result, Intent data) {
        if (result != RESULT_OK || data == null) return;
        Uri from = what == PICK_FILE ? data.getData() : data.getParcelableExtra(RingtoneManager.EXTRA_RINGTONE_PICKED_URI);
        if (from == null) return;
        new Thread(() -> {
            boolean good = OwnSound.take(getApplicationContext(), from);
            runOnUiThread(() -> {
                if (isDestroyed()) return;
                showSounds(Ui.sound(this));
                if (good && hasWindowFocus()) listen(Ui.OWN);
                if (!good) Toast.makeText(this, R.string.own_bad, Toast.LENGTH_LONG).show();
            });
        }).start();
    }

    private void listen(int n) {
        quiet();
        AudioAttributes a = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build();
        player = Ui.player(this, n, a, 0);
        if (player == null) return;
        player.setLooping(true);
        player.start();
        handler.postDelayed(this::quiet, n == Ui.OWN ? LISTEN_OWN_MS : LISTEN_MS);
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
        boolean hears = PrinterNews.allowed(this);        // v3.21
        ((TextView) findViewById(R.id.news_about)).setText(hears ? R.string.news_on : R.string.news_off);
        Button news = findViewById(R.id.news);
        news.setText(hears ? R.string.news_change : R.string.news_open);
        news.setOnClickListener(v -> {
            try {
                startActivity(PrinterNews.page(this));
            } catch (ActivityNotFoundException | SecurityException e) {
                startActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS));
            }
        });
        String diary = Diary.text(this);                  // v3.17
        Ui.show(findViewById(R.id.diary_card), !diary.isEmpty());
        ((TextView) findViewById(R.id.diary)).setText(diary);
        List<Checks.Problem> problems = Checks.problems(this);
        ViewGroup box = findViewById(R.id.checks);
        box.removeAllViews();
        ((TextView) findViewById(R.id.checks_title)).setText(problems.isEmpty() ? R.string.checks_ok : R.string.checks_bad);
        for (Checks.Problem p : problems) {
            View row = getLayoutInflater().inflate(R.layout.row_check, box, false);
            Ui.text(row, R.id.title, getString(p.title));
            Ui.text(row, R.id.why, p.why);
            Button fix = row.findViewById(R.id.fix);
            if (p.title == R.string.p_two || p.title == R.string.p_held) fix.setText(R.string.open_app_info); // v3.15: not a permission
            fix.setContentDescription(fix.getText() + ": " + getString(p.title));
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
        Checks.seen(this, p);
        try {
            startActivity(p.fix);
        } catch (ActivityNotFoundException | SecurityException e) {
            startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", getPackageName(), null)));
        }
    }
}
