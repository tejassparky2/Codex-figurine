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
        return DateFormat.format("EEE d MMM", t).toString();
    }

    /** "in 2 h 41 min" */
    static String left(long t, long now) {
        long s = Math.max(0, (t - now + 999) / 1000);
        if (s < 60) return "in " + s + " s";
        long m = (s + 59) / 60;
        if (m < 60) return "in " + m + " min";
        return "in " + m / 60 + " h " + m % 60 + " min";
    }
}
