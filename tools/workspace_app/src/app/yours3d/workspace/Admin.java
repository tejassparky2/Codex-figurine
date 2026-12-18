package app.yours3d.workspace;

import android.app.admin.DeviceAdminReceiver;
import android.content.Context;
import android.content.Intent;

/** The admin of the work side. Android calls it when the work side is ready. */
public final class Admin extends DeviceAdminReceiver {
    @Override
    public void onProfileProvisioningComplete(Context c, Intent i) {
        Policy.apply(c);
        Intent open = new Intent(c, Main.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try { c.startActivity(open); } catch (RuntimeException ignored) { /* Setup opens it on newer Android */ }
    }
}
