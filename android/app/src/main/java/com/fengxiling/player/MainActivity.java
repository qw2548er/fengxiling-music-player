package com.fengxiling.player;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.graphics.drawable.ColorDrawable;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.JavascriptInterface;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.TextView;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.List;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

public class MainActivity extends Activity {
    private static final String SERVER_URL = "http://127.0.0.1:8000/index.html";
    private static final String BUNDLE_VERSION = "3.2.16-embed-1";
    private static final int REQ_PERMS = 1001;
    private static final int REQ_FILE = 2001;
    private static final int REQ_ALL_FILES = 2002;

    private WebView webView;
    private TextView statusView;
    private ValueCallback<Uri[]> filePathCallback;
    private volatile boolean bootStarted = false;
    private boolean askedAllFiles = false;
    private int safeTop = 0, safeLeft = 0, safeRight = 0, safeBottom = 0;
    private boolean pageLoaded = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setupEdgeToEdge();
        buildUi();
        installInsetsListener();
        hideStatusBar();
        startKeepAlive();
        requestRuntimePermissions();

        if (Build.VERSION.SDK_INT >= 30 && !Environment.isExternalStorageManager()) {
            askedAllFiles = true;
            new AlertDialog.Builder(this)
                    .setTitle("需要文件访问权限")
                    .setMessage("用于扫描手机里的音乐/视频（例如 Download/music-player/music）。\n点击「去授权」，打开「所有文件访问」开关后返回即可。")
                    .setPositiveButton("去授权", (d, w) -> openAllFilesSettings())
                    .setNegativeButton("跳过", (d, w) -> startBoot())
                    .setCancelable(false)
                    .show();
        } else {
            startBoot();
        }
    }

    private void buildUi() {
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#0f0f1e"));

        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor("#0f0f1e"));
        webView.setVisibility(View.GONE);
        root.addView(webView, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        statusView = new TextView(this);
        statusView.setText("枫溪铃音乐播放器\n正在启动本地引擎…");
        statusView.setTextColor(Color.WHITE);
        statusView.setTextSize(16);
        statusView.setGravity(Gravity.CENTER);
        statusView.setPadding(48, 48, 48, 48);
        root.addView(statusView, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        setContentView(root);
        setupWebView();
    }

    private void setupWebView() {
        WebSettings s = webView.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowContentAccess(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(false);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setTextZoom(100);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        s.setUserAgentString(s.getUserAgentString() + " FengxilingApp/3.2.16");

        webView.addJavascriptInterface(new Object() {
            @JavascriptInterface
            public void openNeteaseLogin() {
                runOnUiThread(new Runnable() {
                    @Override public void run() {
                        try {
                            startActivity(new Intent(MainActivity.this, NetEaseLoginActivity.class));
                        } catch (Exception e) {
                            android.util.Log.w("Fengxiling", "open netease login failed", e);
                        }
                    }
                });
            }
        }, "FxlNative");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String host = uri.getHost();
                int port = uri.getPort();
                if (("127.0.0.1".equals(host) || "localhost".equals(host)) && port == 8000) {
                    return false;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ignored) {
                }
                return true;
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                pageLoaded = true;
                applySafeAreaCss();
                statusView.setVisibility(View.GONE);
                webView.setVisibility(View.VISIBLE);
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request != null && request.isForMainFrame()) {
                    showStatus("无法连接本地播放器服务\n" + (error != null ? error.getDescription() : ""));
                }
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> {
                    try {
                        request.grant(request.getResources());
                    } catch (Exception ignored) {
                    }
                });
            }

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback,
                                             FileChooserParams params) {
                if (filePathCallback != null) {
                    filePathCallback.onReceiveValue(null);
                }
                filePathCallback = callback;
                try {
                    Intent intent = new Intent(Intent.ACTION_GET_CONTENT);
                    intent.addCategory(Intent.CATEGORY_OPENABLE);
                    intent.setType("*/*");
                    startActivityForResult(Intent.createChooser(intent, "选择文件"), REQ_FILE);
                } catch (Exception e) {
                    filePathCallback = null;
                    callback.onReceiveValue(null);
                    return false;
                }
                return true;
            }
        });
    }

    private void startKeepAlive() {
        try {
            Intent i = new Intent(this, KeepAliveService.class);
            if (Build.VERSION.SDK_INT >= 26) {
                startForegroundService(i);
            } else {
                startService(i);
            }
        } catch (Exception e) {
            android.util.Log.w("Fengxiling", "start keepalive failed", e);
        }
    }

    private void hideStatusBar() {
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController c = w.getInsetsController();
            if (c != null) {
                c.setSystemBarsBehavior(
                        WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                c.hide(WindowInsets.Type.statusBars());
            }
        } else {
            View decor = w.getDecorView();
            int flags = decor.getSystemUiVisibility();
            flags |= View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY;
            decor.setSystemUiVisibility(flags);
        }
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) hideStatusBar();
    }

    private void setupEdgeToEdge() {
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 30) {
            w.setDecorFitsSystemWindows(false);
        } else {
            w.getDecorView().setSystemUiVisibility(
                    View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                            | View.SYSTEM_UI_FLAG_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
        }
        w.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        w.setStatusBarColor(Color.TRANSPARENT);
        w.setNavigationBarColor(Color.TRANSPARENT);
        if (Build.VERSION.SDK_INT >= 29) {
            w.setStatusBarContrastEnforced(false);
            w.setNavigationBarContrastEnforced(false);
        }
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams lp = w.getAttributes();
            if (Build.VERSION.SDK_INT >= 30) {
                lp.layoutInDisplayCutoutMode =
                        WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS;
            } else {
                lp.layoutInDisplayCutoutMode =
                        WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            }
            w.setAttributes(lp);
        }
        w.setBackgroundDrawable(new ColorDrawable(Color.parseColor("#0f0f1e")));
    }

    private void installInsetsListener() {
        getWindow().getDecorView().setOnApplyWindowInsetsListener((v, insets) -> {
            int top, left, right, bottom;
            if (Build.VERSION.SDK_INT >= 30) {
                Insets i = insets.getInsets(
                        WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                // 状态栏已隐藏：顶部不再留空，内容直接顶到屏幕上边缘
                top = 0;
                left = i.left;
                right = i.right;
                bottom = i.bottom;
            } else {
                top = insets.getSystemWindowInsetTop();
                left = insets.getSystemWindowInsetLeft();
                right = insets.getSystemWindowInsetRight();
                bottom = insets.getSystemWindowInsetBottom();
                if (Build.VERSION.SDK_INT >= 28 && insets.getDisplayCutout() != null) {
                    top = Math.max(top, insets.getDisplayCutout().getSafeInsetTop());
                    left = Math.max(left, insets.getDisplayCutout().getSafeInsetLeft());
                    right = Math.max(right, insets.getDisplayCutout().getSafeInsetRight());
                    bottom = Math.max(bottom, insets.getDisplayCutout().getSafeInsetBottom());
                }
            }
            float density = getResources().getDisplayMetrics().density;
            if (density <= 0) density = 1f;
            safeTop = Math.round(top / density);
            safeLeft = Math.round(left / density);
            safeRight = Math.round(right / density);
            safeBottom = Math.round(bottom / density);
            applySafeAreaCss();
            return insets;
        });
        getWindow().getDecorView().requestApplyInsets();
    }

    private void applySafeAreaCss() {
        if (webView == null || !pageLoaded) return;
        final String js = "window.fxlSetSafeArea&&window.fxlSetSafeArea("
                + safeTop + "," + safeLeft + "," + safeRight + "," + safeBottom + ");";
        webView.post(() -> {
            try {
                webView.evaluateJavascript(js, null);
            } catch (Exception ignored) {
            }
        });
    }

    private void showStatus(String text) {
        statusView.setText(text);
        statusView.setVisibility(View.VISIBLE);
        webView.setVisibility(View.GONE);
    }

    private void openAllFilesSettings() {
        try {
            Intent i = new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION);
            i.setData(Uri.parse("package:" + getPackageName()));
            startActivityForResult(i, REQ_ALL_FILES);
        } catch (Exception e) {
            try {
                startActivity(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION));
            } catch (Exception ignored) {
                startBoot();
            }
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        hideStatusBar();
        if (webView != null) {
            webView.evaluateJavascript(
                    "try{if(window.fxlNetRefresh)setTimeout(window.fxlNetRefresh,200)}catch(e){}", null);
        }
        if (askedAllFiles && !bootStarted && Build.VERSION.SDK_INT >= 30
                && Environment.isExternalStorageManager()) {
            startBoot();
        }
    }

    private void requestRuntimePermissions() {
        List<String> perms = new ArrayList<>();
        if (Build.VERSION.SDK_INT >= 33) {
            perms.add(Manifest.permission.READ_MEDIA_AUDIO);
        } else {
            perms.add(Manifest.permission.READ_EXTERNAL_STORAGE);
        }
        perms.add(Manifest.permission.RECORD_AUDIO);
        if (Build.VERSION.SDK_INT >= 33) {
            perms.add(Manifest.permission.POST_NOTIFICATIONS);
        }
        List<String> need = new ArrayList<>();
        for (String p : perms) {
            if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) {
                need.add(p);
            }
        }
        if (!need.isEmpty()) {
            requestPermissions(need.toArray(new String[0]), REQ_PERMS);
        }
    }

    private void startBoot() {
        if (bootStarted) return;
        bootStarted = true;
        try {
            if (!Python.isStarted()) {
                Python.start(new AndroidPlatform(getApplicationContext()));
            }
        } catch (Throwable t) {
            android.util.Log.e("Fengxiling", "Python.start failed", t);
            setStatusOnUi("Python 运行时启动失败：\n" + t);
            return;
        }
        new Thread(() -> {
            try {
                setStatusOnUi("正在解压内置播放器文件…");
                File playerDir = extractBundle();
                setStatusOnUi("正在启动本地引擎…");
                Python.getInstance().getModule("android_boot")
                        .callAttr("boot", playerDir.getAbsolutePath());
                setStatusOnUi("正在等待本地服务就绪…");
                if (!waitForServer(60000)) {
                    setStatusOnUi("本地服务启动超时");
                    return;
                }
                runOnUiThread(() -> {
                    statusView.setText("正在加载页面…");
                    webView.loadUrl(SERVER_URL);
                });
            } catch (Throwable t) {
                android.util.Log.e("Fengxiling", "boot failed", t);
                setStatusOnUi("启动失败：\n" + t);
            }
        }, "fengxiling-boot").start();
    }

    private void setStatusOnUi(String text) {
        runOnUiThread(() -> {
            statusView.setText("枫溪铃音乐播放器\n" + text);
        });
    }

    private boolean waitForServer(long timeoutMs) {
        long end = System.currentTimeMillis() + timeoutMs;
        while (System.currentTimeMillis() < end) {
            HttpURLConnection conn = null;
            try {
                URL url = new URL("http://127.0.0.1:8000/index.html");
                conn = (HttpURLConnection) url.openConnection();
                conn.setConnectTimeout(1000);
                conn.setReadTimeout(1000);
                conn.setRequestMethod("GET");
                int code = conn.getResponseCode();
                if (code == 200) return true;
            } catch (Exception ignored) {
            } finally {
                if (conn != null) conn.disconnect();
            }
            try {
                Thread.sleep(500);
            } catch (InterruptedException ignored) {
                return false;
            }
        }
        return false;
    }

    private File extractBundle() throws Exception {
        File target = new File(getFilesDir(), "player");
        File marker = new File(target, ".bundle_version");
        if (marker.isFile() && BUNDLE_VERSION.equals(readText(marker))) {
            return target;
        }
        // 升级时保留用户数据（网易云登录 Cookie / AI Token / 数据文件）
        File dataDir = new File(target, "data");
        File dataBackup = new File(getFilesDir(), "player_data_preserve");
        deleteRecursive(dataBackup);
        boolean preservedData = false;
        if (dataDir.isDirectory()) {
            if (!dataDir.renameTo(dataBackup)) {
                try {
                    copyDir(dataDir, dataBackup);
                    preservedData = true;
                } catch (Exception ignored) {
                }
            } else {
                preservedData = true;
            }
        }
        deleteRecursive(target);
        if (!target.mkdirs() && !target.isDirectory()) {
            throw new Exception("无法创建目录: " + target);
        }
        try (InputStream is = getAssets().open("player_bundle.zip");
             ZipInputStream zis = new ZipInputStream(is)) {
            ZipEntry ze;
            byte[] buf = new byte[8192];
            while ((ze = zis.getNextEntry()) != null) {
                String name = ze.getName();
                File out = new File(target, name);
                String canonical = out.getCanonicalPath();
                if (!canonical.startsWith(target.getCanonicalPath() + File.separator)
                        && !canonical.equals(target.getCanonicalPath())) {
                    continue;
                }
                if (ze.isDirectory()) {
                    out.mkdirs();
                } else {
                    File parent = out.getParentFile();
                    if (parent != null && !parent.exists()) parent.mkdirs();
                    try (OutputStream os = new FileOutputStream(out)) {
                        int n;
                        while ((n = zis.read(buf)) > 0) {
                            os.write(buf, 0, n);
                        }
                    }
                }
                zis.closeEntry();
            }
        }
        if (preservedData && dataBackup.isDirectory()) {
            File newData = new File(target, "data");
            if (newData.exists()) deleteRecursive(newData);
            if (!dataBackup.renameTo(newData)) {
                try {
                    copyDir(dataBackup, newData);
                } catch (Exception ignored) {
                }
                deleteRecursive(dataBackup);
            }
        }
        try (FileOutputStream fos = new FileOutputStream(marker)) {
            fos.write(BUNDLE_VERSION.getBytes("UTF-8"));
        }
        return target;
    }

    private String readText(File f) {
        try (InputStream is = new java.io.FileInputStream(f)) {
            java.io.ByteArrayOutputStream bos = new java.io.ByteArrayOutputStream();
            byte[] buf = new byte[1024];
            int n;
            while ((n = is.read(buf)) > 0) bos.write(buf, 0, n);
            return new String(bos.toByteArray(), "UTF-8");
        } catch (Exception e) {
            return "";
        }
    }

    private void copyDir(File src, File dst) throws Exception {
        if (src == null || !src.exists()) return;
        if (src.isDirectory()) {
            if (!dst.exists() && !dst.mkdirs()) {
                throw new Exception("无法创建目录: " + dst);
            }
            File[] children = src.listFiles();
            if (children != null) {
                for (File c : children) copyDir(c, new File(dst, c.getName()));
            }
        } else {
            File parent = dst.getParentFile();
            if (parent != null && !parent.exists()) parent.mkdirs();
            try (InputStream in = new java.io.FileInputStream(src);
                 OutputStream out = new FileOutputStream(dst)) {
                byte[] buf = new byte[8192];
                int n;
                while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            }
        }
    }

    private void deleteRecursive(File f) {
        if (f == null || !f.exists()) return;
        File[] children = f.listFiles();
        if (children != null) {
            for (File c : children) deleteRecursive(c);
        }
        f.delete();
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_FILE) {
            if (filePathCallback != null) {
                Uri[] results = null;
                if (resultCode == RESULT_OK && data != null && data.getData() != null) {
                    results = new Uri[]{data.getData()};
                }
                filePathCallback.onReceiveValue(results);
                filePathCallback = null;
            }
        } else if (requestCode == REQ_ALL_FILES) {
            if (!bootStarted) startBoot();
        }
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            try {
                webView.destroy();
            } catch (Exception ignored) {
            }
        }
        super.onDestroy();
    }
}
