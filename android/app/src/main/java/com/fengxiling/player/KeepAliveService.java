package com.fengxiling.player;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

/** 音乐保活：前台服务 + 部分唤醒锁，防止切后台/息屏后播放被系统杀掉。 */
public class KeepAliveService extends Service {
    private static final String CHANNEL_ID = "fxl_keepalive";
    private static final int NOTIFY_ID = 1001;
    private PowerManager.WakeLock wakeLock;

    @Override
    public void onCreate() {
        super.onCreate();
        try {
            NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
            if (Build.VERSION.SDK_INT >= 26) {
                NotificationChannel ch = new NotificationChannel(
                        CHANNEL_ID, "音乐保活", NotificationManager.IMPORTANCE_LOW);
                ch.setShowBadge(false);
                ch.enableLights(false);
                ch.enableVibration(false);
                ch.setSound(null, null);
                if (nm != null) nm.createNotificationChannel(ch);
            }
            Notification.Builder nb = Build.VERSION.SDK_INT >= 26
                    ? new Notification.Builder(this, CHANNEL_ID)
                    : new Notification.Builder(this);
            nb.setContentTitle("枫溪铃音乐播放器")
                    .setContentText("音乐保活运行中")
                    .setSmallIcon(R.drawable.ic_launcher)
                    .setOngoing(true)
                    .setOnlyAlertOnce(true);
            startForeground(NOTIFY_ID, nb.build());
        } catch (Exception e) {
            android.util.Log.w("Fengxiling", "startForeground failed", e);
        }
        try {
            PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
            if (pm != null) {
                wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "fengxiling:keepalive");
                wakeLock.setReferenceCounted(false);
                wakeLock.acquire();
            }
        } catch (Exception e) {
            android.util.Log.w("Fengxiling", "wakelock failed", e);
        }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        return START_STICKY;
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public void onDestroy() {
        try {
            if (wakeLock != null && wakeLock.isHeld()) wakeLock.release();
        } catch (Exception ignored) {
        }
        super.onDestroy();
    }
}
