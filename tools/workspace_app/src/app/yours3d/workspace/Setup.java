package app.yours3d.workspace;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;

/** Android's setup screens ask these three questions while making the work side (Android 12 and later):
 *  which kind (a work profile), then "the policies are applied", then "done". */
public final class Setup extends Activity {
    static final String GET_MODE = "android.app.action.GET_PROVISIONING_MODE";
    static final String COMPLIANCE = "android.app.action.ADMIN_POLICY_COMPLIANCE";
    static final String SUCCESSFUL = "android.app.action.PROVISIONING_SUCCESSFUL";
    static final String EXTRA_MODE = "android.app.extra.PROVISIONING_MODE";
    static final int MODE_WORK_PROFILE = 2;   // DevicePolicyManager.PROVISIONING_MODE_MANAGED_PROFILE

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        String act = getIntent() == null ? null : getIntent().getAction();
        if (GET_MODE.equals(act)) {
            setResult(RESULT_OK, new Intent().putExtra(EXTRA_MODE, MODE_WORK_PROFILE));
        } else {
            Policy.apply(this);
            setResult(RESULT_OK);
            if (SUCCESSFUL.equals(act)) {
                startActivity(new Intent(this, Main.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            }
        }
        finish();
    }
}
