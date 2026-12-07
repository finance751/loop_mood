package shop.loopyourmood.tv;

import android.app.Activity;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.view.View;
import android.view.WindowManager;
import android.webkit.*;
import java.util.Locale;

/** Одна страница на весь экран: экран не гаснет, пульт передаётся странице, без сети повторяем попытку. */
public class MainActivity extends Activity {
    private static final String HOME = "https://finance751.github.io/loop_mood/";
    private static final String OFFLINE = "<body style='margin:0;background:#1b1b1b;color:#FCF8F0;font:32px sans-serif;display:grid;place-items:center;height:100vh'>Нет связи. Пробую ещё раз</body>";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private WebView web;
    private Voice voice;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        voice = new Voice();
        open();
    }

    private void open() {
        web = new WebView(this);
        web.setBackgroundColor(0xFF1B1B1B);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(true);
        s.setTextZoom(100);
        s.setAllowFileAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.addJavascriptInterface(voice, "LMVoice");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                return !("https".equals(u.getScheme()) && "finance751.github.io".equals(u.getHost()));
            }
            @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) { if (r.isForMainFrame()) retry(v); }
            @Override public void onReceivedHttpError(WebView v, WebResourceRequest r, WebResourceResponse e) { if (r.isForMainFrame()) retry(v); }
            @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
                handler.removeCallbacksAndMessages(null);
                v.destroy();
                if (v == web) { web = null; if (!isFinishing()) open(); }
                return true;
            }
        });
        setContentView(web);
        web.requestFocus();
        web.loadUrl(HOME);
    }

    private void retry(WebView v) {
        v.loadDataWithBaseURL(null, OFFLINE, "text/html", "utf-8", null);
        handler.removeCallbacksAndMessages(null);
        handler.postDelayed(() -> { if (web == v) v.loadUrl(HOME); }, 15000);
    }

    @Override public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }
    @Override protected void onPause() { voice.stop(); if (web != null) web.onPause(); super.onPause(); }
    @Override protected void onResume() { super.onResume(); if (web != null) { web.onResume(); web.requestFocus(); } }
    @Override protected void onDestroy() { voice.close(); handler.removeCallbacksAndMessages(null); if (web != null) { web.destroy(); web = null; } super.onDestroy(); }

    /** Голос телевизора: страница передаёт только текст. */
    private final class Voice implements TextToSpeech.OnInitListener {
        private final TextToSpeech tts = new TextToSpeech(MainActivity.this, this);
        private volatile int state = 0; // 0 запускается, 1 готов, 2 нет русского голоса
        private String waiting;

        @Override public void onInit(int status) {
            handler.post(() -> {
                boolean ok = status == TextToSpeech.SUCCESS && tts.setLanguage(new Locale("ru", "RU")) >= TextToSpeech.LANG_AVAILABLE;
                if (ok) female();
                state = ok ? 1 : 2;
                if (ok && waiting != null) speak(waiting);
                waiting = null;
            });
        }
        /** Приятный женский голос, если на телевизоре есть выбор. */
        private void female() {
            try {
                for (String name : new String[]{"ru-ru-x-dfc-local", "ru-ru-x-ruc-local", "ru-ru-x-rue-local"})
                    for (android.speech.tts.Voice v : tts.getVoices())
                        if (v.getName().equals(name) && !v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) { tts.setVoice(v); return; }
            } catch (RuntimeException e) { /* остаётся голос по умолчанию */ }
        }
        private void speak(String text) { tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "lm"); }
        @JavascriptInterface public int state() { return state; }
        @JavascriptInterface public boolean busy() { return state == 1 && tts.isSpeaking(); }
        @JavascriptInterface public void say(String text) {
            if (text == null || text.length() > 3900) return;
            runOnUiThread(() -> { if (state == 1) speak(text); else if (state == 0) waiting = text; });
        }
        @JavascriptInterface public void stop() { runOnUiThread(() -> { waiting = null; if (state == 1) tts.stop(); }); }
        void close() { state = 2; tts.shutdown(); }
    }
}
