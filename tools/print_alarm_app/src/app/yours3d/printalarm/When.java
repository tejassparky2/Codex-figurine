package app.yours3d.printalarm;

import android.content.Context;
import android.text.format.DateFormat;
import android.text.format.DateUtils;

import java.util.Date;

/** Times in the phone's own zone and 12/24 h style. */
final class When {
    private When() {}

    static String clock(Context c, long t) { return DateFormat.getTimeFormat(c).format(new Date(t)); }

    static String day(Context c, long t) {
        if (DateUtils.isToday(t)) return c.getString(R.string.today);
        if (DateUtils.isToday(t - DateUtils.DAY_IN_MILLIS)) return c.getString(R.string.tomorrow);
        if (DateUtils.isToday(t + DateUtils.DAY_IN_MILLIS)) return c.getString(R.string.yesterday);
        return DateFormat.format("EEE d MMM", t).toString();
    }

    /** "Friday": stays right overnight, so the widget never has to wake the phone to change "Tomorrow". */
    static String weekday(long t) { return DateFormat.format("EEEE", t).toString(); }

    /** "in 2 h 41 min" */
    static String left(long t, long now) { return "in " + span(t - now); }

    /** "2 h 41 min", "41 min", "35 s". Rounded up, so a countdown never says 0 too early. */
    static String span(long ms) {
        long s = Math.max(0, (ms + 999) / 1000);
        if (s < 60) return s + " s";
        long m = (s + 59) / 60;
        return m < 60 ? m + " min" : m / 60 + " h " + m % 60 + " min";
    }

    /** A time that is over, to the nearest minute: "12 min". */
    static String about(long ms) { return span(ms < 60_000 ? ms : (ms + 30_000) / 60_000 * 60_000); }
}
