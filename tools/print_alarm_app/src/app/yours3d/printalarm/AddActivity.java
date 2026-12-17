package app.yours3d.printalarm;

import android.app.Activity;
import android.app.TimePickerDialog;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.format.DateFormat;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

import java.util.Calendar;
import java.util.Collections;
import java.util.Locale;
import java.util.Map;

/** Set an alarm by hand: wind the time from now on the spool, or a clock time, the two spools. */
public class AddActivity extends Activity {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private DialView dial;
    private String from = "Red", to = "Black";
    private long exact; // set by "Pick a clock time"; 0 = use the wheels

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        setContentView(R.layout.add);
        Ui.edges(this, (View) findViewById(R.id.content).getParent(), findViewById(R.id.bottom));
        dial = findViewById(R.id.dial);
        dial.minutes(60);
        dial.onChange = () -> { exact = 0; showTime(); };
        if (saved != null) {
            dial.minutes(saved.getInt("m"));
            from = saved.getString("from");
            to = saved.getString("to");
            exact = saved.getLong("exact");
        }
        findViewById(R.id.back).setOnClickListener(v -> finish());
        findViewById(R.id.clock).setOnClickListener(v -> pickClock());
        findViewById(R.id.less).setOnClickListener(v -> hours(-1));
        findViewById(R.id.more).setOnClickListener(v -> hours(1));
        findViewById(R.id.save).setOnClickListener(v -> save());
        spools(R.id.from_row, true);
        spools(R.id.to_row, false);
        show();
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putInt("m", dial.minutes());
        out.putString("from", from);
        out.putString("to", to);
        out.putLong("exact", exact);
    }

    @Override
    protected void onResume() { super.onResume(); tick(); }

    @Override
    protected void onPause() { super.onPause(); handler.removeCallbacksAndMessages(null); }

    private void tick() {
        showTime();
        handler.removeCallbacksAndMessages(null);
        handler.postDelayed(this::tick, 1_000);
    }

    private void hours(int by) {
        exact = 0;
        dial.minutes(dial.minutes() + by * 60);
        showTime();
    }

    private void spools(int rowId, boolean isFrom) {
        ViewGroup row = findViewById(rowId);
        for (Map.Entry<String, Integer> s : Swap.SPOOLS.entrySet()) {
            String name = s.getKey();
            View item = getLayoutInflater().inflate(R.layout.item_spool, row, false);
            ((SpoolView) item.findViewById(R.id.spool)).one(s.getValue(), 1);
            ((TextView) item.findViewById(R.id.name)).setText(name);
            item.setTag(name);
            item.setOnClickListener(v -> { if (isFrom) from = name; else to = name; show(); });
            row.addView(item);
        }
    }

    private void pickClock() {
        Calendar c = Calendar.getInstance();
        c.setTimeInMillis(at());
        new TimePickerDialog(this, (v, h, m) -> {
            Calendar t = Calendar.getInstance();
            t.set(Calendar.HOUR_OF_DAY, h);
            t.set(Calendar.MINUTE, m);
            t.set(Calendar.SECOND, 0);
            t.set(Calendar.MILLISECOND, 0);
            if (t.getTimeInMillis() <= System.currentTimeMillis()) t.add(Calendar.DAY_OF_YEAR, 1);
            dial.minutes((int) ((t.getTimeInMillis() - System.currentTimeMillis()) / 60_000));
            exact = t.getTimeInMillis();
            showTime();
        }, c.get(Calendar.HOUR_OF_DAY), c.get(Calendar.MINUTE), DateFormat.is24HourFormat(this)).show();
    }

    private long at() {
        return exact > 0 ? exact : System.currentTimeMillis() + dial.minutes() * 60_000L;
    }

    private void showTime() {
        long at = at();
        ((TextView) findViewById(R.id.dial_time)).setText(getString(R.string.dial_time, dial.minutes() / 60, dial.minutes() % 60));
        ((TextView) findViewById(R.id.rings_at)).setText(getString(R.string.two_parts, When.day(this, at), When.clock(this, at)));
    }

    private void show() {
        showTime();
        dial.colour(Swap.SPOOLS.get(from));
        select(R.id.from_row, from);
        select(R.id.to_row, to);
        ((TextView) findViewById(R.id.from_title)).setText(getString(R.string.take_out_name, from));
        ((TextView) findViewById(R.id.to_title)).setText(getString(R.string.put_in_name, to));
    }

    private void select(int rowId, String name) {
        ViewGroup row = findViewById(rowId);
        for (int i = 0; i < row.getChildCount(); i++) row.getChildAt(i).setSelected(name.equals(row.getChildAt(i).getTag()));
    }

    private void save() {
        long now = System.currentTimeMillis(), at = at();
        if (at - now < 5_000) { Toast.makeText(this, R.string.pick_time, Toast.LENGTH_LONG).show(); return; }
        String name = LinkParser.clean(((EditText) findViewById(R.id.job)).getText().toString(), LinkParser.MAX_NAME);
        String l = ((EditText) findViewById(R.id.layer)).getText().toString();
        int layer = l.matches("[0-9]{1,6}") ? Integer.parseInt(l) : 0;
        Swap s = new Swap(name, from, Swap.SPOOLS.get(from), to, Swap.SPOOLS.get(to), layer);
        // the same name = the same print, so "Printing again" moves its later pauses
        String print = "hand-" + (name.isEmpty() ? String.valueOf(now) : Integer.toHexString(name.toLowerCase(Locale.ROOT).hashCode()));
        AlarmBook.Entry e = new AlarmBook.Entry(print + "/" + now, at, s.text(), s, now);
        if (!Alarms.hasRoom(this, Collections.singletonList(e))) { Toast.makeText(this, R.string.too_many, Toast.LENGTH_LONG).show(); return; }
        try {
            Alarms.set(this, e);
            Toast.makeText(this, getString(R.string.alarm_set, When.clock(this, at)), Toast.LENGTH_LONG).show();
            finish();
        } catch (SecurityException notAllowed) {
            Toast.makeText(this, R.string.p_exact_why, Toast.LENGTH_LONG).show();
        }
    }
}
