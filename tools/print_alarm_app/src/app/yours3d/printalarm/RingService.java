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
import android.os.SystemClock;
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
    static final String LATER = "later";
    private static final AudioAttributes ALARM_SOUND = new AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_ALARM)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build();
    private static final double LOUD = 0.8; // of the phone's full alarm volume

    private static final long FIRST_TALK_MS = 4_000, TALK_EVERY_MS = 15_000;
    private static final Object TALK = new Object(), VOLUME = new Object(); // names for the timers

    /** What rings now; empty when quiet. */
    static final List<AlarmBook.Entry> ringing = new ArrayList<>();
    static Runnable onChange; // the ring screen listens here
    private static RingService live;
    private static boolean screenOpen;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private MediaPlayer player;
    private Through through; // v3.18: rings through Do not disturb
    private Voice voice;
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

    /**
     * v3.15 (review 2026-12-19): Stop, Later and Snooze answer ONE alarm, the one on the screen (the first that
     * rang), so a Stop for the U1 never marks the A1's swap done. The next one then shows. id null = the first.
     */
    static String first(String id) {
        if (id != null && ringingIds().contains(id)) return id;
        return ringing.isEmpty() ? null : ringing.get(0).id;
    }

    /** Stop: swapped and printing again. Returns the wait by which later pauses moved, or Alarms.EARLY. */
    static long stop(Context c, String id) {
        id = first(id);
        return id == null ? 0 : Alarms.stop(c, id); // stop() also calls drop()
    }

    static void later(Context c, String id) {
        id = first(id);
        if (id != null) Alarms.later(c, id); // later() also calls drop()
    }

    static void snooze(Context c, String id) {
        id = first(id);
        if (id != null) { Alarms.snooze(c, id); drop(id); }
    }

    /** This alarm was stopped, snoozed, moved or removed. */
    static void drop(String id) {
        if (!ringing.removeIf(e -> e.id.equals(id)) || live == null) return;
        if (ringing.isEmpty()) live.finish();
        else live.show();
    }

    /** The ring screen is in front: no pop-up over it. He left it while it rings: the pop-up comes back. */
    static void screenOpen(boolean open) {
        if (screenOpen == open) return;
        screenOpen = open;
        if (live != null && !ringing.isEmpty()) live.show();
    }

    @Override
    public void onCreate() { live = this; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        lastStart = startId;
        String action = intent == null ? null : intent.getAction();
        if (RING.equals(action)) {
            String rid = intent.getStringExtra("id");
            if (rid != null) Notes.soonGone(this, rid);      // the heads-up is done once it rings
            AlarmBook.Entry e = Alarms.book(this).get(intent.getStringExtra("id"));
            if (e != null && !e.waiting) {
                ringing.removeIf(old -> old.id.equals(e.id));
                ringing.add(e);
            }
            show(); // Android needs startForeground() even when there is nothing left to ring
            if (!ringing.isEmpty()) startNoise();
        } else if (STOP.equals(action)) {
            stop(this, intent.getStringExtra("id"));
        } else if (LATER.equals(action)) {
            later(this, intent.getStringExtra("id"));
        } else if (SNOOZE.equals(action)) {
            snooze(this, intent.getStringExtra("id"));
        }
        if (ringing.isEmpty()) finish();
        return START_NOT_STICKY; // if Android kills us, the next ring is already booked
    }

    private void show() {
        Notification n = Notes.ringing(this, ringing, screenOpen);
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
            player = Ui.player(this, Ui.sound(this), ALARM_SOUND, audio.generateAudioSessionId());
            if (player == null) {
                player = MediaPlayer.create(this, RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM), null,
                        ALARM_SOUND, audio.generateAudioSessionId());
            }
            if (player != null) {
                player.setOnErrorListener((p, what, extra) -> { beacon(); return true; });
                player.setLooping(true);
                player.start();
            }
            Vibrator v = getSystemService(Vibrator.class);
            if (v != null && v.hasVibrator()) {
                v.vibrate(VibrationEffect.createWaveform(new long[] {0, 700, 500}, 0), ALARM_SOUND);
            }
        }
        AudioManager am = getSystemService(AudioManager.class); // v3.17: so he can see later whether it could be heard
        Diary.add(this, "Ringing: " + ringing.get(ringing.size() - 1).text + " Alarm volume " + am.getStreamVolume(AudioManager.STREAM_ALARM) + " of "
                + am.getStreamMaxVolume(AudioManager.STREAM_ALARM) + (player == null ? ", NO SOUND" : "")
                + (Checks.muted(this) ? ". Do not disturb blocks alarm sounds" : ""));
        volume();
        if (voice == null && Ui.voice(this)) voice = new Voice(this, ALARM_SOUND, this::volume);
        handler.removeCallbacksAndMessages(TALK);
        handler.postAtTime(this::talk, TALK, SystemClock.uptimeMillis() + FIRST_TALK_MS);
    }

    /** His own sound broke off while it rang. */
    private void beacon() {
        if (player == null || ringing.isEmpty()) return;
        player.release();
        player = Ui.player(this, 0, ALARM_SOUND, 0);
        if (player == null) return;
        player.setLooping(true);
        player.start();
        volume();
    }

    /** Says what to do, so he knows it from across the room. The alarm sound goes down meanwhile. */
    private void talk() {
        if (voice == null || ringing.isEmpty()) return;
        Swap s = ringing.get(0).swap;
        // through Do not disturb: no voice, it would be muted and only turn the ring down
        if (!inCall() && (through == null || !through.on())) voice.say(s.hasColours() ? s.spoken() : ringing.get(0).text);
        handler.postAtTime(this::talk, TALK, SystemClock.uptimeMillis() + TALK_EVERY_MS);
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
            // "total silence" is on: Through rings it anyway
        }
    }

    /** Quiet in a phone call (it is at his ear) and while the voice speaks. */
    private void volume() {
        if (player == null) return;
        through();
        float v = inCall() ? 0.1f : voice != null && voice.speaking() ? 0.12f : 1f;
        player.setVolume(v, v);
        handler.removeCallbacksAndMessages(VOLUME);
        handler.postAtTime(this::volume, VOLUME, SystemClock.uptimeMillis() + 1_000);
    }

    /** v3.18: looked at every second, so it also helps when Do not disturb starts while it rings. */
    private void through() {
        boolean need = Through.needed(this);
        if (through == null) through = new Through(this);
        if (need && !through.on()) {
            boolean ok = through.start(Ui.sound(this), true, null);
            Diary.add(this, ok ? "Rings through Do not disturb as call sound, volume " + through.volume() : "NO SOUND: Android gave no way through Do not disturb");
        } else if (!need && through.on()) through.stop();
    }

    private boolean inCall() {
        int mode = getSystemService(AudioManager.class).getMode();
        return mode == AudioManager.MODE_IN_CALL || mode == AudioManager.MODE_IN_COMMUNICATION;
    }

    private void nobodyAnswered() {
        Diary.add(this, "Rang 5 minutes, nobody answered");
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
        if (voice != null) { voice.close(); voice = null; }
        if (player != null) { player.release(); player = null; }
        if (through != null) through.stop();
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
