package com.fengxiling.player;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.CookieManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/** 应用内网页登录网易云（类似 NeriPlayer）：WebView 登录后自动抓 Cookie 回传后端。 */
public class NetEaseLoginActivity extends Activity {
    private WebView webView;
    private boolean submitted = false;

    private int dp(int v) {
        return (int) (v * getResources().getDisplayMetrics().density + 0.5f);
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.parseColor("#141220"));

        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setPadding(dp(8), dp(10), dp(8), dp(10));
        TextView back = new TextView(this);
        back.setText("← 返回");
        back.setTextColor(Color.WHITE);
        back.setTextSize(15);
        back.setPadding(dp(8), dp(8), dp(18), dp(8));
        back.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { finish(); }
        });
        TextView title = new TextView(this);
        title.setText("网易云音乐登录");
        title.setTextColor(Color.WHITE);
        title.setTextSize(15);
        title.setPadding(dp(4), dp(8), 0, dp(8));
        bar.addView(back);
        bar.addView(title);
        root.addView(bar);

        webView = new WebView(this);
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setUseWideViewPort(true);
        ws.setLoadWithOverviewMode(true);
        ws.setSupportZoom(true);
        ws.setUserAgentString("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 FengxilingApp/3.2.15");

        CookieManager cm = CookieManager.getInstance();
        cm.setAcceptCookie(true);
        cm.setAcceptThirdPartyCookies(webView, true);

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                String u = request.getUrl().toString();
                return !(u.startsWith("http://") || u.startsWith("https://"));
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                try {
                    String ck = CookieManager.getInstance().getCookie("https://music.163.com");
                    if (ck != null && ck.contains("MUSIC_U=")) {
                        submitCookie(ck);
                    }
                } catch (Exception ignored) {
                }
            }
        });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f);
        root.addView(webView, lp);
        setContentView(root);
        webView.loadUrl("https://music.163.com/login");
    }

    private void submitCookie(final String cookie) {
        if (submitted) return;
        submitted = true;
        new Thread(new Runnable() {
            @Override public void run() {
                try {
                    URL u = new URL("http://127.0.0.1:8000/api/netease/cookie_login");
                    HttpURLConnection conn = (HttpURLConnection) u.openConnection();
                    conn.setRequestMethod("POST");
                    conn.setConnectTimeout(8000);
                    conn.setReadTimeout(8000);
                    conn.setDoOutput(true);
                    conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                    String body = "{\"cookie\":" + JSONObject.quote(cookie) + "}";
                    OutputStream os = conn.getOutputStream();
                    os.write(body.getBytes(StandardCharsets.UTF_8));
                    os.flush();
                    os.close();
                    int code = conn.getResponseCode();
                    conn.disconnect();
                    if (code == 200) {
                        runOnUiThread(new Runnable() {
                            @Override public void run() {
                                Toast.makeText(NetEaseLoginActivity.this, "网易云登录成功", Toast.LENGTH_SHORT).show();
                                finish();
                            }
                        });
                    } else {
                        submitted = false;
                    }
                } catch (Exception e) {
                    submitted = false;
                }
            }
        }).start();
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) webView.goBack();
        else super.onBackPressed();
    }
}
