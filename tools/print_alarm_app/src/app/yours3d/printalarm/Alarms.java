package app.yours3d.printalarm;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;

import java.util.List;

/** The alarm list on the phone: every change is saved and given to Android's alarm clock at once. */
final class Alarms {
    static final String TEST_ID = "_test"; // links cannot use this id
    private static final String KEY = "book";

    private Alarms() {}

    private static SharedPreferences prefs(Context c) {
        // readable before the first unlock after a restart
        return c.createDeviceProtectedStorageContext().getSharedPreferences("alarms", Context.MODE_PRIVATE);
    }

    private static AlarmBook load(Context c) { return AlarmBook.load(prefs(c).getString(KEY, "")); }

    private static void save(Context c, AlarmBook b) { prefs(c).edit().putString(KEY, b.save()).commit(); }

    static synchronized List<AlarmBook.Entry> all(Context c) { return load(c).all(); }

    static synchronized AlarmBook.Entry get(Context c, String id) { return load(c).get(id); }

    static synchronized boolean isFull(Context c, String id) { return load(c).isFull(id); }

    static AlarmBook.Entry set(Context c, String id, long at, String text) {
        AlarmBook.Entry old;
        synchronized (Alarms.class) {
            AlarmBook b = load(c);
            old = b.set(id, at, text);
            save(c, b);
            try {
                book(c, b.get(id));
            } catch (SecurityException notAllowed) { // do not list an alarm that cannot ring
                b.remove(id);
                save(c, b);
                throw notAllowed;
            }
        }
        RingService.drop(id); // a moved alarm that is ringing goes quiet
        return old;
    }

    static AlarmBook.Entry remove(Context c, String id) {
        AlarmBook.Entry old;
        synchronized (Alarms.class) {
            AlarmBook b = load(c);
            old = b.remove(id);
            save(c, b);
            manager(c).cancel(pending(c, id));
        }
        RingService.drop(id);
        return old;
    }

    static synchronized AlarmBook.Entry fired(Context c, String id) {
        AlarmBook b = load(c);
        AlarmBook.Entry e = b.fired(id, System.currentTimeMillis());
        if (e != null) {
            save(c, b);
            if (e.next > 0) book(c, e);
        }
        return e;
    }

    static synchronized void snooze(Context c, String id) {
        AlarmBook b = load(c);
        AlarmBook.Entry e = b.snooze(id, System.currentTimeMillis());
        if (e != null) { save(c, b); book(c, e); }
    }

    static synchronized AlarmBook.Entry ringEnded(Context c, String id) {
        AlarmBook b = load(c);
        AlarmBook.Entry missed = b.ringEnded(id);
        save(c, b);
        return missed;
    }

    static synchronized void restore(Context c) {
        AlarmBook b = load(c);
        List<AlarmBook.Entry> missed = b.restore(System.currentTimeMillis(), RingService.ringingIds());
        save(c, b);
        for (AlarmBook.Entry e : b.all()) if (e.next > 0) book(c, e);
        for (AlarmBook.Entry e : missed) Notes.missed(c, e);
    }

    private static AlarmManager manager(Context c) { return c.getSystemService(AlarmManager.class); }

    private static void book(Context c, AlarmBook.Entry e) {
        PendingIntent show = PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        manager(c).setAlarmClock(new AlarmManager.AlarmClockInfo(e.next, show), pending(c, e.id));
    }

    /** One per id: the same id gives the same PendingIntent, so Android replaces the old alarm. */
    private static PendingIntent pending(Context c, String id) {
        Intent i = new Intent(c, AlarmReceiver.class).setData(Uri.fromParts("printalarm", id, null));
        return PendingIntent.getBroadcast(c, 0, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }
}
