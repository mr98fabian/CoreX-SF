package com.korexf.app;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.os.Build;
import android.os.Bundle;

import com.getcapacitor.BridgeActivity;
import com.korexf.app.billing.PlayBillingPlugin;
import com.korexf.app.system.AppSettingsPlugin;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        // In-app plugins are registered before the bridge starts
        registerPlugin(PlayBillingPlugin.class);
        registerPlugin(AppSettingsPlugin.class);
        super.onCreate(savedInstanceState);
        createPushChannel();
    }

    /** The push channels, high importance (heads-up): "Avisos de KoreX" (the original one and the
     * manifest default, kept as the fallback) plus one per notice family, plan and progreso
     * (backend push_engine.ANDROID_CHANNELS). Idempotent: re-creating only refreshes the name and
     * description; the user's own choices for each channel are kept by Android. Before Android 8
     * there are no channels: the system shows every push the same way and nothing is needed. */
    private void createPushChannel() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return;
        NotificationManager manager = getSystemService(NotificationManager.class);
        if (manager == null) return;
        createChannel(manager, R.string.push_channel_id, R.string.push_channel_name, R.string.push_channel_description);
        createChannel(manager, R.string.push_channel_plan_id, R.string.push_channel_plan_name,
            R.string.push_channel_plan_description);
        createChannel(manager, R.string.push_channel_progreso_id, R.string.push_channel_progreso_name,
            R.string.push_channel_progreso_description);
    }

    private void createChannel(NotificationManager manager, int id, int name, int description) {
        NotificationChannel channel = new NotificationChannel(getString(id), getString(name),
            NotificationManager.IMPORTANCE_HIGH);
        channel.setDescription(getString(description));
        channel.enableLights(true);
        channel.setLightColor(getColor(R.color.korex_amber));
        manager.createNotificationChannel(channel);
    }
}
