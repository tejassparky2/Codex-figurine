package app.yours3d.printalarm;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.WindowManager;
import android.widget.TextView;

/** The full screen over the lock screen: what to do now, Stop, Snooze. */
public class RingActivity extends Activity {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable change = this::show;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        setContentView(R.layout.ring);
        findViewById(R.id.stop).setOnClickListener(v -> { RingService.stopAll(this); finishAndRemoveTask(); });
        findViewById(R.id.snooze).setOnClickListener(v -> { RingService.snoozeAll(this); finishAndRemoveTask(); });
    }

    @Override
    protected void onStart() {
        super.onStart();
        RingService.onChange = change;
        show();
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (RingService.onChange == change) RingService.onChange = null;
        handler.removeCallbacksAndMessages(null);
    }

    private void show() {
        handler.removeCallbacksAndMessages(null);
        if (RingService.ringing.isEmpty()) { finishAndRemoveTask(); return; }
        long now = System.currentTimeMillis();
        long at = RingService.ringing.get(0).at;
        long late = (now - at) / 60_000;
        ((TextView) findViewById(R.id.clock)).setText(When.clock(this, now));
        ((TextView) findViewById(R.id.text)).setText(Notes.texts(RingService.ringing));
        ((TextView) findViewById(R.id.since)).setText(late < 1 ? getString(R.string.pause_now)
                : getString(R.string.pause_was, When.clock(this, at), late));
        handler.postDelayed(change, 5_000);
    }
}
