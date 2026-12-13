from pathlib import Path
root=Path(__file__).resolve().parent
app=root/'app_mojo'
p=app/'build.gradle'; s=p.read_text()
if 'RootEncoder:library:2.8.2' not in s: s=s.replace('dependencies {','dependencies {\n    implementation "com.github.pedroSG94.RootEncoder:library:2.8.2"',1)
p.write_text(s)
p=app/'src/main/AndroidManifest.xml'; s=p.read_text()
if 'FOREGROUND_SERVICE_MEDIA_PROJECTION' not in s: s=s.replace('<uses-permission android:name="android.permission.FOREGROUND_SERVICE" />','<uses-permission android:name="android.permission.FOREGROUND_SERVICE" />\n    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION" />')
if '.stream.StreamService' not in s:
    marker='        <activity\n            android:name=".MissingStorageActivity"'
    s=s.replace(marker,'        <service android:name=".stream.StreamService" android:exported="false" android:foregroundServiceType="mediaProjection" />\n\n'+marker,1)
p.write_text(s)
p=app/'src/main/res/values/headings_array.xml'; s=p.read_text()
if '@string/stream_menu_title' not in s: s=s.replace('<item>@string/mcl_option_customcontrol</item>','<item>@string/mcl_option_customcontrol</item>\n        <item>@string/stream_menu_title</item>')
p.write_text(s)
p=app/'src/main/res/values/strings.xml'; s=p.read_text()
if 'name="stream_menu_title"' not in s:
    s=s.replace('</resources>','''    <string name="stream_menu_title">TikTok Yayını</string>
    <string name="stream_dialog_title">TikTok canlı yayın ayarları</string>
    <string name="stream_server_url">RTMP sunucu adresi</string>
    <string name="stream_key">Yayın anahtarı</string>
    <string name="stream_overlay_text">Yayın yazısı (isteğe bağlı)</string>
    <string name="stream_start">Ekran yayınını başlat</string>
    <string name="stream_stop">Yayını durdur</string>
    <string name="stream_saved">Yayın ayarları kaydedildi</string>
    <string name="stream_started">Ekran yayını başlatılıyor…</string>
    <string name="stream_missing">RTMP sunucu adresi ve yayın anahtarı gerekli.</string>
    <string name="stream_permission_denied">Ekran paylaşımı izni verilmedi.</string>
    <string name="stream_notification">MojoLauncher canlı yayın</string>
</resources>''')
p.write_text(s)
sd=app/'src/main/java/git/artdeell/mojo/stream'; sd.mkdir(parents=True,exist_ok=True)
(sd/'StreamService.java').write_text('''package git.artdeell.mojo.stream;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.media.projection.MediaProjection;
import android.media.projection.MediaProjectionManager;
import android.os.Build;
import android.os.IBinder;
import android.util.Log;
import androidx.annotation.Nullable;
import androidx.core.app.NotificationCompat;
import com.pedro.common.ConnectChecker;
import com.pedro.encoder.input.sources.audio.MicrophoneSource;
import com.pedro.encoder.input.sources.video.NoVideoSource;
import com.pedro.encoder.input.sources.video.ScreenSource;
import com.pedro.library.generic.GenericStream;
import git.artdeell.mojo.R;

public class StreamService extends Service implements ConnectChecker {
  public static final String ACTION_START="mojo.stream.START", ACTION_STOP="mojo.stream.STOP";
  public static final String EXTRA_RESULT_CODE="result_code", EXTRA_RESULT_DATA="result_data", EXTRA_ENDPOINT="endpoint";
  private static final String CHANNEL="mojo_stream_channel"; private static final int NOTIFY_ID=73410;
  private GenericStream stream; private MediaProjection projection;
  @Override public void onCreate(){ super.onCreate(); if(Build.VERSION.SDK_INT>=26){ NotificationChannel c=new NotificationChannel(CHANNEL,"Canlı yayın",NotificationManager.IMPORTANCE_LOW); ((NotificationManager)getSystemService(NOTIFICATION_SERVICE)).createNotificationChannel(c); } }
  @Override public int onStartCommand(Intent intent,int flags,int startId){
    if(intent==null || ACTION_STOP.equals(intent.getAction())){ stopSelf(); return START_NOT_STICKY; }
    if(!ACTION_START.equals(intent.getAction())){ stopSelf(); return START_NOT_STICKY; }
    startForeground(NOTIFY_ID,notification("Yayın hazırlanıyor"));
    try {
      int code=intent.getIntExtra(EXTRA_RESULT_CODE,0); Intent data=intent.getParcelableExtra(EXTRA_RESULT_DATA); String endpoint=intent.getStringExtra(EXTRA_ENDPOINT);
      if(data==null || endpoint==null || endpoint.isEmpty()) throw new IllegalArgumentException("Yayın bilgileri eksik");
      MediaProjectionManager manager=(MediaProjectionManager)getSystemService(MEDIA_PROJECTION_SERVICE);
      projection=manager.getMediaProjection(code,data); if(projection==null) throw new IllegalStateException("Ekran paylaşımı başlatılamadı");
      stream=new GenericStream(this,this,new NoVideoSource(),new MicrophoneSource());
      stream.getGlInterface().setForceRender(true,20);
      if(!stream.prepareVideo(1280,720,2200000,30,2,0)) throw new IllegalStateException("Video kodlayıcı hazırlanamadı");
      if(!stream.prepareAudio(44100,true,128000,true,true)) throw new IllegalStateException("Ses kodlayıcı hazırlanamadı");
      stream.changeVideoSource(new ScreenSource(getApplicationContext(),projection)); stream.startStream(endpoint);
      ((NotificationManager)getSystemService(NOTIFICATION_SERVICE)).notify(NOTIFY_ID,notification("TikTok yayını aktif"));
    } catch(Throwable e){ Log.e("MojoStream","Yayın başlatılamadı",e); stopSelf(); }
    return START_NOT_STICKY;
  }
  private Notification notification(String message){ return new NotificationCompat.Builder(this,CHANNEL).setSmallIcon(R.drawable.notif_icon).setContentTitle(getString(R.string.stream_notification)).setContentText(message).setOngoing(true).build(); }
  @Override public void onDestroy(){ if(stream!=null){ try{stream.stopStream();stream.release();}catch(Throwable ignored){} stream=null;} if(projection!=null){try{projection.stop();}catch(Throwable ignored){} projection=null;} stopForeground(true); super.onDestroy(); }
  @Nullable @Override public IBinder onBind(Intent intent){return null;}
  @Override public void onConnectionStarted(String url){Log.i("MojoStream","Bağlanıyor: "+url);}
  @Override public void onConnectionSuccess(){Log.i("MojoStream","Bağlandı");}
  @Override public void onNewBitrate(long bitrate){}
  @Override public void onConnectionFailed(String reason){Log.e("MojoStream","Bağlantı hatası: "+reason);stopSelf();}
  @Override public void onDisconnect(){Log.i("MojoStream","Bağlantı kesildi");}
  @Override public void onAuthError(){Log.e("MojoStream","RTMP kimlik doğrulama hatası");stopSelf();}
  @Override public void onAuthSuccess(){Log.i("MojoStream","RTMP doğrulandı");}
}
''')
p=app/'src/main/java/git/artdeell/mojo/game/GameActivity.java'; s=p.read_text()
if 'import git.artdeell.mojo.stream.StreamService;' not in s:
    s=s.replace('import git.artdeell.mojo.R;','''import git.artdeell.mojo.R;
import git.artdeell.mojo.stream.StreamService;
import android.media.projection.MediaProjectionManager;
import android.text.InputType;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.content.SharedPreferences;
import android.view.Gravity;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.widget.ImageView;
import android.widget.Button;
import android.widget.FrameLayout;
import androidx.core.content.ContextCompat;''')
    s=s.replace('    private QuickSettingSideDialog mQuickSettingSideDialog;','''    private QuickSettingSideDialog mQuickSettingSideDialog;
    private static final int REQUEST_STREAM_CAPTURE=7341, REQUEST_STREAM_IMAGE=7342;
    private SharedPreferences streamPrefs;
    private TextView streamOverlayView;
    private ImageView streamImageOverlay;''')
    s=s.replace('                     case 4: openCustomControls(); break;','                     case 4: openCustomControls(); break;\n                     case 5: openStreamSettings(); break;')
    marker='''        if (requestCode == 1 && resultCode == Activity.RESULT_OK) {'''
    s=s.replace(marker,'''        if(requestCode==REQUEST_STREAM_IMAGE && resultCode==Activity.RESULT_OK && data!=null && data.getData()!=null){
            Uri uri=data.getData(); try{getContentResolver().takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION);}catch(Exception ignored){}
            getSharedPreferences("mojo_stream",MODE_PRIVATE).edit().putString("image_uri",uri.toString()).apply(); applyStreamOverlays(); return;
        }
        if(requestCode==REQUEST_STREAM_CAPTURE){
            if(resultCode==Activity.RESULT_OK && data!=null){
                streamPrefs=getSharedPreferences("mojo_stream",MODE_PRIVATE);
                Intent service=new Intent(this,StreamService.class).setAction(StreamService.ACTION_START);
                service.putExtra(StreamService.EXTRA_RESULT_CODE,resultCode); service.putExtra(StreamService.EXTRA_RESULT_DATA,data);
                service.putExtra(StreamService.EXTRA_ENDPOINT,streamPrefs.getString("endpoint",""));
                ContextCompat.startForegroundService(this,service); Toast.makeText(this,R.string.stream_started,Toast.LENGTH_LONG).show();
            } else Toast.makeText(this,R.string.stream_permission_denied,Toast.LENGTH_LONG).show(); return;
        }
        if (requestCode == 1 && resultCode == Activity.RESULT_OK) {''')
    methods='''
    private void openStreamSettings(){
        streamPrefs=getSharedPreferences("mojo_stream",MODE_PRIVATE);
        LinearLayout box=new LinearLayout(this); box.setOrientation(LinearLayout.VERTICAL); int pad=(int)(16*getResources().getDisplayMetrics().density); box.setPadding(pad,pad,pad,0);
        EditText url=new EditText(this); url.setSingleLine(true); url.setHint(R.string.stream_server_url); url.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI); url.setText(streamPrefs.getString("url",""));
        EditText key=new EditText(this); key.setSingleLine(true); key.setHint(R.string.stream_key); key.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD); key.setText(streamPrefs.getString("key",""));
        EditText overlay=new EditText(this); overlay.setSingleLine(true); overlay.setHint(R.string.stream_overlay_text); overlay.setText(streamPrefs.getString("overlay",""));
        Button image=new Button(this); image.setText("Yayın resmi seç"); image.setOnClickListener(v->{Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT);pick.addCategory(Intent.CATEGORY_OPENABLE);pick.setType("image/*");pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);startActivityForResult(pick,REQUEST_STREAM_IMAGE);});
        box.addView(url);box.addView(key);box.addView(overlay);box.addView(image);
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle(R.string.stream_dialog_title).setView(box)
          .setPositiveButton("Kaydet",(d,w)->{saveStreamSettings(url,key,overlay);Toast.makeText(this,R.string.stream_saved,Toast.LENGTH_SHORT).show();})
          .setNeutralButton(R.string.stream_start,null).setNegativeButton(R.string.stream_stop,(d,w)->{Intent stop=new Intent(this,StreamService.class).setAction(StreamService.ACTION_STOP);startService(stop);}).create();
        dialog.setOnShowListener(v->dialog.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener(b->{String base=url.getText().toString().trim(),secret=key.getText().toString().trim();if(secret.isEmpty()||!(base.startsWith("rtmp://")||base.startsWith("rtmps://"))){Toast.makeText(this,R.string.stream_missing,Toast.LENGTH_LONG).show();return;}saveStreamSettings(url,key,overlay);MediaProjectionManager manager=(MediaProjectionManager)getSystemService(MEDIA_PROJECTION_SERVICE);startActivityForResult(manager.createScreenCaptureIntent(),REQUEST_STREAM_CAPTURE);dialog.dismiss();}));
        dialog.show();
    }
    private void saveStreamSettings(EditText url,EditText key,EditText overlay){String base=url.getText().toString().trim(),secret=key.getText().toString().trim();String endpoint=base.endsWith("/")?base+secret:base+"/"+secret;streamPrefs.edit().putString("url",base).putString("key",secret).putString("endpoint",endpoint).putString("overlay",overlay.getText().toString()).apply();applyStreamOverlays();}
    private void applyStreamOverlays(){
        if(mControlLayout==null)return;
        if(streamOverlayView==null){streamOverlayView=new TextView(this);streamOverlayView.setTextColor(Color.WHITE);streamOverlayView.setTextSize(18);streamOverlayView.setTypeface(Typeface.DEFAULT,Typeface.BOLD);streamOverlayView.setShadowLayer(4f,1f,1f,Color.BLACK);streamOverlayView.setPadding(12,8,12,8);mControlLayout.addView(streamOverlayView,new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,ViewGroup.LayoutParams.WRAP_CONTENT,Gravity.TOP|Gravity.CENTER_HORIZONTAL));}
        String text=getSharedPreferences("mojo_stream",MODE_PRIVATE).getString("overlay","");streamOverlayView.setText(text);streamOverlayView.setVisibility(text.trim().isEmpty()?View.GONE:View.VISIBLE);
        if(streamImageOverlay==null){streamImageOverlay=new ImageView(this);streamImageOverlay.setScaleType(ImageView.ScaleType.FIT_CENTER);FrameLayout.LayoutParams lp=new FrameLayout.LayoutParams(120,120,Gravity.BOTTOM|Gravity.RIGHT);lp.setMargins(0,0,24,24);mControlLayout.addView(streamImageOverlay,lp);}
        String uri=getSharedPreferences("mojo_stream",MODE_PRIVATE).getString("image_uri","");if(!uri.isEmpty()){try{streamImageOverlay.setImageURI(Uri.parse(uri));streamImageOverlay.setVisibility(View.VISIBLE);}catch(Exception e){streamImageOverlay.setVisibility(View.GONE);}}else streamImageOverlay.setVisibility(View.GONE);
    }

'''
    s=s.replace('    private void openQuickSettings() {',methods+'    private void openQuickSettings() {')
p.write_text(s)
print('Mojo TikTok stream patch applied')
