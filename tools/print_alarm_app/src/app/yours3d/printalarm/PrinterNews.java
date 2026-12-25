package app.yours3d.printalarm;

import android.app.Notification;
import android.app.NotificationManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;

import java.util.HashMap;
import java.util.Map;

/**
 * v3.21: hears the notifications of the Snapmaker and Bambu apps, so a pause or the end rings the moment the printer says it,
 * also when the PC or the website is off. Only these two apps are read; nothing leaves the phone. He switches it on himself
 * (Android's "Notification access").
 */
public class PrinterNews extends NotificationListenerService {
    private final Map<String, String> before = new HashMap<>();

    @Override
    public void onNotificationPosted(StatusBarNotification n) {
        if (n == null || n.getPackageName().equals(getPackageName())) return;
        String printer = Heard.printer(n.getPackageName());
        if (printer == null) printer = Heard.printer(label(n.getPackageName()));
        if (printer == null) return;
        if (text(n.getNotification()).isEmpty()) return;    // the empty head of a group
        String text = text(n.getNotification()), kind = Heard.kind(text), key = n.getKey(), now = kind == null ? "" : kind;
        String old = before.put(key, now);
        if (before.size() > 200) before.clear();
        if (!now.equals(old == null ? "" : old) || (old == null && !n.isOngoing())) // each new word once: a progress bar changes every minute
            Diary.add(this, printer + " app" + (kind == null ? "" : " (" + kind + ")") + ": " + (text.length() > 90 ? text.substring(0, 90) + "…" : text));
        if (kind == null || now.equals(old)) return;
        String who = printer;
        Context app = getApplicationContext();
        new Thread(() -> Feed.heard(app, who, kind), "heard").start();
    }

    @Override
    public void onNotificationRemoved(StatusBarNotification n) { if (n != null) before.remove(n.getKey()); }

    private String label(String pkg) {
        try {
            PackageManager pm = getPackageManager();
            return String.valueOf(pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)));
        } catch (PackageManager.NameNotFoundException hidden) {
            return "";
        }
    }

    private static String text(Notification n) {
        Bundle x = n == null ? null : n.extras;
        if (x == null) return "";
        CharSequence title = x.getCharSequence(Notification.EXTRA_TITLE), body = x.getCharSequence(Notification.EXTRA_BIG_TEXT);
        if (body == null) body = x.getCharSequence(Notification.EXTRA_TEXT);
        String t = title == null ? "" : title.toString().trim(), b = body == null ? "" : body.toString().trim();
        return (t.isEmpty() || b.isEmpty() ? t + b : t + ". " + b).replaceAll("\\s+", " ");
    }

    static boolean allowed(Context c) {
        return c.getSystemService(NotificationManager.class).isNotificationListenerAccessGranted(new ComponentName(c, PrinterNews.class));
    }

    /** Android's page where he switches it on or off. */
    static Intent page(Context c) {
        if (Build.VERSION.SDK_INT >= 30) return new Intent(Settings.ACTION_NOTIFICATION_LISTENER_DETAIL_SETTINGS)
                .putExtra(Settings.EXTRA_NOTIFICATION_LISTENER_COMPONENT_NAME, new ComponentName(c, PrinterNews.class).flattenToString());
        return new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS);
    }
}
