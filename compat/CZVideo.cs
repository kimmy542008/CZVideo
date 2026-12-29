using System;
using System.Drawing;
using System.Diagnostics;
using System.Windows.Forms;
using System.Globalization;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.Threading;

class CZVideo : Form {
    class Clip {
        public string path;
        public double from,to,duration;
        public int w,h;
        public bool audio;
        public Rectangle crop,logo;
        public override string ToString(){return Path.GetFileName(path);}
    }
    static string root=AppDomain.CurrentDomain.BaseDirectory;
    static string Q(string s){return "\""+s+"\"";}
    static string N(double d){return d.ToString("0.###",CultureInfo.InvariantCulture);}
    static Process Run(string tool,string args){
        ProcessStartInfo si=new ProcessStartInfo(Path.Combine(root,tool+".exe"),args);
        si.UseShellExecute=false;si.CreateNoWindow=true;si.RedirectStandardOutput=true;si.RedirectStandardError=true;
        return Process.Start(si);
    }
    static Clip Probe(string path){
        Clip c=new Clip();c.path=path;
        using(Process p=Run("ffprobe","-v error -show_entries stream=codec_type,width,height:format=duration -of default=nw=1 "+Q(path))){
            string line;
            while((line=p.StandardOutput.ReadLine())!=null){
                if(line=="codec_type=audio")c.audio=true;
                if(line.StartsWith("width=")&&c.w==0)c.w=int.Parse(line.Substring(6));
                if(line.StartsWith("height=")&&c.h==0)c.h=int.Parse(line.Substring(7));
                if(line.StartsWith("duration="))c.duration=c.to=double.Parse(line.Substring(9),CultureInfo.InvariantCulture);
            }
            if(c.w<4||c.h<4||c.to<=0)throw new Exception("无法读取 "+path+" "+p.StandardError.ReadToEnd());
        }
        return c;
    }
    ListBox list=new ListBox();
    PictureBox view=new PictureBox();
    TrackBar seek=new TrackBar();
    ComboBox format=new ComboBox(),mode=new ComboBox(),tool=new ComboBox();
    TextBox folder=new TextBox();
    Label times=new Label(),state=new Label();
    Button go,stop;
    Point start;bool drawing,busy;Rectangle temp;
    volatile bool cancelled;
    volatile Process active;
    Clip Current{get{return list.SelectedItem as Clip;}}
    void Put(Control c,int x,int y,int w,int h){
        c.SetBounds(x,y,w,h);Controls.Add(c);
    }
    Button Btn(string s,int x,int y,int w,Action f){
        Button b=new Button();b.Text=s;b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;
        b.BackColor=Color.FromArgb(42,64,97);b.Click+=delegate{if(!busy||b==stop)try{f();}catch(Exception e){MessageBox.Show(e.Message);}};
        Put(b,x,y,w,32);return b;
    }
    delegate void Action();
    void MenuBox(ComboBox c,string values,int x,int y,int w){
        c.DropDownStyle=ComboBoxStyle.DropDownList;c.Items.AddRange(values.Split('|'));c.SelectedIndex=0;Put(c,x,y,w,30);
    }
    CZVideo(){
        Text="郴州广电视频转换器 1.1  |  "+(IntPtr.Size==8?"64":"32")+" 位兼容版";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Font=new Font("Microsoft YaHei",14,GraphicsUnit.Pixel);BackColor=Color.FromArgb(15,28,54);ForeColor=Color.White;
        AutoScaleMode=AutoScaleMode.None;ClientSize=new Size(920,594);FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;StartPosition=FormStartPosition.CenterScreen;
        Label title=new Label();title.Text="AI  STUDIO    /    视频转换器";title.ForeColor=Color.Aquamarine;title.Font=new Font(Font.FontFamily,18,FontStyle.Bold,GraphicsUnit.Pixel);Put(title,14,14,300,30);
        Btn("＋ 添加视频",12,52,118,Add);Btn("移除",137,52,86,delegate{if(Current!=null)list.Items.Remove(Current);});
        Btn("↑ 上移",12,421,102,delegate{MoveItem(-1);});Btn("↓ 下移",121,421,102,delegate{MoveItem(1);});
        list.HorizontalScrollbar=true;list.IntegralHeight=false;Put(list,12,92,211,320);
        list.SelectedIndexChanged+=delegate{seek.Value=0;Preview();};
        MenuBox(tool,"框选裁剪|框选去水印",238,13,132);
        Btn("清除裁剪",380,9,96,delegate{if(Current!=null)Current.crop=Rectangle.Empty;view.Invalidate();});
        Btn("清除水印框",484,9,112,delegate{if(Current!=null)Current.logo=Rectangle.Empty;view.Invalidate();});
        Label hint=new Label();hint.Text="在画面上拖框，导出时生效";Put(hint,618,15,270,25);
        view.BackColor=Color.Black;view.SizeMode=PictureBoxSizeMode.Zoom;Put(view,238,52,668,318);
        view.Paint+=PaintBoxes;view.MouseDown+=delegate(object o,MouseEventArgs e){if(!busy&&view.Image!=null){drawing=true;start=e.Location;}};
        view.MouseMove+=delegate(object o,MouseEventArgs e){if(drawing){temp=Rectangle.Intersect(Frame(),Rectangle.FromLTRB(Math.Min(start.X,e.X),Math.Min(start.Y,e.Y),Math.Max(start.X,e.X),Math.Max(start.Y,e.Y)));view.Invalidate();}};
        view.MouseUp+=FinishBox;
        seek.Maximum=100000;seek.TickStyle=TickStyle.None;seek.AutoSize=false;Put(seek,231,377,681,32);
        seek.ValueChanged+=delegate{Clock();};seek.MouseUp+=delegate{Preview();};seek.KeyUp+=delegate{Preview();};
        Btn("入点",238,413,62,delegate{if(Current!=null&&Pos<Current.to-.039)Current.from=Pos;Clock();});
        Btn("出点",305,413,62,delegate{if(Current!=null&&Pos>Current.from+.039)Current.to=Pos;Clock();});
        Btn("全片",372,413,62,delegate{if(Current!=null){Current.from=0;Current.to=Current.duration;}Clock();});
        times.ForeColor=Color.Aquamarine;Put(times,447,412,460,48);
        MenuBox(mode,"批量转换|合并视频|音画分离",12,471,120);
        MenuBox(format,"MPG|MP4|AVI|FLV|MKV|WEBM|MOV|TS",140,471,85);
        folder.Text=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),"广电转码");Put(folder,238,471,352,27);
        Btn("目录",598,467,68,delegate{using(FolderBrowserDialog d=new FolderBrowserDialog()){if(d.ShowDialog()==DialogResult.OK)folder.Text=d.SelectedPath;}});
        go=Btn("开始导出",677,467,133,Export);go.BackColor=Color.Orange;go.ForeColor=Color.Black;
        stop=Btn("停止",820,467,86,Cancel);stop.Enabled=false;
        state.Text="就绪   ·   添加视频后可拖动时间线定位";Put(state,12,514,890,33);
        Label foot=new Label();foot.ForeColor=Color.LightSteelBlue;foot.Text="开发者：郴州市广播电视台AI工作室       © 郴州市广播电视台";Put(foot,12,556,860,27);
        FormClosing+=delegate(object o,FormClosingEventArgs e){if(busy){Cancel();e.Cancel=true;}};
    }
    void Add(){
        using(OpenFileDialog d=new OpenFileDialog()){
            d.Multiselect=true;d.Filter="视频|*.mov;*.avi;*.mp4;*.mpg;*.mpeg;*.flv;*.webm;*.mkv;*.mxf;*.ts;*.wmv;*.m4v|全部|*.*";
            if(d.ShowDialog()!=DialogResult.OK)return;
            int n=list.Items.Count;
            foreach(string file in d.FileNames)try{list.Items.Add(Probe(file));}catch(Exception e){MessageBox.Show(e.Message);}
            if(n<list.Items.Count)list.SelectedIndex=n;
        }
    }
    void MoveItem(int d){
        int n=list.SelectedIndex+d;if(Current==null||n<0||n>=list.Items.Count)return;
        Clip c=Current;list.Items.Remove(c);list.Items.Insert(n,c);list.SelectedIndex=n;
    }
    double Pos{get{return Current==null?0:Current.duration*seek.Value/seek.Maximum;}}
    string Time(double s){return TimeSpan.FromSeconds(s).ToString().Split('.')[0]+"."+((int)(s*1000)%1000).ToString("000");}
    void Clock(){Clip c=Current;times.Text=c==null?"":"当前位置 "+Time(Pos)+"  /  "+Time(c.duration)+"\n选段 "+Time(c.from)+"  —  "+Time(c.to);}
    void Preview(){
        Clock();Image old=view.Image;view.Image=null;if(old!=null)old.Dispose();
        if(Current==null)return;
        try{
            using(Process p=Run("ffmpeg","-v error -ss "+N(Math.Max(0,Math.Min(Pos,Current.duration-.15)))+" -noautorotate -i "+Q(Current.path)+" -frames:v 1 -vf scale=720:-2 -f image2pipe -vcodec bmp -"))
            using(MemoryStream m=new MemoryStream()){
                byte[] buf=new byte[16384];int n;
                while((n=p.StandardOutput.BaseStream.Read(buf,0,buf.Length))>0)m.Write(buf,0,n);
                m.Position=0;using(Image im=Image.FromStream(m))view.Image=new Bitmap(im);
            }
        }catch(Exception e){state.Text="预览失败，请移动时间线。"+e.Message;}
    }
    Rectangle Frame(){
        Clip c=Current;double s=Math.Min(view.Width/(double)c.w,view.Height/(double)c.h);
        int w=(int)(s*c.w),h=(int)(s*c.h);return new Rectangle((view.Width-w)/2,(view.Height-h)/2,w,h);
    }
    void PaintBoxes(object sender,PaintEventArgs e){
        Clip c=Current;if(c==null)return;Rectangle f=Frame();
        foreach(Rectangle a in new Rectangle[]{c.crop,c.logo})if(!a.IsEmpty)
            e.Graphics.DrawRectangle(a==c.crop?Pens.Aquamarine:Pens.Orange,f.X+a.X*f.Width/c.w,f.Y+a.Y*f.Height/c.h,a.Width*f.Width/c.w,a.Height*f.Height/c.h);
        if(drawing)e.Graphics.DrawRectangle(Pens.White,temp);
    }
    void FinishBox(object o,MouseEventArgs e){
        if(!drawing)return;drawing=false;Clip c=Current;Rectangle f=Frame();int m=tool.SelectedIndex*2;
        int x=Math.Max(m,(temp.X-f.X)*c.w/f.Width/2*2),y=Math.Max(m,(temp.Y-f.Y)*c.h/f.Height/2*2);
        int w=Math.Min(c.w-x-m,temp.Width*c.w/f.Width)/2*2,h=Math.Min(c.h-y-m,temp.Height*c.h/f.Height)/2*2;
        if(w>=8&&h>=8){Rectangle a=new Rectangle(x,y,w,h);if(m==0)c.crop=a;else c.logo=a;}
        temp=Rectangle.Empty;view.Invalidate();
    }
    void Cancel(){cancelled=true;try{if(active!=null)active.Kill();}catch{}}
    void Export(){
        if(list.Items.Count==0){Add();return;}
        int task=mode.SelectedIndex;
        if(task==1&&list.Items.Count<2){MessageBox.Show("合并需要至少两个视频");return;}
        string ext=format.Text.ToLowerInvariant(),dir=Path.GetFullPath(folder.Text);
        Clip[] clips=new Clip[list.Items.Count];list.Items.CopyTo(clips,0);
        if(task==2)foreach(Clip c in clips)if(!c.audio)throw new Exception("缺少音轨："+c.path);
        Directory.CreateDirectory(dir);
        busy=true;cancelled=false;go.Enabled=false;stop.Enabled=true;state.Text="正在处理…";
        Thread worker=new Thread(new ThreadStart(delegate{
            string result="导出完成："+dir;
            try{
                if(task==1)ConvertFiles(clips,ext,dir,false);
                else for(int j=0;j<clips.Length;j++){
                    int id=j;Invoke(new Action(delegate{state.Text="正在处理 "+(id+1)+" / "+clips.Length+"   "+clips[id];}));
                    ConvertFiles(new Clip[]{clips[j]},ext,dir,task==2);
                }
            }catch(Exception e){result=cancelled?"已停止":"导出失败："+e.Message;}
            BeginInvoke(new Action(delegate{busy=false;go.Enabled=true;stop.Enabled=false;state.Text=result;if(result.StartsWith("导出失败"))MessageBox.Show(result);}));
        }));worker.Start();
    }
    void Save(string src,string dst){
        string path=dst;int n=1;
        while(File.Exists(path))path=Path.Combine(Path.GetDirectoryName(dst),Path.GetFileNameWithoutExtension(dst)+"_"+(++n)+Path.GetExtension(dst));
        File.Move(src,path);
    }
    void ConvertFiles(Clip[] clips,string ext,string dir,bool split){
        if(cancelled)throw new OperationCanceledException();
        string args="-nostdin -v error ",filter="",links="",v="[v0]",a="[a0]";
        bool merge=clips.Length>1;int W=0,H=0;
        for(int j=0;j<clips.Length;j++){
            Clip c=clips[j];string d=N(c.to-c.from);
            args+="-ss "+N(c.from)+" -t "+d+" -noautorotate -i "+Q(c.path)+" ";
            Rectangle b=c.logo,r=c.crop;
            string f="["+j+":v:0]setpts=PTS-STARTPTS";
            if(!b.IsEmpty)f+=",delogo=x="+b.X+":y="+b.Y+":w="+b.Width+":h="+b.Height;
            if(!r.IsEmpty)f+=",crop="+r.Width+":"+r.Height+":"+r.X+":"+r.Y;
            if(j==0){W=(r.IsEmpty?c.w:r.Width)/2*2;H=(r.IsEmpty?c.h:r.Height)/2*2;}
            f+=",scale="+W+":"+H+":force_original_aspect_ratio=decrease,scale=trunc(iw/2)*2:trunc(ih/2)*2,pad="+W+":"+H+":(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p";
            if(merge)f+=",fps=25";
            filter+=f+"[v"+j+"];";
            if(c.audio||merge){
                filter+=c.audio?"["+j+":a:0]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,apad":"anullsrc=r=48000:cl=stereo";
                filter+=",atrim=duration="+d+"[a"+j+"];";
            }
            links+="[v"+j+"][a"+j+"]";
        }
        if(merge){v="[v]";a="[a]";filter+=links+"concat=n="+clips.Length+":v=1:a=1[v][a]";}
        args+="-filter_complex "+Q(filter.TrimEnd(';'))+" -map "+v;
        if(!split&&(merge||clips[0].audio))args+=" -map "+a;
        if(ext=="mpg")args+=" -r 25 -c:v mpeg2video -q:v 2 -g 12 -bf 2 -c:a mp2 -b:a 384k -f vob";
        else if(ext=="avi")args+=" -c:v mpeg4 -q:v 3 -c:a libmp3lame";
        else if(ext=="webm")args+=" -c:v libvpx-vp9 -cpu-used 5 -crf 30 -b:v 0 -c:a libopus";
        else args+=" -c:v libx264 -preset veryfast -crf 18 -c:a aac -b:a 192k";
        string prefix=Path.Combine(dir,Path.GetFileNameWithoutExtension(clips[0].path));
        string tmp=Path.Combine(dir,Guid.NewGuid().ToString()),video=tmp+"."+ext,wav=tmp+".wav";
        args+=" "+Q(video);
        if(split)args+=" -map "+a+" -c:a pcm_s16le "+Q(wav);
        try{
            using(Process p=Run("ffmpeg",args)){
                active=p;if(cancelled)p.Kill();
                string msg=p.StandardError.ReadToEnd();p.WaitForExit();
                if(p.ExitCode!=0||cancelled)throw new Exception(msg);
            }
            Save(video,prefix+(merge?"_合并":split?"_无声":"_转换")+"."+ext);
            if(split)Save(wav,prefix+"_音频.wav");
        }finally{active=null;File.Delete(video);File.Delete(wav);}
    }
    [STAThread] static int Main(string[] args){
        Application.EnableVisualStyles();
        try{
            using(CZVideo win=new CZVideo()){
                if(args.Length==3&&args[0]=="--test"){
                    string dir=args[2];Directory.CreateDirectory(dir);
                    Clip c=Probe(args[1]);c.from=.2;c.to=1;c.crop=new Rectangle(0,0,640,360);c.logo=new Rectangle(12,12,55,34);
                    win.list.Items.Add(c);win.list.SelectedIndex=0;win.Preview();if(win.view.Image==null)throw new Exception("Preview failed");
                    foreach(string ext in "mpg mp4 mov avi webm ts flv mkv".Split(' '))win.ConvertFiles(new Clip[]{c},ext,dir,false);
                    win.ConvertFiles(new Clip[]{c},"mp4",dir,true);
                    Clip silent=Probe(Directory.GetFiles(dir,"*_无声.mp4")[0]);
                    win.ConvertFiles(new Clip[]{c,silent},"mpg",dir,false);
                }else Application.Run(win);
            }
            return 0;
        }catch(Exception e){if(args.Length==3)File.WriteAllText(Path.Combine(args[2],"failure.txt"),e.ToString());else MessageBox.Show(e.Message);return 1;}
    }
}

