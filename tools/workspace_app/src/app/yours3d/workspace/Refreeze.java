package app.yours3d.workspace;

import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;

import java.util.Set;

/** "Freeze again after use": frozen apps he woke with one tap freeze again once the phone has been asleep a while
 *  (Android's idle time, about an hour with the screen off). Android runs it with its own maintenance, so it costs no
 *  extra wake-up. */
public final class Refreeze extends JobService {
    private static final int JOB = 7;

    static void plan(Context c) {
        JobScheduler js = c.getSystemService(JobScheduler.class);
        if (js == null) return;
        try {
            js.schedule(new JobInfo.Builder(JOB, new ComponentName(c, Refreeze.class))
                .setRequiresDeviceIdle(true).setPersisted(true).build());
        } catch (RuntimeException ignored) { /* the next tap plans it again */ }
    }

    static void unplan(Context c) {
        JobScheduler js = c.getSystemService(JobScheduler.class);
        if (js != null) js.cancel(JOB);
    }

    @Override
    public boolean onStartJob(JobParameters p) {
        if (Policy.isWorkSide(this)) {
            Set<String> woken = Freeze.woken(this);
            woken.removeAll(Freeze.always(this));
            woken.retainAll(Apps.onWork(this));
            Freeze.set(this, woken, true);
            Freeze.clearWoken(this);
        }
        return false;
    }

    @Override
    public boolean onStopJob(JobParameters p) {
        return true;
    }
}
