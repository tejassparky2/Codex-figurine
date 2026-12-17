package app.yours3d.printalarm;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

/** Small helpers for all screens, and the two choices he can make (sound, voice). */
final class Ui {
    static final int[] SOUNDS = {R.raw.beacon, R.raw.bells, R.raw.siren};
    static final int[] SOUND_NAMES = {R.string.sound_beacon, R.string.sound_bells, R.string.sound_siren};

    private Ui() {}

    static int sound(Context c) { return Math.min(Alarms.prefs(c).getInt("sound", 0), SOUNDS.length - 1); }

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
        int t = top.getPaddingTop(), b = bottom.getPaddingBottom();
        ((ViewGroup) a.findViewById(android.R.id.content)).getChildAt(0).setOnApplyWindowInsetsListener((v, in) -> {
            top.setPadding(top.getPaddingLeft(), t + in.getSystemWindowInsetTop(), top.getPaddingRight(), top.getPaddingBottom());
            bottom.setPadding(bottom.getPaddingLeft(), bottom.getPaddingTop(), bottom.getPaddingRight(), b + in.getSystemWindowInsetBottom());
            return in.consumeSystemWindowInsets();
        });
    }
}
