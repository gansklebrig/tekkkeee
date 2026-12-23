package de.tekk.maschine;

import android.app.Activity;
import android.content.Intent;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Process;
import android.os.SystemClock;
import android.util.Log;
import android.view.View;
import android.view.WindowManager;
import android.webkit.ConsoleMessage;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

/**
 * Tekk-Maschine für Android – die Hülle.
 *
 * Die ganze App (Oberfläche, Klang-Kern als WebAssembly, Würfel, Klänge) liegt im Paket unter assets/www und läuft in
 * einer Web-Ansicht. Diese Klasse liefert die Dateien unter einer festen, nur gedachten Adresse aus (nichts davon geht
 * ins Netz), hält den Bildschirm wach, reicht die Zurück-Taste weiter und schreibt/liest Projekt-Dateien.
 */
public class MainActivity extends Activity {

    private static final String TAG = "Tekk";
    private static final String HOST = "tekk.maschine";
    private static final String START = "https://" + HOST + "/index.html";
    private static final int DATEI_SCHREIBEN = 1;
    private static final int DATEI_LESEN = 2;
    private static final int GRENZE_BYTES = 8 * 1024 * 1024;

    private WebView web;
    private String wartenderText;
    private Aktualisierer update;
    private volatile boolean spielt;                  // meldet die Seite bei jedem Wechsel (kern.js, zustand)
    private boolean sichtbar;
    private final Handler uhr = new Handler(Looper.getMainLooper());
    private final Runnable dienstAus = new Runnable() {
        @Override
        public void run() {
            if (!spielt) Weiterspielen.aus(MainActivity.this);
        }
    };
    private long erzeugtUm;                           // Start-Messung: wann onCreate begann (Uhr seit Gerätestart)

    @Override
    protected void onCreate(Bundle zustand) {
        erzeugtUm = SystemClock.elapsedRealtime();
        super.onCreate(zustand);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        setVolumeControlStream(AudioManager.STREAM_MUSIC);

        web = new WebView(this);
        web.setBackgroundColor(0xFF0B0908);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setHorizontalScrollBarEnabled(false);
        web.setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_IMPORTANT, false);     // der Ton-Prozess bleibt auch unsichtbar wichtig
        setContentView(web);
        Weiterspielen.anhalten = new Runnable() {
            @Override
            public void run() {
                rufen("window.tekkStopp && window.tekkStopp()");
            }
        };

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportZoom(false);
        s.setTextZoom(100);

