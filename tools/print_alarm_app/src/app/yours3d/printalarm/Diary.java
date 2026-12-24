package app.yours3d.printalarm;

import android.content.Context;
import android.content.SharedPreferences;

/**
 * v3.17: what the app did, line by line, on the phone only (owner 2026-12-24, two alarms he never heard and no way to
 * tell why: "again no alaram rang on first pause i was sleeping"). Settings shows it; a screenshot tells the rest.
 */
final class Diary {
    private static final int MAX = 60;
    private static final String LINES = "lines";

    private Diary() {}

    private static SharedPreferences prefs(Context c) {
        return c.createDeviceProtectedStorageContext().getSharedPreferences("diary", Context.MODE_PRIVATE);
    }

    static synchronized void add(Context c, String what) {
        String line = System.currentTimeMillis() + "\t" + what.replace('\t', ' ').replace('\n', ' ');
        String[] old = prefs(c).getString(LINES, "").split("\n");
        StringBuilder b = new StringBuilder(line);
        for (int i = 0; i < old.length && i < MAX - 1; i++) if (!old[i].isEmpty()) b.append('\n').append(old[i]);
        prefs(c).edit().putString(LINES, b.toString()).commit();
    }

    /** Newest first: "Today 5:48 am  Ringing: ...". */
    static String text(Context c) {
        StringBuilder b = new StringBuilder();
        for (String line : prefs(c).getString(LINES, "").split("\n")) {
            int tab = line.indexOf('\t');
            if (tab < 1) continue;
            long t;
            try { t = Long.parseLong(line.substring(0, tab)); } catch (NumberFormatException damaged) { continue; }
            if (b.length() > 0) b.append("\n\n");
            b.append(When.day(c, t)).append(' ').append(When.clock(c, t)).append('\n').append(line.substring(tab + 1));
        }
        return b.toString();
    }
}
