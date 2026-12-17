package app.yours3d.printalarm;

import android.content.Context;
import android.database.Cursor;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.media.RingtoneManager;
import android.net.Uri;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;

/**
 * The owner's own alarm sound. We keep a copy: it still rings when he deletes the song, and before the first unlock
 * after a restart. A file that cannot be played is never taken, and the old sound stays.
 */
final class OwnSound {
    private static final long MAX_BYTES = 50L << 20;
    private static final int MIN_MS = 300;

    private OwnSound() {}

    private static File file(Context c, String name) { return new File(c.createDeviceProtectedStorageContext().getFilesDir(), name); }

    private static File file(Context c) { return file(c, "own_sound"); }

    static boolean exists(Context c) { return file(c).length() > 0; }

    static String name(Context c) { return Alarms.prefs(c).getString("own_name", ""); }

    /** Copies and tries the sound. Slow: not on the main thread. Returns false when it cannot be used. */
    static boolean take(Context c, Uri from) {
        File fresh = file(c, "own_sound.new");
        try {
            String name = title(c, from);
            copy(c, from, fresh);
            MediaPlayer p = open(fresh, new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build(), 0);
            boolean good = p.getDuration() >= MIN_MS && hasSound(p);
            p.release();
            if (!good || !fresh.renameTo(file(c))) return false;
            Alarms.prefs(c).edit().putString("own_name", name).putInt("sound", Ui.OWN).commit();
            return true;
        } catch (IOException | RuntimeException notReadable) { // also SecurityException: the file is not ours to read
            return false;
        } finally {
            fresh.delete();
        }
    }

    /** Ready to start. The caller releases it. */
    static MediaPlayer player(Context c, AudioAttributes a, int session) throws IOException { return open(file(c), a, session); }

    private static MediaPlayer open(File f, AudioAttributes a, int session) throws IOException {
        MediaPlayer p = new MediaPlayer();
        try (FileInputStream in = new FileInputStream(f)) {
            p.setAudioAttributes(a);
            if (session != 0) p.setAudioSessionId(session);
            p.setDataSource(in.getFD());
            p.prepare();
            return p;
        } catch (IOException | RuntimeException e) {
            p.release();
            throw e;
        }
    }

    private static boolean hasSound(MediaPlayer p) {
        for (MediaPlayer.TrackInfo t : p.getTrackInfo()) if (t.getTrackType() == MediaPlayer.TrackInfo.MEDIA_TRACK_TYPE_AUDIO) return true;
        return false;
    }

    private static void copy(Context c, Uri from, File to) throws IOException {
        if (!"content".equals(from.getScheme())) throw new IOException("not a shared file");
        try (InputStream in = c.getContentResolver().openInputStream(from); FileOutputStream out = new FileOutputStream(to)) {
            if (in == null) throw new IOException("empty");
            byte[] b = new byte[64 << 10];
            long all = 0;
            for (int n; (n = in.read(b)) > 0;) {
                all += n;
                if (all > MAX_BYTES) throw new IOException("too big");
                out.write(b, 0, n);
            }
            out.getFD().sync();
        }
    }

    private static String title(Context c, Uri from) {
        String t = null;
        try (Cursor q = c.getContentResolver().query(from, new String[] {OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (q != null && q.moveToFirst()) t = q.getString(0);
        } catch (RuntimeException noName) { /* the name is only for the screen */ }
        if (t == null || t.isEmpty()) t = RingtoneManager.getRingtone(c, from).getTitle(c);
        t = LinkParser.clean(t, 60).replaceAll("\\.[A-Za-z0-9]{2,4}$", "");
        return t.isEmpty() ? c.getString(R.string.sound_own) : t;
    }
}
