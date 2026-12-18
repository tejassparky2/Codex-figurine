package app.yours3d.printalarm;

import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;

import java.io.IOException;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;

/**
 * Sends his taps to the website (Report.java says what and where). Never blocks a button: it sends on its
 * own thread. No internet, or the site is down: the tap waits and Android's job scheduler tries again as
 * soon as there is a network, also after a restart. Nothing is ever loaded or run from the answer.
 */
final class Reports {
    private static final String TARGETS = "targets", WAITING = "waiting";
    private static final int JOB_ID = 1;
    private static final int TIMEOUT_MS = 15_000;
    private static final Object SENDING = new Object();

    private Reports() {}

    private static SharedPreferences prefs(Context c) {
        return c.createDeviceProtectedStorageContext().getSharedPreferences("reports", Context.MODE_PRIVATE);
    }

    /** A link from the website said where this print's taps go. */
    static synchronized void remember(Context c, String print, Report.Target t) {
        Map<String, Report.Target> all = Report.loadTargets(prefs(c).getString(TARGETS, ""));
        Report.remember(all, print, t);
        prefs(c).edit().putString(TARGETS, Report.saveTargets(all)).commit();
    }

    private static synchronized Report.Target target(Context c, String id) {
        return Report.loadTargets(prefs(c).getString(TARGETS, "")).get(AlarmBook.group(id));
    }

    /** He tapped Stop, Later, Printing again or Done on this alarm. Only prints from the website are told. */
    static void tell(Context c, String id, String event) {
        if (target(c, id) == null) return;
        synchronized (Reports.class) {
            long now = System.currentTimeMillis();
            List<Report.Item> items = Report.loadItems(prefs(c).getString(WAITING, ""), now);
            items.add(new Report.Item(id, event, now));
            prefs(c).edit().putString(WAITING, Report.saveItems(items)).commit();
        }
        Context app = c.getApplicationContext();
        new Thread(() -> { if (!sendAll(app)) later(app); }, "report").start();
    }

    /** Sends what waits, oldest first, so Stop arrives before Printing again. False when some must wait. */
    static boolean sendAll(Context c) {
        synchronized (SENDING) {
            List<Report.Item> items;
            synchronized (Reports.class) { items = Report.loadItems(prefs(c).getString(WAITING, ""), System.currentTimeMillis()); }
            for (Report.Item i : items) {
                Report.Target t = target(c, i.id);
                if (t != null && !Report.finished(post(t, i))) return false;
                synchronized (Reports.class) {
                    List<Report.Item> now = Report.loadItems(prefs(c).getString(WAITING, ""), System.currentTimeMillis());
                    now.remove(i);
                    prefs(c).edit().putString(WAITING, Report.saveItems(now)).commit();
                }
            }
            return true;
        }
    }

    /** The HTTP code, or -1 without an answer. */
    private static int post(Report.Target t, Report.Item i) {
        HttpURLConnection http = null;
        try {
            http = (HttpURLConnection) new URL(Report.url(t)).openConnection();
            http.setConnectTimeout(TIMEOUT_MS);
            http.setReadTimeout(TIMEOUT_MS);
            http.setInstanceFollowRedirects(false);
            http.setRequestMethod("POST");
            http.setRequestProperty("Content-Type", "application/json");
            http.setRequestProperty("User-Agent", "PrintAlarm");
            http.setDoOutput(true);
            byte[] body = i.json(t.key).getBytes(StandardCharsets.UTF_8);
            http.setFixedLengthStreamingMode(body.length);
            try (OutputStream out = http.getOutputStream()) { out.write(body); }
            return http.getResponseCode();
        } catch (IOException | RuntimeException e) {
            return -1;
        } finally {
            if (http != null) http.disconnect();
        }
    }

    /** Try again when there is a network: Android waits for it, then backs off if the site still fails. */
    static void later(Context c) {
        JobInfo job = new JobInfo.Builder(JOB_ID, new ComponentName(c, Job.class))
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                .setBackoffCriteria(30_000, JobInfo.BACKOFF_POLICY_EXPONENTIAL)
                .setPersisted(true)
                .build();
        c.getSystemService(JobScheduler.class).schedule(job);
    }

    /** Android starts this when the network is back. */
    public static class Job extends JobService {
        @Override
        public boolean onStartJob(JobParameters params) {
            new Thread(() -> jobFinished(params, !sendAll(getApplicationContext())), "report").start();
            return true;
        }

        @Override
        public boolean onStopJob(JobParameters params) { return true; }
    }
}
