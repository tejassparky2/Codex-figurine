package app.yours3d.printalarm;

import android.app.Notification;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.media.RingtoneManager;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.VibrationEffect;
import android.os.Vibrator;

import java.util.ArrayList;
import java.util.List;

/**
 * Makes the noise: alarm sound, vibration, and the notification that opens the full screen.
 * Everything here runs on the main thread.
 */
public class RingService extends Service {
    static final String RING = "ring";
    static final String STOP = "stop";
    static final String SNOOZE = "snooze";
    private static final AudioAttributes ALARM_SOUND = new AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_ALARM)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build();
    private static final double LOUD = 0.8; // of the phone's full alarm volume

    /** What rings now; empty when quiet. */
    static final List<AlarmBook.Entry> ringing = new ArrayList<>();
    static Runnable onChange; // the ring screen listens here
    private static RingService live;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private MediaPlayer player;
    private PowerManager.WakeLock awake;
    private AudioFocusRequest focus;
    private int volumeBefore = -1;
    private int volumeSet;
    private int lastStart;

    static List<String> ringingIds() {
        List<String> ids = new ArrayList<>();
        for (AlarmBook.Entry e : ringing) ids.add(e.id);
        return ids;
    }

    static void stopAll(Context c) {
        for (String id : ringingIds()) Alarms.remove(c, id); // remove() also calls drop()
    }

    static void snoozeAll(Context c) {
        for (String id : ringingIds()) { Alarms.snooze(c, id); drop(id); }
    }

    /** This alarm was stopped, snoozed, moved or removed. */
    static void drop(String id) {
        if (!ringing.removeIf(e -> e.id.equals(id)) || live == null) return;
        if (ringing.isEmpty()) live.finish();
        else live.show();
    }

    @Override
    public void onCreate() { live = this; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        lastStart = startId;
        String action = intent == null ? null : intent.getAction();
        if (RING.equals(action)) {
            AlarmBook.Entry e = Alarms.get(this, intent.getStringExtra("id"));
            if (e != null) {
                ringing.removeIf(old -> old.id.equals(e.id));
                ringing.add(e);
            }
            show(); // Android needs startForeground() even when there is nothing left to ring
            if (!ringing.isEmpty()) startNoise();
        } else if (STOP.equals(action)) {
            stopAll(this);
        } else if (SNOOZE.equals(action)) {
            snoozeAll(this);
        }
        if (ringing.isEmpty()) finish();
        return START_NOT_STICKY; // if Android kills us, the next ring is already booked
    }

    private void show() {
        Notification n = Notes.ringing(this, ringing);
        try {
            startForeground(Notes.RING_NOTE, n);
        } catch (RuntimeException refused) {
            Notes.manager(this).notify(Notes.RING_NOTE, n);
        }
        changed();
    }

    private void startNoise() {
        handler.removeCallbacksAndMessages(null);
        handler.postDelayed(this::nobodyAnswered, AlarmBook.RING_MS);
        if (awake == null) {
            awake = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "printalarm:ring");
            awake.setReferenceCounted(false);
        }
        awake.acquire(AlarmBook.RING_MS + 30_000);

        if (player == null) { // else a second alarm joined the first
            AudioManager audio = getSystemService(AudioManager.class);
            raiseVolume(audio);
            focus = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT).setAudioAttributes(ALARM_SOUND).build();
            audio.requestAudioFocus(focus); // pauses music; we ring even if it is refused
            player = MediaPlayer.create(this, R.raw.alarm, ALARM_SOUND, audio.generateAudioSessionId());
            if (player == null) {
                player = MediaPlayer.create(this, RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM), null,
                        ALARM_SOUND, audio.generateAudioSessionId());
            }
            if (player != null) {
                player.setLooping(true);
                player.start();
            }
            Vibrator v = getSystemService(Vibrator.class);
            if (v != null && v.hasVibrator()) {
                v.vibrate(VibrationEffect.createWaveform(new long[] {0, 700, 500}, 0), ALARM_SOUND);
            }
        }
        softerInCall();
    }

    private void raiseVolume(AudioManager audio) {
        try {
            int now = audio.getStreamVolume(AudioManager.STREAM_ALARM);
            int loud = (int) Math.ceil(audio.getStreamMaxVolume(AudioManager.STREAM_ALARM) * LOUD);
            if (now >= loud) return;
            audio.setStreamVolume(AudioManager.STREAM_ALARM, loud, 0);
            volumeBefore = now;
            volumeSet = loud;
        } catch (SecurityException doNotDisturb) {
            // "total silence" is on; the app screen warns about it
        }
    }

    /** Not at full volume into the ear during a phone call. */
    private void softerInCall() {
        if (player == null) return;
        int mode = getSystemService(AudioManager.class).getMode();
        float v = mode == AudioManager.MODE_IN_CALL || mode == AudioManager.MODE_IN_COMMUNICATION ? 0.1f : 1f;
        player.setVolume(v, v);
        handler.postDelayed(this::softerInCall, 2_000);
    }

    private void nobodyAnswered() {
        for (String id : ringingIds()) {
            AlarmBook.Entry missed = Alarms.ringEnded(this, id);
            if (missed != null) Notes.missed(this, missed);
        }
        finish();
    }

    private void finish() {
        ringing.clear();
        quiet();
        stopForeground(STOP_FOREGROUND_REMOVE);
        Notes.manager(this).cancel(Notes.RING_NOTE);
        stopSelf(lastStart); // not stopSelf(): a new alarm may already be on its way in
        changed();
    }

    private void quiet() {
        handler.removeCallbacksAndMessages(null);
        if (player != null) { player.release(); player = null; }
        Vibrator v = getSystemService(Vibrator.class);
        if (v != null) v.cancel();
        AudioManager audio = getSystemService(AudioManager.class);
        if (focus != null) { audio.abandonAudioFocusRequest(focus); focus = null; }
        if (volumeBefore >= 0) {
            try {
                // put his volume back, unless he changed it while it rang
                if (audio.getStreamVolume(AudioManager.STREAM_ALARM) == volumeSet) {
                    audio.setStreamVolume(AudioManager.STREAM_ALARM, volumeBefore, 0);
                }
            } catch (SecurityException doNotDisturb) { /* leave it */ }
            volumeBefore = -1;
        }
        if (awake != null && awake.isHeld()) awake.release();
    }

    private static void changed() { if (onChange != null) onChange.run(); }

    @Override
    public void onDestroy() {
        quiet();
        ringing.clear();
        live = null;
        changed();
    }

    @Override
    public IBinder onBind(Intent intent) { return null; }
}
