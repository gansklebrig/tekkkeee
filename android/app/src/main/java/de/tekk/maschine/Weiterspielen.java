package de.tekk.maschine;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.util.Log;

/**
 * Hält die App am Leben, solange Musik läuft (ab 1.79).
 *
 * Ohne einen Dienst im Vordergrund friert Android eine App ein, die man verlassen hat – nach ein, zwei Minuten verstummt die
 * Musik und läuft erst beim Öffnen weiter. Dieser Dienst tut selbst nichts: Der Ton kommt weiter aus der Web-Ansicht.
 *
 * Mit Absicht KEIN Musikplayer im Sinn von Android: keine MediaSession, kein Audio-Fokus. Sonst würden Hörbuch, Podcast und
 * Tekk-Maschine sich gegenseitig anhalten – der Nutzer will sie zusammen hören. tests/erlaubnis_test.py wacht darüber.
 */
public class Weiterspielen extends Service {

    static final String STOPP = "de.tekk.maschine.STOPP";
    private static final String KANAL = "spielt";
    private static final int NUMMER = 1;

    /** wird von der Oberfläche gesetzt: hält die Musik an, wenn in der Benachrichtigung „Stopp“ getippt wird */
    static volatile Runnable anhalten;
    static volatile boolean laeuft;

    private PowerManager.WakeLock wach;

    /** Nur aufrufen, solange die App zu sehen ist – aus dem Hintergrund lässt Android keinen Dienst starten. */
    static void an(Context c) {
        if (laeuft) return;
        try {
            c.startService(new Intent(c, Weiterspielen.class));
        } catch (RuntimeException e) {
            Log.w("Tekk", "Weiterspielen: " + e);
        }
    }

    static void aus(Context c) {
        c.stopService(new Intent(c, Weiterspielen.class));
    }

    @Override
    public void onCreate() {
        super.onCreate();
        NotificationManager nm = getSystemService(NotificationManager.class);
        NotificationChannel k = new NotificationChannel(KANAL, "Musik läuft im Hintergrund", NotificationManager.IMPORTANCE_LOW);
        k.setShowBadge(false);
        nm.createNotificationChannel(k);
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                startForeground(NUMMER, meldung(), ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
            } else {
                startForeground(NUMMER, meldung());
            }
            laeuft = true;
        } catch (RuntimeException e) {                // gerade nicht erlaubt: beim nächsten Öffnen der App noch einmal
            Log.w("Tekk", "Weiterspielen: " + e);
            stopSelf();
            return;
        }
        PowerManager pm = getSystemService(PowerManager.class);
        wach = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "tekk:musik");     // Bildschirm aus: der Klang-Kern muss weiterrechnen
        wach.setReferenceCounted(false);
        wach.acquire();
    }

    private Notification meldung() {
        Intent auf = new Intent(this, MainActivity.class).setAction(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        Intent stopp = new Intent(this, Weiterspielen.class).setAction(STOPP);
        int fest = PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT;
        return new Notification.Builder(this, KANAL)
                .setSmallIcon(R.drawable.ic_tekk_spielt)
                .setContentTitle("Tekk-Maschine spielt")
                .setContentText("Antippen öffnet die App")
                .setContentIntent(PendingIntent.getActivity(this, 0, auf, fest))
                .addAction(new Notification.Action.Builder(null, "Stopp", PendingIntent.getService(this, 1, stopp, fest)).build())
                .setOngoing(true)
                .setShowWhen(false)
                .setColor(0xFFE8B04A)
                .build();
    }

    @Override
    public int onStartCommand(Intent auftrag, int merker, int nummer) {
        if (auftrag != null && STOPP.equals(auftrag.getAction())) {
            Runnable r = anhalten;
            if (r != null) r.run();
            stopSelf();
        }
        return START_NOT_STICKY;                      // ohne die Oberfläche gibt es keinen Ton: nach einem Abschuss nicht allein wiederkommen
    }

    @Override
    public void onDestroy() {
        laeuft = false;
        if (wach != null && wach.isHeld()) wach.release();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent i) {
        return null;
    }
}
