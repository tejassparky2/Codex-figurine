package app.yours3d.printalarm;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

import java.io.IOException;

/** Small helpers for all screens, and the two choices he can make (sound, voice). */
final class Ui {
    static final int[] SOUNDS = {R.raw.beacon, R.raw.bells, R.raw.siren};
    static final int[] SOUND_NAMES = {R.string.sound_beacon, R.string.sound_bells, R.string.sound_siren};

    static final int OWN = SOUNDS.length; // the sound he picked himself

    private Ui() {}

    static int sound(Context c) {
        int n = Alarms.prefs(c).getInt("sound", 0);
        return n < OWN || (n == OWN && OwnSound.exists(c)) ? n : 0;
    }

    /** The chosen sound, ready to start. Never silent because of a bad file: then it is the beacon. */
    static MediaPlayer player(Context c, int n, AudioAttributes a, int session) {
        if (n == OWN) {
            try {
                return OwnSound.player(c, a, session);
            } catch (IOException | RuntimeException damaged) {
                n = 0;
            }
        }
        return MediaPlayer.create(c, SOUNDS[n], a, session);
    }

    static boolean voice(Context c) { return Alarms.prefs(c).getBoolean("voice", true); }

    static void save(Context c, int sound, boolean voice) {
        SharedPreferences.Editor e = Alarms.prefs(c).edit();
        e.putInt("sound", sound).putBoolean("voice", voice).apply();
    }

    static int dp(Context c, float v) { return Math.round(v * c.getResources().getDisplayMetrics().density); }

    static void text(View root, int id, CharSequence s) {
        TextView v = root.findViewById(id);
        v.setText(s);
        v.setVisibility(s.length() == 0 ? View.GONE : View.VISIBLE);
    }

    static void show(View v, boolean on) { v.setVisibility(on ? View.VISIBLE : View.GONE); }

    /** Draws behind the status bar; `top` and `bottom` keep their content clear of the phone's bars and keyboard. */
    static void edges(Activity a, View top, View bottom) {
        View root = a.getWindow().getDecorView();
        root.setSystemUiVisibility(root.getSystemUiVisibility() | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        int t = top.getPaddingTop(), tb = top.getPaddingBottom(), b = bottom.getPaddingBottom();
        ((ViewGroup) a.findViewById(android.R.id.content)).getChildAt(0).setOnApplyWindowInsetsListener((v, in) -> {
            // v3.13: the bottom too, so the end of a list is not under the navigation bar and the Add button
            top.setPadding(top.getPaddingLeft(), t + in.getSystemWindowInsetTop(), top.getPaddingRight(), tb + in.getSystemWindowInsetBottom());
            bottom.setPadding(bottom.getPaddingLeft(), bottom.getPaddingTop(), bottom.getPaddingRight(), b + in.getSystemWindowInsetBottom());
            return in.consumeSystemWindowInsets();
        });
    }
}
