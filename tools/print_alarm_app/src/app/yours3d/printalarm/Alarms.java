package app.yours3d.printalarm;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;

import java.util.Collection;
import java.util.List;

/** The alarm list on the phone: every change is saved, given to Android's alarm clock and shown on the widget. */
final class Alarms {
    static final String TEST_ID = AlarmBook.TEST_ID;
    private static final String KEY = "book";

    private Alarms() {}

    static SharedPreferences prefs(Context c) {
        // readable before the first unlock after a restart
        return c.createDeviceProtectedStorageContext().getSharedPreferences("alarms", Context.MODE_PRIVATE);
    }

    static synchronized AlarmBook book(Context c) {
        AlarmBook b = AlarmBook.load(prefs(c).getString(KEY, ""));
        b.tidy(System.currentTimeMillis());
        return b;
    }

    private static void save(Context c, AlarmBook b) {
        prefs(c).edit().putString(KEY, b.save()).commit();
        NextWidget.refresh(c, b);
    }

    static boolean hasRoom(Context c, Collection<AlarmBook.Entry> more) { return book(c).hasRoom(more); }

    static AlarmBook.Entry set(Context c, AlarmBook.Entry e) {
        AlarmBook.Entry old;
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            old = b.set(e, System.currentTimeMillis());
            try {
                clock(c, e);
            } catch (SecurityException notAllowed) { // do not list an alarm that cannot ring
                b.remove(e.id);
                save(c, b);
                throw notAllowed;
            }
            save(c, b);
        }
        RingService.drop(e.id); // a moved alarm that is ringing goes quiet
        return old;
    }

    static void plan(Context c, String print, List<AlarmBook.Entry> list) {
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            List<AlarmBook.Entry> before = b.coming();
            b.plan(print, list, System.currentTimeMillis());
            for (AlarmBook.Entry e : before) if (b.get(e.id) == null) unclock(c, e.id);
            save(c, b);
            for (AlarmBook.Entry e : list) clock(c, e);
        }
        for (String id : RingService.ringingIds()) if (AlarmBook.group(id).equals(print)) RingService.drop(id);
    }

    /** v3.6 live feed: this print's alarms as the website says (AlarmBook.follow keeps what rang or waits). */
    static void follow(Context c, String print, List<AlarmBook.Entry> want, java.util.Set<String> rang, boolean moveExisting) {
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            if (!b.hasRoom(want)) return;
            AlarmBook.Change ch = b.follow(print, want, rang, moveExisting, System.currentTimeMillis());
            if (!ch.any()) return;
            for (String id : ch.gone) unclock(c, id);
            save(c, b);
            for (AlarmBook.Entry e : ch.set) clock(c, e);
        }
    }

    /** v3.19: the printer prints again after this pause: its alarm goes quiet by itself and rings no more. */
    static void ranOn(Context c, String id, long at) {
        String text;
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            AlarmBook.Entry e = b.get(id);
            if (e == null || !b.ranOn(id, at)) return;
            text = e.text;
            unclock(c, id);
            save(c, b);
        }
        Diary.add(c, "The printer runs again, alarm off: " + text);
        new Handler(Looper.getMainLooper()).post(() -> RingService.drop(id)); // the feed looks from its own thread
    }

    /** v3.11: the printer says this print finished: its pauses go, its finish rings now (made if it had none). */
    static void finished(Context c, String print, String name, java.util.Set<String> rang) {
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            long now = System.currentTimeMillis();
            String id = print + AlarmBook.END;
            AlarmBook.Change ch = b.left(print, rang, true, now);
            if (b.get(id) == null && !rang.contains(id)) {
                String job = name == null ? "" : name;
                AlarmBook.Entry e = new AlarmBook.Entry(id, now + FeedPlan.RING_NOW_MS, (job.isEmpty() ? "Print" : job) + " finished.", Swap.end(job, 0), now);
                b.set(e, now);
                ch.set.add(e);
            }
            if (!ch.any()) return;
            for (String gone : ch.gone) unclock(c, gone);
            save(c, b);
            for (AlarmBook.Entry e : ch.set) clock(c, e);
        }
    }

    /** v3.6: the print left the feed. */
    static void left(Context c, String print, java.util.Set<String> rang, boolean finishNow) {
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            AlarmBook.Change ch = b.left(print, rang, finishNow, System.currentTimeMillis());
            if (!ch.any()) return;
            for (String id : ch.gone) unclock(c, id);
            save(c, b);
            for (AlarmBook.Entry e : ch.set) clock(c, e);
        }
    }

    static List<AlarmBook.Entry> cancel(Context c, String id) {
        List<AlarmBook.Entry> gone;
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            gone = b.cancel(id);
            for (AlarmBook.Entry e : gone) unclock(c, e.id);
            save(c, b);
        }
        for (AlarmBook.Entry e : gone) RingService.drop(e.id);
        return gone;
    }

    static void remove(Context c, String id) {
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            b.remove(id);
            unclock(c, id);
            save(c, b);
        }
        RingService.drop(id);
    }

    /** v3.8: Stop before the printer got to the pause. -1 from stop(). */
    static final long EARLY = -1;
    /** v3.20: the printer still stands at the pause: quiet, not reported as swapped (the website closed a waiting print on 25 Dec). */
    static final long HEARD = -2;

    /** He pressed Stop: swapped and printing again, so later pauses move. The website hears it too (v3.3). Returns the wait. */
    static long stop(Context c, String id) {
        AlarmBook.Entry pressed = book(c).get(id);
        if (pressed != null) Diary.add(c, "You pressed Stop: " + pressed.text);
        FeedPlan.Print last = id.endsWith(AlarmBook.END) ? null : Feed.last(c, AlarmBook.group(id));
        int means = pressed == null ? FeedPlan.SWAPPED : FeedPlan.stopMeans(last, pressed.swap.layer, Feed.offline(c), System.currentTimeMillis());
        if (means == FeedPlan.AGAIN && early(c, id)) return EARLY;
        if (means == FeedPlan.HEARD) { // v3.20: quiet for good; the feed closes it when the printer runs on (ranOn)
            synchronized (Alarms.class) {
                AlarmBook b = book(c);
                b.heard(id);
                unclock(c, id);
                save(c, b);
            }
            Diary.add(c, "Quiet: it does not ring again for this swap. The printer tells when it prints again");
            RingService.drop(id);
            Feed.schedule(c, 60_000);
            return HEARD;
        }
        boolean known;
        long waited;
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            known = b.get(id) != null;
            waited = b.swapped(id, System.currentTimeMillis());
            unclock(c, id);
            save(c, b);
            clockAll(c, b);
        }
        RingService.drop(id);
        if (known) Reports.tell(c, id, Report.event(false, false, id.endsWith(AlarmBook.END)));
        return waited;
    }

    /**
     * v3.8 (owner 2026-12-18: the boy's pause rang at layer 450 of 456, Stop marked it done on the website before
     * the printer paused): Stop before the printer is at the pause only quiets it. Nothing goes to the website; the
     * alarm comes back at the real pause (the feed sets it; without network: in 3 minutes, checked again then).
     */
    private static boolean early(Context c, String id) {
        if (id.endsWith(AlarmBook.END)) return false;
        FeedPlan.Print last = Feed.last(c, AlarmBook.group(id));
        AlarmBook.Entry again;
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            AlarmBook.Entry e = b.get(id);
            if (e == null || last == null) return false;
            b.remove(id);
            unclock(c, id);
            again = new AlarmBook.Entry(id, System.currentTimeMillis() + 3 * 60_000, e.text, e.swap, e.since);
            b.set(again, System.currentTimeMillis());
            save(c, b);
            clock(c, again);
        }
        RingService.drop(id);
        Feed.stoppedEarly(c, id);
        Context app = c.getApplicationContext();
        new Thread(() -> Feed.check(app), "feed").start(); // the real time from the printer
        return true;
    }

    /** He pressed Later: he is out and does it when he is back. The website hears it too. */
    static void later(Context c, String id) {
        boolean known;
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            known = b.get(id) != null;
            b.later(id);
            unclock(c, id);
            save(c, b);
        }
        RingService.drop(id);
        if (known) Reports.tell(c, id, Report.event(true, false, id.endsWith(AlarmBook.END)));
    }

    /** "Printing again", or Done for a finish he left for later. The website hears it too. */
    static long resumed(Context c, String id) {
        long waited;
        boolean known;
        synchronized (Alarms.class) {
            AlarmBook b = book(c);
            AlarmBook.Entry e = b.get(id);
            known = e != null && e.waiting;
            waited = b.resumed(id, System.currentTimeMillis());
            save(c, b);
            clockAll(c, b);
        }
        if (known) Reports.tell(c, id, Report.event(false, true, id.endsWith(AlarmBook.END)));
        return waited;
    }

    static synchronized boolean shift(Context c, String id, long by) {
        AlarmBook b = book(c);
        if (!b.shift(id, by, System.currentTimeMillis())) return false;
        save(c, b);
        clockAll(c, b);
        return true;
    }

    static synchronized boolean edit(Context c, String id, long at, String text, Swap swap) {
        AlarmBook b = book(c);
        if (!b.edit(id, at, text, swap, System.currentTimeMillis())) return false;
        save(c, b);
        clockAll(c, b);
        return true;
    }

    static synchronized AlarmBook.Entry fired(Context c, String id) {
        AlarmBook b = book(c);
        AlarmBook.Entry e = b.fired(id, System.currentTimeMillis()), due = b.get(id);
        if (e != null && e.next > 0) clock(c, e);
        if (due != null && due != e && due.next > System.currentTimeMillis()) clock(c, due); // v3.18: put off
        save(c, b);
        return e;
    }

    static synchronized void snooze(Context c, String id) {
        AlarmBook b = book(c);
        AlarmBook.Entry e = b.snooze(id, System.currentTimeMillis());
        if (e != null) { clock(c, e); save(c, b); }
    }

    static synchronized AlarmBook.Entry ringEnded(Context c, String id) {
        AlarmBook b = book(c);
        AlarmBook.Entry missed = b.ringEnded(id);
        save(c, b);
        return missed;
    }

    static synchronized void restore(Context c) {
        AlarmBook b = book(c);
        List<AlarmBook.Entry> missed = b.restore(System.currentTimeMillis(), RingService.ringingIds());
        save(c, b);
        for (AlarmBook.Entry e : missed) Notes.missed(c, e);
        clockAll(c, b);
    }

    private static void clockAll(Context c, AlarmBook b) {
        for (AlarmBook.Entry e : b.coming()) if (e.next > 0) clock(c, e);
    }

    private static AlarmManager manager(Context c) { return c.getSystemService(AlarmManager.class); }

    private static void clock(Context c, AlarmBook.Entry e) {
        PendingIntent show = PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        manager(c).setAlarmClock(new AlarmManager.AlarmClockInfo(e.next, show), pending(c, e.id));
        soon(c, e);
    }

    /** Heads-up 5 minutes before a pause (owner 2026-12-18: "make it send notification 5 minutes before"): only
     *  before its first ring, not for snoozes or a finished print. A quiet exact alarm, not an alarm clock. */
    static final long SOON = 5 * 60_000L;

    private static void soon(Context c, AlarmBook.Entry e) {
        long t = e.next - SOON;
        if (e.isEnd() || e.ringsAgain() || e.waiting || e.later || t <= System.currentTimeMillis()) {
            manager(c).cancel(soonPending(c, e.id));
            return;
        }
        manager(c).setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, soonPending(c, e.id));
    }

    private static void unclock(Context c, String id) {
        manager(c).cancel(pending(c, id));
        manager(c).cancel(soonPending(c, id));
        Notes.soonGone(c, id);
    }

    /** At the heads-up time: the pause still comes in about 5 minutes? (moved, stopped or removed: nothing) */
    static synchronized AlarmBook.Entry soonDue(Context c, String id) {
        AlarmBook b = book(c);
        AlarmBook.Entry e = b.get(id);
        if (e == null || e.isEnd() || e.ringsAgain() || e.waiting || e.later || b.blocked(e)) return null;
        long left = e.next - System.currentTimeMillis();
        return left > 0 && left <= SOON + 60_000 ? e : null;
    }

    private static PendingIntent soonPending(Context c, String id) {
        Intent i = new Intent(c, AlarmReceiver.class).setData(Uri.fromParts(AlarmReceiver.SOON_SCHEME, id, null));
        return PendingIntent.getBroadcast(c, 0, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    /** One per id: the same id gives the same PendingIntent, so Android replaces the old alarm. */
    private static PendingIntent pending(Context c, String id) {
        Intent i = new Intent(c, AlarmReceiver.class).setData(Uri.fromParts("printalarm", id, null));
        return PendingIntent.getBroadcast(c, 0, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }
}