        update = new Aktualisierer(this);
        update.melderSetzen(new Aktualisierer.Melder() {
            @Override
            public void stand(String json) {
                rufen("window.tekkUpdate && window.tekkUpdate(" + json + ")");
            }
        });
        web.addJavascriptInterface(new Bruecke(), "Android");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView ansicht, WebResourceRequest anfrage) {
                Uri adresse = anfrage.getUrl();
                if (HOST.equals(adresse.getHost())) {
                    return ausPaket(adresse.getPath());
                }
                if ("api.github.com".equals(adresse.getHost()) && "https".equals(adresse.getScheme())) {
                    return null;                      // einzige Ausnahme: Bewertungen hochladen (nur wenn im Menü ein Schlüssel eingetragen ist)
                }
                return fehlt();                       // alles andere bleibt draußen: die App lädt nichts aus dem Netz
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView ansicht, WebResourceRequest anfrage) {
                return !HOST.equals(anfrage.getUrl().getHost());
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(ConsoleMessage m) {
                Log.i(TAG, m.message() + " (" + m.sourceId() + ":" + m.lineNumber() + ")");
                return true;
            }
        });

        if (zustand == null) {
            web.loadUrl(START);
        } else {
            web.restoreState(zustand);
            if (web.getUrl() == null) {
                web.loadUrl(START);
            }
        }
    }

    // ------------------------------------------------------------------ Dateien aus dem Paket

    private static String art(String pfad) {
        String p = pfad.toLowerCase();
        if (p.endsWith(".html")) return "text/html";
        if (p.endsWith(".js") || p.endsWith(".mjs")) return "text/javascript";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".json")) return "application/json";
        if (p.endsWith(".wasm")) return "application/wasm";
        if (p.endsWith(".opus") || p.endsWith(".ogg")) return "audio/ogg";
        if (p.endsWith(".zip")) return "application/zip";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".py") || p.endsWith(".txt")) return "text/plain";
        return "application/octet-stream";
    }

    private static boolean istText(String art) {
        return art.startsWith("text/") || art.equals("application/json") || art.equals("image/svg+xml");
    }

    private WebResourceResponse ausPaket(String pfad) {
        if (pfad == null || pfad.isEmpty() || pfad.equals("/")) {
            pfad = "/index.html";
        }
        if (pfad.contains("..")) {
            return fehlt();
        }
        try {
            InputStream strom = getAssets().open("www" + pfad);
            String art = art(pfad);
            Map<String, String> kopf = new HashMap<>();
            kopf.put("Cache-Control", "no-cache");
            kopf.put("Access-Control-Allow-Origin", "*");
            return new WebResourceResponse(art, istText(art) ? "utf-8" : null, 200, "OK", kopf, strom);
        } catch (IOException e) {
            Log.w(TAG, "fehlt im Paket: " + pfad);
            return fehlt();
        }
    }

    private static WebResourceResponse fehlt() {
        return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", new HashMap<String, String>(),
                new ByteArrayInputStream(new byte[0]));
    }

    // ------------------------------------------------------------------ Bildschirm, Zurück-Taste, Pause

    @Override
    public void onWindowFocusChanged(boolean vorn) {
        super.onWindowFocusChanged(vorn);
        if (vorn) {                                   // obere Leiste (Uhr, Akku) ausblenden – jede Zeile Platz zählt
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
        }
    }

    @Override
    public void onBackPressed() {
        // erst darf die App selbst zurückgehen (Blatt schließen, zurück zum Raster); sonst in den Hintergrund – die Musik läuft weiter
        web.evaluateJavascript("(window.tekkZurueck && window.tekkZurueck()) ? 1 : 0", new ValueCallback<String>() {
            @Override
            public void onReceiveValue(String antwort) {
                if (!"1".equals(antwort)) {
                    moveTaskToBack(true);
                }
            }
        });
    }

    @Override
    protected void onResume() {
        super.onResume();
        sichtbar = true;
        dienstPruefen();
        Aktualisierer.sichtbar = true;
        update.altesWegraeumen();
        update.suchen(true);                          // still, höchstens alle 6 Stunden; im WLAN wird schon vorgeladen
    }

    @Override
    protected void onPause() {
        super.onPause();
        sichtbar = false;
        Aktualisierer.sichtbar = false;
        web.evaluateJavascript("window.sichern && window.sichern(true)", null);   // Stand festhalten, falls Android die App beendet
    }

    @Override
    protected void onSaveInstanceState(Bundle zustand) {
        super.onSaveInstanceState(zustand);
        web.saveState(zustand);
    }

    @Override
    protected void onDestroy() {
        uhr.removeCallbacks(dienstAus);
        Weiterspielen.anhalten = null;
        Weiterspielen.aus(this);
        if (web != null) {
            web.destroy();
        }
        super.onDestroy();
    }

    // ------------------------------------------------------------------ Weiterspielen im Hintergrund (ab 1.79)

    /**
     * Läuft Musik, läuft auch der Dienst. Gestartet wird er schon beim Abspielen und nicht erst beim Verlassen der App – aus
     * dem Hintergrund erlaubt Android es nicht mehr. Aus geht er erst nach 20 s Stille: Baut der Ton-Wächter den Ton-Weg neu
     * auf, steht die Musik kurz, und ein beendeter Dienst käme im Hintergrund nicht wieder.
     */
    private void dienstPruefen() {
        uhr.removeCallbacks(dienstAus);
        if (!spielt) {
            uhr.postDelayed(dienstAus, 20000);
        } else if (sichtbar) {
            Weiterspielen.an(this);
        }
    }

    // ------------------------------------------------------------------ Projekt-Dateien sichern und laden

    private void rufen(final String js) {
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                web.evaluateJavascript(js, null);
            }
        });
    }

    private final class Bruecke {
        /**
         * Start-Messung (Menü ganz unten „Start: …“ und im Bewertungs-Bericht): Millisekunden vom Start des App-Prozesses
         * und vom Beginn von onCreate bis zu diesem Aufruf – die Seite ruft ihn in ihrer allerersten Zeile.
         */
        @JavascriptInterface
        public String startZeiten() {
            long jetzt = SystemClock.elapsedRealtime();
            return "{\"prozess\":" + (jetzt - Process.getStartElapsedRealtime()) + ",\"erzeugt\":" + (jetzt - erzeugtUm) + "}";
        }

        // ---- Musik läuft / steht ----
        @JavascriptInterface
        public void spielt(boolean an) {
            spielt = an;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    dienstPruefen();
                }
            });
        }

        // ---- Update (Menü → Update) ----
        @JavascriptInterface
        public String updateStand() {
            return update.stand();
        }

        @JavascriptInterface
        public void updateSuchen() {
            update.suchen(false);
        }

        @JavascriptInterface
        public void updateStarten() {
            update.aktualisieren();                   // lädt und legt die Fassung in „Downloads“ – installiert wird vom System
        }

        @JavascriptInterface
        public void downloadsOeffnen() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Aktualisierer.downloadsOeffnen(MainActivity.this);
                }
            });
        }

        @JavascriptInterface
        public void updateAufraeumen() {
            update.aufraeumen();
        }

        @JavascriptInterface
        public void updateEinstellen(String was, boolean an) {
            update.einstellen(was, an);
        }

        @JavascriptInterface
        public void speichern(final String name, final String text) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    wartenderText = text;
                    Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                    i.addCategory(Intent.CATEGORY_OPENABLE);
                    i.setType("application/json");
                    i.putExtra(Intent.EXTRA_TITLE, name);
                    try {
                        startActivityForResult(i, DATEI_SCHREIBEN);
                    } catch (RuntimeException e) {
                        rufen("window.tekkGesichert && window.tekkGesichert(false)");
                    }
                }
            });
        }

        @JavascriptInterface
        public void oeffnen() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    i.addCategory(Intent.CATEGORY_OPENABLE);
                    i.setType("*/*");
                    try {
                        startActivityForResult(i, DATEI_LESEN);
                    } catch (RuntimeException e) {
                        rufen("window.melde && window.melde('Auf diesem Gerät lässt sich keine Datei auswählen', 3)");
                    }
                }
            });
        }
    }

    @Override
    protected void onActivityResult(int anfrage, int ergebnis, Intent daten) {
        super.onActivityResult(anfrage, ergebnis, daten);
        Uri ziel = daten == null ? null : daten.getData();
        if (ergebnis != RESULT_OK || ziel == null) {
            wartenderText = null;
            return;
        }
        if (anfrage == DATEI_SCHREIBEN) {
            boolean ok = false;
            String text = wartenderText;
            wartenderText = null;
            if (text != null) {
                try (OutputStream raus = getContentResolver().openOutputStream(ziel)) {
                    if (raus != null) {
                        raus.write(text.getBytes(StandardCharsets.UTF_8));
                        ok = true;
                    }
                } catch (IOException | RuntimeException e) {
                    Log.w(TAG, "Datei schreiben: " + e);
                }
            }
            rufen("window.tekkGesichert && window.tekkGesichert(" + ok + ")");
        } else if (anfrage == DATEI_LESEN) {
            String text = null;
            try (InputStream rein = getContentResolver().openInputStream(ziel)) {
                if (rein != null) {
                    ByteArrayOutputStream puffer = new ByteArrayOutputStream();
                    byte[] stueck = new byte[16384];
                    int n;
                    while ((n = rein.read(stueck)) > 0 && puffer.size() < GRENZE_BYTES) {
                        puffer.write(stueck, 0, n);
                    }
                    text = new String(puffer.toByteArray(), StandardCharsets.UTF_8);
                }
            } catch (IOException | RuntimeException e) {
                Log.w(TAG, "Datei lesen: " + e);
            }
            if (text == null) {
                rufen("window.melde && window.melde('Die Datei lässt sich nicht lesen', 3)");
            } else {
                rufen("window.tekkImport && window.tekkImport(" + JSONObject.quote(text) + ")");
            }
        }
    }
}
