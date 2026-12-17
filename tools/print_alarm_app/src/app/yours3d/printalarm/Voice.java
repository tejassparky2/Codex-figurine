package app.yours3d.printalarm;

import android.content.Context;
import android.media.AudioAttributes;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;

import java.util.Locale;

/** The phone's own speech engine. If it is missing or not ready, the alarm simply rings without words. */
final class Voice {
    private final Handler main = new Handler(Looper.getMainLooper());
    private final Runnable onChange;
    private TextToSpeech tts;
    private boolean ready, speaking;

    Voice(Context c, AudioAttributes sound, Runnable onChange) {
        this.onChange = onChange;
        tts = new TextToSpeech(c.getApplicationContext(), status -> main.post(() -> {
            if (tts == null || status != TextToSpeech.SUCCESS) return;
            tts.setAudioAttributes(sound);
            int ok = tts.setLanguage(new Locale("en", "IN"));
            if (ok == TextToSpeech.LANG_MISSING_DATA || ok == TextToSpeech.LANG_NOT_SUPPORTED) tts.setLanguage(Locale.ENGLISH);
            tts.setSpeechRate(0.9f);
            tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override public void onStart(String id) { set(true); }
                @Override public void onDone(String id) { set(false); }
                @Override public void onError(String id) { set(false); }
            });
            ready = true;
        }));
    }

    private void set(boolean on) {
        main.post(() -> { speaking = on; if (tts != null) onChange.run(); });
    }

    boolean speaking() { return speaking; }

    void say(String text) {
        if (ready) tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "swap");
    }

    void close() {
        TextToSpeech t = tts;
        tts = null;
        ready = false;
        if (t != null) { t.stop(); t.shutdown(); }
    }
}
