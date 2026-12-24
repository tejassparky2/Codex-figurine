package app.yours3d.printalarm;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.os.PowerManager;
import android.os.VibrationEffect;
import android.os.Vibrator;

/**
 * v3.18 (owner 2026-12-24: "Dnd should be bypassed" by this app): the way through Do not disturb. Total silence, or a
 * sleep mode without alarms, mutes everything played as an alarm, and Android gives an app on the work side no right
 * to change Do not disturb. What Android never mutes is the sound of a call (AudioAttributes.SUPPRESSIBLE_NEVER): then
 * the same alarm also plays as call sound, on the loudspeaker. Never during a real call.
 */
final class Through {
    private static final AudioAttributes CALL_SOUND = new AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_VOICE_COMMUNICATION)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build();
    private static final AudioAttributes FELT = new AudioAttributes.Builder() // vibration Do not disturb does not stop
            .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY).build();

    private final Context c;
    private final AudioManager audio;
    private MediaPlayer player;
    private int before = -1, set;

    Through(Context c) {
        this.c = c;
        audio = c.getSystemService(AudioManager.class);
    }

    /** An alarm sound cannot be heard now: blocked by Do not disturb, or the alarm volume is muted or 0. */
    static boolean needed(Context c) {
        AudioManager a = c.getSystemService(AudioManager.class);
        int mode = a.getMode();
        if (mode == AudioManager.MODE_IN_CALL || mode == AudioManager.MODE_IN_COMMUNICATION) return false;
        return Checks.muted(c) || a.isStreamMute(AudioManager.STREAM_ALARM) || a.getStreamVolume(AudioManager.STREAM_ALARM) == 0;
    }

    boolean on() { return player != null; }

    /** Starts it. False when the phone gives no player. */
    boolean start(int sound, boolean loop, Runnable done) {
        if (player != null) return true;
        MediaPlayer p = Ui.player(c, sound, CALL_SOUND, audio.generateAudioSessionId());
        if (p == null) p = Ui.player(c, 0, CALL_SOUND, audio.generateAudioSessionId());
        if (p == null) return false;
        for (AudioDeviceInfo d : audio.getDevices(AudioManager.GET_DEVICES_OUTPUTS)) {
            if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER) { p.setPreferredDevice(d); break; } // not the earpiece
        }
        try {
            int max = audio.getStreamMaxVolume(AudioManager.STREAM_VOICE_CALL), now = audio.getStreamVolume(AudioManager.STREAM_VOICE_CALL);
            if (now < max) {
                audio.setStreamVolume(AudioManager.STREAM_VOICE_CALL, max, 0);
                before = now;
                set = max;
            }
        } catch (SecurityException keepsItsVolume) { /* it rings as loud as his calls are */ }
        p.setLooping(loop);
        p.setOnErrorListener((x, what, extra) -> { stop(); return true; }); // looked at again within a second
        if (done != null) p.setOnCompletionListener(x -> { stop(); done.run(); });
        player = p;
        p.start();
        Vibrator v = c.getSystemService(Vibrator.class);
        if (v != null && v.hasVibrator()) v.vibrate(VibrationEffect.createWaveform(new long[] {0, 700, 500}, loop ? 0 : -1), FELT);
        return true;
    }

    void stop() {
        if (player != null) { player.release(); player = null; }
        if (before >= 0) {
            try { // his call volume back, unless he changed it meanwhile
                if (audio.getStreamVolume(AudioManager.STREAM_VOICE_CALL) == set) audio.setStreamVolume(AudioManager.STREAM_VOICE_CALL, before, 0);
            } catch (SecurityException keepsItsVolume) { /* leave it */ }
            before = -1;
        }
    }

    /** "Volume 5 of 5", for the diary. */
    String volume() {
        return audio.getStreamVolume(AudioManager.STREAM_VOICE_CALL) + " of " + audio.getStreamMaxVolume(AudioManager.STREAM_VOICE_CALL);
    }

    /** Once, for a warning whose own sound is blocked. On the main thread. */
    static void once(Context context) {
        Context c = context.getApplicationContext();
        if (!needed(c)) return;
        PowerManager.WakeLock awake = c.getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "printalarm:warning");
        awake.acquire(8_000);
        Runnable end = () -> { if (awake.isHeld()) awake.release(); };
        if (!new Through(c).start(0, false, end)) end.run();
    }
}
