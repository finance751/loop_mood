package shop.loopyourmood.tv;

import android.app.Activity;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.WindowManager;
import android.webkit.*;

/** Одна страница на весь экран: экран не гаснет, пульт передаётся странице, без сети повторяем попытку. */
public class MainActivity extends Activity {
    private static final String HOME = "https://finance751.github.io/loop_mood/";
    private static final String OFFLINE = "<body style='margin:0;background:#1b1b1b;color:#FCF8F0;font:32px sans-serif;display:grid;place-items:center;height:100vh'>Нет связи. Пробую ещё раз</body>";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private WebView web;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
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
    @Override protected void onPause() { if (web != null) web.onPause(); super.onPause(); }
    @Override protected void onResume() { super.onResume(); if (web != null) { web.onResume(); web.requestFocus(); } }
    @Override protected void onDestroy() { handler.removeCallbacksAndMessages(null); if (web != null) { web.destroy(); web = null; } super.onDestroy(); }
}
